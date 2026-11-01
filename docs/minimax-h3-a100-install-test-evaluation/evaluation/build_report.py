"""Join authored judgments with measured diagnostics; generate a local review report.
Run: uv run --no-project --python 3.12 --with matplotlib --with numpy python evaluation/build_report.py
"""
import csv
import hashlib
import html
import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent
LABELS={'visual_candidate':'视觉候选·待音画验收','needs_revision':'需改进/重生成','needs_verification':'核心细节待复核','core_failure':'核心能力不通过'}
COLORS={'visual_candidate':'#147d64','needs_revision':'#ae6200','needs_verification':'#6553b2','core_failure':'#b43636'}
CHECKS={'pass':'观察通过','partial':'部分达到','fail':'未达到','unknown':'未知','pass_asr':'ASR文本匹配'}
CONFIDENCE={'medium':'中','medium_high':'中高','high':'高'}
MODALITY={'visual':'视觉','audio':'音频','audio_visual':'音画'}


def norm(text):
    return ''.join(c for c in text if '\u4e00'<=c<='\u9fff' or c.isalnum())


def edit_distance(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(q[-1]+1,d[j]+1,d[j-1]+(x!=y)))
        d=q
    return d[-1]


def main():
    protocol=json.loads((ROOT/'protocol.json').read_text())
    reviews=json.loads((ROOT/'reviews.json').read_text())
    metrics=json.loads((ROOT/'media_metrics.json').read_text())
    sources=json.loads((ROOT/'sources.json').read_text())['sources']
    asr=json.loads((ROOT/'reference_asr.json').read_text())
    perf=json.loads((PROJECT/'batch20/performance/performance_summary.json').read_text())
    perfmap={r['id']:r for r in perf['rows']}
    mediamap={r['id']:r for r in metrics['rows']}
    scene_map={r['id']:r for r in json.loads((PROJECT/'batch20/scenes.json').read_text())}
    rows=[]
    for review in reviews:
        sid=review['id']
        media=mediamap[sid]
        assert hashlib.sha256((PROJECT/media['video']).read_bytes()).hexdigest()==media['sha256']
        assert all(x is None or isinstance(x,int) and 1<=x<=5 for x in review['scores_1_to_5'].values())
        if review['visual_disposition']=='visual_candidate':
            assert review['scores_1_to_5']['visual_prompt_adherence']>=4
            assert not any(c['critical'] and c['modality']=='visual' and c['status'] in ('fail','unknown') for c in review['checks'])
        total=None
        if all(x is not None for x in review['scores_1_to_5'].values()):
            total=sum(a['weight']*(review['scores_1_to_5'][a['id']]-1)/4 for a in protocol['axes'])
        measured=dict(media)
        measured.update(review)
        measured['visual_index_0_100']=total
        measured['audio_level_flag']='extremely_quiet' if media['audio_integrated_lufs']<-50 else 'quiet_review' if media['audio_integrated_lufs']<-35 else 'no_quiet_flag'
        measured['server_execution_s']=perfmap.get(sid,{}).get('server_execution_s')
        measured['observed_peak_gpu_mib']=perfmap.get(sid,{}).get('runner_observed_peak_gpu_mib')
        measured['full_delivery_accepted']=False
        measured['technical_disposition']='pass' if media['technical_gate_pass'] else 'fail'
        rows.append(measured)
    batch=[r for r in rows if not r['id'].startswith('00_')]
    counts=Counter(r['visual_disposition'] for r in batch)
    target='大家好，欢迎来到我的频道。'
    asr_results=[]
    for a in asr:
        distance=edit_distance(norm(target),norm(a['text']))
        asr_results.append(dict(model=a['model'],revision=a.get('revision'),text=a['text'],character_edit_distance=distance,character_error_rate=distance/len(norm(target)),normalized_exact_match=norm(target)==norm(a['text']),word_timing_is_not_lip_sync=True))
    summary=dict(protocol=protocol['version'],batch_count=len(batch),additional_baseline_count=1,technical_pass_count=sum(r['technical_gate_pass'] for r in batch),visual_dispositions=dict(counts),final_av_acceptance_count=0,asr=asr_results,quiet_review_count=sum(r['audio_level_flag']!='no_quiet_flag' for r in batch),extremely_quiet_count=sum(r['audio_level_flag']=='extremely_quiet' for r in batch),loudness_min_lufs=min(r['audio_integrated_lufs'] for r in batch),loudness_max_lufs=max(r['audio_integrated_lufs'] for r in batch),semantic_frames_reviewed=sum(len(r['sampled_frame_indices']) for r in rows),frames_decoded=sum(r['decoded_frames'] for r in rows),limitations=protocol['limitations'])
    (ROOT/'evaluation_results.json').write_text(json.dumps(dict(summary=summary,rows=rows),ensure_ascii=False,indent=2)+'\n')
    short=['MiniMax H3 生成视频评估 — 2026-11-01','范围：20条批量输出 + 1条初始倒茶基准。',
           '方法：完整解码2604帧，查看672个标注时间的语义样本帧，量测全部音轨；单代理视觉评审，非官方基准/MOS。',
           '20条批量：10条视觉候选（待音画验收），7条需改进，2条核心细节待复核，1条核心能力不通过。',
           '整体：短时画面材质、主体保持较好；精确动作、结束状态和碰撞因果更容易出错。',
           '参考人物：Whisper base/small均识别指定台词，去标点字符匹配；口型同步、声线与听感未验证。',
           f'20条中8条低于自定义−35 LUFS偏轻提醒，钟表匠约−63.4 LUFS。响度不等于音质/语义/同步。',
           '这只是本批混合提示、单种子结果，不能推出H3总体成功率、量化损失或与其他模型排名。',
           '详见 report.html（可播放、按结论筛选、定位证据）；METHODOLOGY.txt（研究依据、规则与复现）。',
           '早期三帧记录的心形、转身、第二蛋黄、异常增液、纸鹤动作猜测已在本次更密复查中修正。','']
    for r in rows:
        short.extend([f"{r['id']} {r['title']} — {LABELS[r['visual_disposition']]}",r['summary'],'下一步：'+r['next_action'],''])
    (ROOT/'EVALUATION_SUMMARY.txt').write_text('\n'.join(short)+'\n')
    fields=['id','title','technical_disposition','visual_disposition','visual_index_0_100']+[a['id'] for a in protocol['axes']]+['confidence','audio_integrated_lufs','audio_sample_peak_dbfs','audio_level_flag','av_sync_status','server_execution_s','summary','next_action']
    with (ROOT/'evaluation_results.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=fields)
        writer.writeheader()
        for r in rows:
            flat={**r,**r['scores_1_to_5']}
            writer.writerow({k:flat.get(k) for k in fields})
    font_path=Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf')
    if font_path.exists():
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams['font.family']=font_manager.FontProperties(fname=str(font_path)).get_name()
    plt.rcParams['axes.unicode_minus']=False
    fig,(ax,bx)=plt.subplots(1,2,figsize=(13,9.6),gridspec_kw={'width_ratios':[1.05,1]})
    y=np.arange(len(batch)); labels=[r['id'][:2]+' '+r['title'].split('·')[0] for r in batch]
    vals=[r['visual_index_0_100'] or 0 for r in batch]
    ax.barh(y,vals,color=[COLORS[r['visual_disposition']] for r in batch])
    for i,r in enumerate(batch): ax.text((vals[i]+1) if vals[i] else 2,i,'未知' if r['visual_index_0_100'] is None else f'{vals[i]:.1f}',va='center',fontsize=9)
    ax.set(yticks=y,yticklabels=labels,xlim=(0,103),xlabel='本地视觉指数（非官方基准）',title='主观视觉评审；未知轴不补分')
    ax.invert_yaxis(); ax.grid(axis='x',alpha=.2); ax.set_axisbelow(True)
    lufs=[r['audio_integrated_lufs'] for r in batch]
    bx.barh(y,lufs,color=['#b43636' if v<-50 else '#ae6200' if v<-35 else '#4b78a6' for v in lufs])
    bx.set(yticks=y,yticklabels=[r['id'][:2] for r in batch],xlim=(-70,0),xlabel='综合响度 LUFS（越负越轻）',title='全音轨实测；非音质或同步评分')
    bx.invert_yaxis(); bx.axvline(-35,color='#ae6200',ls='--',lw=1); bx.axvline(-50,color='#b43636',ls='--',lw=1)
    bx.grid(axis='x',alpha=.2); bx.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(ROOT/'evaluation_overview.png',dpi=150); plt.close(fig)
    # The relationship of sample frames to ASR/energy is evidence, not a lip-sync metric.
    ts=json.loads((ROOT/'diagnostics/01_reference_host_timeseries.json').read_text())
    energy=np.array(ts['audio_rms_20ms']); t=np.arange(len(energy))*.02+.01
    fig,ax=plt.subplots(figsize=(11,3.4))
    ax.plot(t,20*np.log10(np.maximum(energy,1e-9)),lw=1,label='20ms双声道RMS')
    for i,a in enumerate(asr):
        for s in a['segments']: ax.axvspan(s['start'],s['end'],alpha=.1,label=f"{a['model']} ASR语音段")
    ax.set(xlim=(0,124/24),ylim=(-100,0),xlabel='视频时间（秒）',ylabel='dBFS',title='参考人物：声音能量与ASR段边界；不等于口型同步测量')
    ax.legend(loc='lower right'); ax.grid(alpha=.2); fig.tight_layout(); fig.savefig(ROOT/'reference_audio_timeline.png',dpi=150); plt.close(fig)
    e=html.escape
    count_html=''.join(f'<div class="stat"><b>{counts[k]}</b><span>{v}</span></div>' for k,v in LABELS.items())
    score_head=''.join(f'<th title="{a["weight"]}%">{e(a["label"])}</th>' for a in protocol['axes'])
    table=[]; cards=[]
    for r in rows:
        sid=r['id']; v=r['visual_disposition']; total=r['visual_index_0_100']
        score='—' if total is None else f'{total:.1f}'
        scores=''.join(f'<td>{r["scores_1_to_5"][a["id"]] if r["scores_1_to_5"][a["id"]] is not None else "未知"}</td>' for a in protocol['axes'])
        table.append(f'<tr data-status="{v}"><td><a href="#{sid}">{e(sid[:2]+" "+r["title"])}</a></td><td><span class="badge {v}">{LABELS[v]}</span></td>{scores}<td>{score}</td><td>{r["audio_integrated_lufs"]:.1f}</td><td>{e(r["summary"])}</td></tr>')
        evidence_html=[]
        for i,ob in enumerate(r['evidence']):
            jumps=' '.join(f'<button onclick="seek(\'{sid}\',{t})">{t:.3f}s / f{f:03d}</button>' for f,t in zip(ob['frames'],ob['times_s']))
            image_links=' · '.join(f'<a href="frames/{sid}/f{f:03d}.jpg">f{f:03d}原帧</a>' for f in ob['frames'])
            evidence_html.append(f'<li id="{sid}-ev{i}"><strong>E{i+1} · {e(ob["text"])}</strong><div>{jumps}</div><small>{image_links}</small></li>')
        checks=[]
        for c in r['checks']:
            refs=' '.join(f'<a href="#{sid}-ev{i}">E{i+1}</a>' for i in c['evidence_indices'])
            checks.append(f'<tr><td>{e(c["requirement"])}{"（核心）" if c["critical"] else ""}</td><td>{CHECKS[c["status"]]}</td><td>{MODALITY[c["modality"]]}</td><td>{refs or "未验证"}</td></tr>')
        media_path='../'+r['video']; poster=f'frames/{sid}/f000.jpg'
        audio_flag={'extremely_quiet':'极轻，优先试听/重做','quiet_review':'偏轻，按预期环境试听','no_quiet_flag':'未触发偏轻提醒；不等于音频合格'}[r['audio_level_flag']]
        perf_line=f'纯服务端耗时 {r["server_execution_s"]:.2f}s · 观测显存 {r["observed_peak_gpu_mib"]/1024:.2f}GiB' if r['server_execution_s'] is not None else '初始基准，另见原性能报告；不参与20条热身批次统计'
        prompt=scene_map[sid]['prompt'] if sid in scene_map else json.loads((PROJECT/'h3_workflow_api.json').read_text())['5']['inputs']['prompt']
        cards.append(f'''<article id="{sid}" data-status="{v}"><h2>{e(sid[:2]+" "+r['title'])}</h2><p><span class="badge {v}">{LABELS[v]}</span> · 视觉指数 {score} · 证据把握 {CONFIDENCE[r['confidence']]} · 技术解码通过</p>
        <div class="media"><video id="video-{sid}" controls playsinline preload="none" poster="{poster}" src="{media_path}"></video><div><p class="lead">{e(r['summary'])}</p><p><strong>处理建议：</strong>{e(r['next_action'])}</p><p>{perf_line}</p><p>LUFS {r['audio_integrated_lufs']:.1f} · 样本峰值 {r['audio_sample_peak_dbfs']:.1f}dBFS · {audio_flag}</p><p>音频语义/听感：未听评；事件/口型同步：未测量；完整交付：待验收。</p><a href="{media_path}" download>原始MP4</a> · <a href="diagnostics/{sid}_probe.json">ffprobe</a> · <a href="diagnostics/{sid}_ebur128.log">响度原始日志</a></div></div>
        <h3>提示词检查</h3><div class="scroll"><table><thead><tr><th>要求</th><th>状态</th><th>模态</th><th>依据</th></tr></thead><tbody>{''.join(checks)}</tbody></table></div>
        <h3>时间定位与证据</h3><ol class="evidence">{''.join(evidence_html)}</ol>
        <details><summary>展开32帧时序证据</summary><a href="{r['sheet']}"><img loading="lazy" class="sheet" src="{r['sheet']}"></a></details>
        <details><summary>原始提示词</summary><pre>{e(prompt)}</pre></details></article>''')
    asr_html=''.join(f'<tr><td>{e(a["model"])}</td><td>{e(a["text"])}</td><td>{a["character_edit_distance"]}</td><td>{a["character_error_rate"]:.0%}</td></tr>' for a in asr_results)
    sources_html=''.join(f'<li><a href="{s["url"]}">{e(s["title"])}</a>：{e(s["used_for"])}</li>' for s in sources)
    styles='''*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:20px}body{margin:0;background:#f3f5f8;color:#18243a;font:16px/1.7 system-ui,-apple-system,sans-serif}main{max-width:1450px;margin:auto;padding:40px 28px}h1{font-size:34px;line-height:1.3}h2{font-size:25px;margin-top:0}h3{font-size:18px}.intro,article,section{background:white;border:1px solid #dce2eb;border-radius:14px;padding:28px;margin:22px 0}.lead{font-size:18px}a{color:#145b9b}small,.muted{color:#566379}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.stat{background:#edf2f8;padding:16px;border-radius:10px}.stat b{font-size:30px;display:block}.stat span{display:block}.badge{display:inline-block;padding:3px 10px;border-radius:6px;font-size:13px;font-weight:650}.visual_candidate{background:#e4f3ec;color:#11644f}.needs_revision{background:#fff1dc;color:#8e5000}.needs_verification{background:#eeeafb;color:#5440a3}.core_failure{background:#fbe6e6;color:#a32e2e}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:11px 10px;border-bottom:1px solid #dce2eb;vertical-align:top}th{background:#edf2f8;white-space:nowrap}.overview-table{min-width:1200px}.overview-table td:last-child{min-width:280px}.overview-table td:first-child{min-width:180px}.media{display:grid;grid-template-columns:minmax(300px,1fr) 1fr;gap:24px}video{width:100%;height:340px;background:#10151e;border-radius:10px}img.chart{width:100%;height:auto}img.sheet{max-width:100%;height:auto}summary{cursor:pointer;color:#145b9b;padding:8px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f8;padding:16px;font-size:13px}button{cursor:pointer;background:#edf2f8;border:1px solid #c9d3e1;border-radius:5px;padding:5px 9px;margin:3px;color:#23415f}button[aria-pressed=true]{background:#23415f;color:white}.evidence li{padding:10px 0}article[hidden],tr[hidden]{display:none}.warning{background:#fff7e8;border-left:4px solid #ba7918;padding:14px 18px}.links{display:flex;gap:16px;flex-wrap:wrap}@media(max-width:800px){main{padding:18px 12px}h1{font-size:26px}.intro,article,section{padding:18px}.stats{grid-template-columns:1fr 1fr}.media{grid-template-columns:1fr}video{height:300px}}'''
    document=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MiniMax H3 视频评估 · 21条证据报告</title><style>{styles}</style><main>
    <h1>MiniMax H3：生成视频评估与逐条证据</h1><p>2026-11-01 · 本地评估v1.0 · 20条批量视频 + 1条倒茶基准 · 量化模型/A100结果</p>
    <div class="links"><a href="METHODOLOGY.txt">完整方法与复现</a><a href="evaluation_results.csv">逐条CSV</a><a href="evaluation_results.json">结构化结论JSON</a><a href="../batch20/index.html">原视频画廊</a><a href="../batch20/performance/report.html">系统性能报告</a></div>
    <section class="intro"><h2>这批视频表现如何</h2><p class="lead">画面材质与短时主体保持较强；精确动作、结束状态和碰撞因果更容易偏离要求。20条均通过文件技术检查，不能据此称20条效果合格。</p><div class="stats">{count_html}</div>
    <p>以上只统计20条新视频，倒茶基准单列。视觉候选仍待相应音频/同步验收；本轮完整音画验收通过数为0，原因是相关感知项尚未完成，而不是已认定全部失败。</p>
    <p>优先看：<a href="#13_origami_crane">纸鹤</a>、<a href="#08_rain_umbrella">开伞</a>、<a href="#10_librarian_robot">递书</a>、<a href="#18_miniature_train">微缩火车</a>。核心反例：<a href="#19_newton_cradle">牛顿摆</a>。参考人物中文台词通过双模型ASR；口型仍待检验。</p>
    <p class="warning">这些是一次、单评审代理的本地评估，分数非VBench/MOS。未知项不补分，关键失败优先于均分；单种子样本不能推出H3总体成功率或量化损失。</p></section>
    <section><h2>如何评估，以及没有测到什么</h2><p>研究采用多维度拆解：VBench的<a href="https://github.com/Vchitect/VBench">视觉与条件一致性</a>、VBench-2.0的<a href="https://github.com/Vchitect/VBench/blob/master/VBench-2.0/README.md">物理与内在可信度</a>，以及AVGen-Bench的<a href="https://github.com/microsoft/AVGen-Bench">音视频联合评估</a>。这里据此设计自己的验收方案，没有运行这些官方评估器。</p>
    <p>完整解码 {summary['frames_decoded']} 帧；语义视觉检查 {summary['semantic_frames_reviewed']} 个时间标注帧，每条32帧，通常间隔0.167秒；另查部分原尺寸疑点帧。全音轨测LUFS/峰值。没有听评、SyncNet或逐音符对齐，不声称完成音画同步验收。</p>
    <p>视觉五项Q/G/T/F/C权重15/20/20/20/25%，各1–5分；1严重失败、3部分达到、5在已观察范围充分达到。指数=Σ权重×(分−1)/4。未知轴用空值且不输出总分。T是抽样时序一致性，不是完整24fps知觉流畅度评分。</p>
    <p>相邻MAE、完全重复帧和亮度仅作技术诊断，不能把运动少直接判画质差。FVD有<a href="https://arxiv.org/abs/2410.05203">样本量与时序敏感性局限</a>，且本次无真实参考分布，因此没有FVD/PSNR/SSIM排行。</p></section>
    <section><h2>视觉与音量概览</h2><img class="chart" src="evaluation_overview.png"><p>07/12的物理核心细节未知，不显示总分。柱状分数只辅助浏览，不能抵消关键失败。</p><p>20条中 {summary['quiet_review_count']} 条触发自定义偏轻提醒（&lt;−35 LUFS），其中 {summary['extremely_quiet_count']} 条极轻（&lt;−50 LUFS）。本批范围 {summary['loudness_min_lufs']:.1f} 至 {summary['loudness_max_lufs']:.1f} LUFS。提醒不是广播/平台标准；安静环境声需要按语境试听。音量不等于语义、自然度或同步。</p></section>
    <section><h2>参考人物：台词与音画分开看</h2><p>本地CPU运行Whisper base/small，无目标台词initial_prompt，均识别出指定句。忽略标点与空白后字符错误率为0；这仅是ASR结果，不是人类听写真值。两模型同系列，不能视作独立证据。</p><table><tr><th>模型</th><th>识别</th><th>字符编辑距离</th><th>CER</th></tr>{asr_html}</table><img class="chart" src="reference_audio_timeline.png"><p>嘴形在开头已有变化，ASR首词约1.1秒；微笑/预备动作和ASR边界误差使这不足以证明准确的领先/落后量。不能由本图或轨道时长宣称口型同步。<a href="reference_asr.json">原ASR词时间戳</a> · <a href="asr_environment.json">模型修订与环境</a></p></section>
    <section><h2>总览与筛选</h2><div class="filters"><button aria-pressed="true" onclick="filter('all',this)">全部21条</button>{''.join(f'<button aria-pressed="false" onclick="filter(\'{k}\',this)">{v}</button>' for k,v in LABELS.items())}<button onclick="document.querySelectorAll('video').forEach(v=>v.pause())">暂停全部</button></div><p class="muted">数字为1–5分；未知不当作失败或通过。点击视频时间按钮定位证据；自动播放受浏览器限制时按播放键。</p><div class="scroll"><table class="overview-table"><thead><tr><th>视频</th><th>处置</th>{score_head}<th>指数</th><th>LUFS</th><th>结论</th></tr></thead><tbody>{''.join(table)}</tbody></table></div></section>
    <section><h2>加密复查对早期记录的修正</h2><p>末帧支持02的心形拉花；05确实转身；06未证实第二蛋黄；11未证实大量异常增液；13确实抬翼与落翼。早期三帧抽查的相关猜测不再沿用。本报告以更密的时序证据为准。</p><p>下一轮优先隔离19碰撞、15站立结尾、17单帆无人、20持续行车、14对折和04抬碗沿；每题先固定其他条件跑3种子作探索。07/12应先让关键细节可见。完整可控实验设计与评分规则见<a href="METHODOLOGY.txt">方法文档</a>，尚未执行新生成。</p></section>
    {''.join(cards)}<section><h2>检索依据与原始证据</h2><p>检索于2026-11-01；下列是方法来源，本地成片结论来自视频和实测文件。</p><ul>{sources_html}</ul><p><a href="media_metrics.json">全帧与音频诊断</a> · <a href="protocol.json">评分协议</a> · <a href="reviews.json">原始评审标注</a> · <a href="analyze_media.py">媒体分析代码</a> · <a href="transcribe_reference.py">本地ASR代码</a> · <a href="author_reviews.py">评审记录代码</a> · <a href="build_report.py">报告代码</a></p></section></main>
    <script>function filter(status,button){{document.querySelectorAll('article[data-status],tr[data-status]').forEach(x=>x.hidden=status!=='all'&&x.dataset.status!==status);document.querySelectorAll('.filters button[aria-pressed]').forEach(x=>x.setAttribute('aria-pressed',x===button));}}function seek(id,time){{let v=document.getElementById('video-'+id);v.currentTime=time;v.scrollIntoView({{block:'center'}});v.play().catch(()=>{{}});}}</script></html>'''
    (ROOT/'report.html').write_text(document)
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
