"""Offline ASR cross-check; does not pass the requested sentence as a decoding hint."""
import json
import time
from pathlib import Path
from importlib.metadata import version
from faster_whisper import WhisperModel
from huggingface_hub import snapshot_download

ROOT=Path(__file__).resolve().parent
records=[]
for size in ('base','small'):
    t=time.monotonic()
    revision={'base':'ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66','small':'536b0662742c02347bc0e980a01041f333bce120'}[size]
    model_path=snapshot_download(repo_id=f'Systran/faster-whisper-{size}',revision=revision,cache_dir=str(ROOT/'.model_cache'),allow_patterns=['config.json','model.bin','tokenizer.json','vocabulary.txt'])
    model=WhisperModel(model_path,device='cpu',compute_type='int8',cpu_threads=6)
    segments,info=model.transcribe(str(ROOT/'audio/01_reference_host.wav'),language='zh',beam_size=5,temperature=0,condition_on_previous_text=False,vad_filter=False,word_timestamps=True)
    seg=[dict(start=s.start,end=s.end,text=s.text,avg_logprob=s.avg_logprob,no_speech_prob=s.no_speech_prob,words=[dict(start=w.start,end=w.end,word=w.word,probability=w.probability) for w in s.words or []]) for s in segments]
    row=dict(model=size,revision=revision,library='faster-whisper',version=version('faster-whisper'),device='cpu',compute_type='int8',language='zh',beam_size=5,initial_prompt=None,segments=seg,text=''.join(s['text'] for s in seg),elapsed_s=time.monotonic()-t)
    records.append(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
    (ROOT/'reference_asr.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
