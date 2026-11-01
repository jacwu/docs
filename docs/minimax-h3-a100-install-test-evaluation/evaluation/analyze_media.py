"""Reproducible local diagnostics. No semantic score is inferred from these proxies.

Run: uv run --no-project --python 3.12 --with numpy --with pillow python evaluation/analyze_media.py
"""
from pathlib import Path
import hashlib
import json
import math
import re
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent


def run(args):
    return subprocess.run(args, check=True, capture_output=True)


def main():
    for d in ('sheets', 'diagnostics', 'audio', 'frames'):
        (ROOT/d).mkdir(exist_ok=True)
    scenes=json.loads((PROJECT/'batch20/scenes.json').read_text())
    baseline=json.loads((PROJECT/'h3_workflow_api.json').read_text())['5']['inputs']
    scenes.append(dict(id='00_baseline_tea',title='初始基准·茶壶倒茶',prompt=baseline['prompt'],width=864,height=480,reference=None))
    font_path=next(p for p in (Path('/System/Library/Fonts/PingFang.ttc'),Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf'),Path('/System/Library/Fonts/STHeiti Light.ttc')) if p.exists())
    font=ImageFont.truetype(str(font_path),18)
    output=[]
    for scene in sorted(scenes,key=lambda x:x['id']):
        sid=scene['id']
        path=PROJECT/'H3_baseline_tea_00001_.mp4' if sid.startswith('00_') else PROJECT/'batch20/videos'/f'{sid}.mp4'
        probe=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]).stdout)
        (ROOT/'diagnostics'/f'{sid}_probe.json').write_text(json.dumps(probe,indent=2))
        vs=next(x for x in probe['streams'] if x['codec_type']=='video')
        aus=next(x for x in probe['streams'] if x['codec_type']=='audio')
        w,h=vs['width'],vs['height']
        decoded=run(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v:0','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'])
        raw=decoded.stdout
        (ROOT/'diagnostics'/f'{sid}_decode.log').write_bytes(decoded.stderr)
        frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,h,w,3)
        n=len(frames)
        timing=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]).stdout)
        ts=np.array([float(f['best_effort_timestamp_time']) for f in timing['frames']])
        fps=float(vs['avg_frame_rate'].split('/')[0])/float(vs['avg_frame_rate'].split('/')[1])
        hashes=[hashlib.sha256(f.tobytes()).hexdigest() for f in frames]
        dup=[i for i in range(1,n) if hashes[i]==hashes[i-1]]
        gray=np.stack([np.array(Image.fromarray(f).convert('L').resize((216,120))) for f in frames]).astype(np.float32)
        dif=np.mean(np.abs(np.diff(gray,axis=0)),axis=(1,2))
        lum=gray.mean(axis=(1,2))
        black=[i for i,f in enumerate(gray) if np.mean(f<8)>.98]
        sample_ids=list(range(0,n,4))
        if sample_ids[-1]!=n-1: sample_ids.append(n-1)
        fw,fh,cols=(192,346,6) if h>w else (320,178,4)
        ch=fh+28
        sheet=Image.new('RGB',(fw*cols,ch*math.ceil(len(sample_ids)/cols)+42),'#111827')
        draw=ImageDraw.Draw(sheet)
        draw.text((8,8),f'{sid} · {scene["title"]} · sample every 4 frames / 0.167s',font=font,fill='white')
        for j,i in enumerate(sample_ids):
            im=ImageOps.contain(Image.fromarray(frames[i]),(fw,fh))
            x=(j%cols)*fw+(fw-im.width)//2
            y=(j//cols)*ch+42
            sheet.paste(im,(x,y))
            draw.text(((j%cols)*fw+6,y+fh+2),f'f{i:03d}  {ts[i]:.3f}s',font=font,fill='white')
        sheet.save(ROOT/'sheets'/f'{sid}.jpg',quality=93)
        # Exact full-resolution frames permit follow-up at the stated timestamps.
        dest=ROOT/'frames'/sid
        dest.mkdir(exist_ok=True)
        for i in sample_ids:
            Image.fromarray(frames[i]).save(dest/f'f{i:03d}.jpg',quality=94)
        wav=ROOT/'audio'/f'{sid}.wav'
        run(['ffmpeg','-v','error','-y','-i',str(path),'-map','0:a:0','-ac','2','-ar','32000',str(wav)])
        pcm=np.frombuffer(run(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-ac','2','-ar','32000','-f','f32le','-']).stdout,dtype='<f4').reshape(-1,2)
        rms=float(np.sqrt(np.mean(pcm.astype(np.float64)**2)))
        peak=float(np.max(np.abs(pcm)))
        win=640 # 20ms at 32kHz; stereo signal RMS, not mono cancellation.
        energy=np.sqrt(np.mean(pcm[:len(pcm)//win*win].reshape(-1,win,2).astype(np.float64)**2,axis=(1,2)))
        er=run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-map','0:a:0','-af','ebur128=peak=true','-f','null','-']).stderr.decode()
        (ROOT/'diagnostics'/f'{sid}_ebur128.log').write_text(er)
        summary=er.rsplit('Summary:',1)[-1]
        integrated=re.search(r'I:\s+(-?[\d.]+) LUFS',summary)
        truepeak=re.search(r'Peak:\s+(-?[\d.]+) dBFS',summary)
        diag={'frame_timestamps_s':ts.tolist(),'luma_mean_0_255':lum.tolist(),'adjacent_mae_gray216x120':dif.tolist(),'audio_rms_20ms':energy.tolist()}
        (ROOT/'diagnostics'/f'{sid}_timeseries.json').write_text(json.dumps(diag))
        video_end=float(vs.get('start_time',0))+float(vs['duration'])
        audio_end=float(aus.get('start_time',0))+float(aus['duration'])
        technical_ok=(n==124 and vs['width']==scene['width'] and vs['height']==scene['height'] and abs(fps-24)<1e-6 and len(ts)==n and bool(np.all(np.diff(ts)>0)) and not black and len(pcm)>0)
        out=dict(id=sid,title=scene['title'],video=str(path.relative_to(PROJECT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),width=w,height=h,decoded_frames=n,fps=fps,duration_s=float(vs['duration']),frame_interval_min_s=float(np.diff(ts).min()),frame_interval_max_s=float(np.diff(ts).max()),adjacent_exact_duplicate_frames=dup,near_black_frames_98pct_below8=black,mean_adjacent_gray_mae=float(dif.mean()),p95_adjacent_gray_mae=float(np.quantile(dif,.95)),max_adjacent_gray_mae=float(dif.max()),max_mae_frame=int(dif.argmax()+1),audio_sample_rate=32000,audio_channels=2,audio_rms_dbfs=20*math.log10(max(rms,1e-12)),audio_sample_peak_dbfs=20*math.log10(max(peak,1e-12)),audio_integrated_lufs=float(integrated[1]) if integrated else None,audio_true_peak_dbfs=float(truepeak[1]) if truepeak else None,quiet_20ms_fraction_below_minus60dbfs=float(np.mean(energy<.001)),audio_end_minus_video_end_s=audio_end-video_end,technical_gate_pass=technical_ok,sheet=f'sheets/{sid}.jpg',sampled_frame_indices=sample_ids)
        output.append(out)
        print(sid,'ok',n,'LUFS',out['audio_integrated_lufs'],flush=True)
    (ROOT/'media_metrics.json').write_text(json.dumps(dict(created_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,numpy=np.__version__,pillow=Image.__version__,ffmpeg=run(['ffmpeg','-version']).stdout.decode().splitlines()[0],metric_limits='MAE, loudness, near-black detection and duplicate detection are diagnostics, not perceptual/semantic quality or AV synchronization scores.',rows=output),ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__': main()
