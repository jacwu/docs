
from pathlib import Path
import os, json, time, hashlib
os.environ['HF_HUB_DOWNLOAD_TIMEOUT'] = '120'
os.environ['HF_HUB_ETAG_TIMEOUT'] = '30'
from huggingface_hub import HfApi, hf_hub_download
base = Path('/content')
status = base / 'h3_download_status.json'
def stage(name, **extra):
    status.write_text(json.dumps(dict(stage=name, time=time.time(), **extra)))
    print(name, extra, flush=True)
files = [
 'diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors',
 'text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors',
 'vae/minimax_h3_video_vae_int8_convrot.safetensors',
 'vae/minimax_h3_audio_vae_fp32.safetensors',
]
try:
    info = HfApi().model_info('Comfy-Org/MiniMax-H3', files_metadata=True)
    metadata = {s.rfilename:s for s in info.siblings}
    manifest = dict(repo='Comfy-Org/MiniMax-H3', revision=info.sha, files=[])
    for i, name in enumerate(files):
        stage('downloading', file=name, completed=i, total=4)
        path = Path(hf_hub_download('Comfy-Org/MiniMax-H3', name, revision=info.sha, local_dir='/content/ComfyUI/models'))
        meta = metadata[name]
        assert path.stat().st_size == meta.size, 'size mismatch: ' + name
        stage('verifying', file=name, completed=i, total=4)
        digest = hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(16*1024*1024), b''):
                digest.update(chunk)
        actual = digest.hexdigest()
        expected = getattr(meta.lfs, 'sha256', None) if meta.lfs else None
        if expected:
            assert actual == expected, 'SHA256 mismatch: ' + name
        manifest['files'].append(dict(file=name, bytes=path.stat().st_size, sha256=actual, verified=bool(expected)))
        (base / 'h3_model_manifest.json').write_text(json.dumps(manifest, indent=2))
    stage('ready', completed=4, total=4)
except Exception as exc:
    stage('failed', error=str(exc))
    raise
