
from pathlib import Path
import subprocess, sys, json, time, uuid, urllib.request, urllib.error
base = Path('/content')
repo = base / 'ComfyUI'
url = 'http://127.0.0.1:8188'
def stage(name, **extra):
    (base / 'h3_test_status.json').write_text(json.dumps(dict(stage=name, time=time.time(), **extra)))
    print(name, extra, flush=True)
def api(path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url + path, data=body, headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()) from e
try:
    stage('waiting-for-install-and-models')
    deadline = time.time() + 2400
    while True:
        states = []
        for name in ['setup', 'download']:
            p = base / ('h3_' + name + '_status.json')
            state = json.loads(p.read_text()) if p.exists() else {}
            if state.get('stage') == 'failed': raise RuntimeError(str(state))
            states.append(state.get('stage'))
        if states == ['ready', 'ready']: break
        if time.time() > deadline: raise TimeoutError('setup/download deadline exceeded')
        time.sleep(5)
    stage('starting-comfyui')
    server_log = open(base / 'h3_comfy.log', 'w')
    try:
        api('/system_stats')
    except Exception:
        server = subprocess.Popen([sys.executable, '-u', 'main.py', '--listen', '127.0.0.1', '--port', '8188', '--disable-auto-launch', '--preview-method', 'none', '--reserve-vram', '4'], cwd=repo, stdout=server_log, stderr=subprocess.STDOUT)
        (base / 'h3_server_pid.txt').write_text(str(server.pid))
        for _ in range(120):
            if server.poll() is not None: raise RuntimeError('ComfyUI exited; inspect h3_comfy.log')
            try:
                api('/system_stats'); break
            except Exception: time.sleep(2)
        else: raise TimeoutError('ComfyUI startup timed out')
    prompt = 'Photorealistic cinematic close-up, one continuous shot. A white ceramic teapot slowly pours amber tea into a transparent glass cup on a wooden table beside a sunlit window. The liquid stream stays connected to the spout and the tea level rises naturally. Delicate steam curls upward. The camera gently pushes closer, warm morning light, shallow depth of field, realistic reflections. Audio: clear synchronized sound of tea pouring into glass, quiet room ambience, a soft ceramic clink at the end. No speech, music, text, captions or watermark.'
    def node(kind, **inputs): return dict(class_type=kind, inputs=inputs)
    graph = {
      '1':node('UNETLoader', unet_name='minimax_h3_fl2va_pruned_int8_convrot.safetensors', weight_dtype='default'),
      '2':node('CLIPLoader', clip_name='qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors', type='minimax', device='default'),
      '3':node('VAELoader', vae_name='minimax_h3_video_vae_int8_convrot.safetensors'),
      '4':node('VAELoader', vae_name='minimax_h3_audio_vae_fp32.safetensors'),
      '5':node('MiniMaxH3ImageToVideo', clip=['2',0], vae=['3',0], prompt=prompt, width=864, height=480, length=124),
      '6':node('RandomNoise', noise_seed=42),
      '7':node('BasicGuider', model=['1',0], conditioning=['5',0]),
      '8':node('KSamplerSelect', sampler_name='res_multistep'),
      '9':node('BasicScheduler', model=['1',0], scheduler='simple', steps=20, denoise=1.0),
      '10':node('SamplerCustomAdvanced', noise=['6',0], guider=['7',0], sampler=['8',0], sigmas=['9',0], latent_image=['5',1]),
      '11':node('VAEDecode', samples=['10',0], vae=['3',0]),
      '12':node('VAEDecodeAudio', samples=['10',0], vae=['4',0]),
      '13':node('CreateVideo', images=['11',0], audio=['12',0], fps=24, bit_depth=8),
      '14':node('SaveVideo', video=['13',0], filename_prefix='video/H3_baseline_tea', format='auto', codec='auto'),
    }
    (base / 'h3_workflow_api.json').write_text(json.dumps(graph, indent=2))
    available = api('/object_info')
    missing = sorted({n['class_type'] for n in graph.values()} - set(available))
    if missing: raise RuntimeError('Missing nodes: ' + str(missing))
    begin = time.time()
    result = api('/prompt', dict(prompt=graph, client_id=str(uuid.uuid4())))
    prompt_id = result['prompt_id']
    stage('generating', prompt_id=prompt_id, width=864, height=480, frames=124, steps=20)
    peak = 0
    samples = []
    while time.time() - begin < 1800:
        try:
            mem = int(subprocess.check_output(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], text=True).strip().splitlines()[0])
            peak = max(peak, mem)
            samples.append([round(time.time()-begin, 1), mem])
        except Exception: pass
        history = api('/history/' + prompt_id)
        if prompt_id in history:
            record = history[prompt_id]
            (base / 'h3_history.json').write_text(json.dumps(record, indent=2))
            if record.get('status',{}).get('status_str') == 'error': raise RuntimeError(str(record['status']['messages'])[-5000:])
            videos = sorted((repo / 'output' / 'video').glob('H3_baseline_tea*.mp4'), key=lambda p:p.stat().st_mtime)
            if not videos: raise RuntimeError('Completed but MP4 not found; inspect history')
            video = videos[-1]
            probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)], text=True))
            assert any(s['codec_type']=='video' for s in probe['streams'])
            assert any(s['codec_type']=='audio' for s in probe['streams'])
            metrics = dict(seconds=round(time.time()-begin,2), observed_peak_gpu_mib=peak, video=str(video), width=864, height=480, frames=124, steps=20, seed=42, probe=probe)
            (base / 'h3_test_metrics.json').write_text(json.dumps(metrics,indent=2))
            (base / 'h3_gpu_samples.json').write_text(json.dumps(samples))
            stage('complete', video=str(video), seconds=metrics['seconds'], observed_peak_gpu_mib=peak)
            break
        time.sleep(3)
    else:
        api('/interrupt', {}); raise TimeoutError('generation exceeded 30 minutes')
except Exception as exc:
    stage('failed', error=str(exc))
    raise
