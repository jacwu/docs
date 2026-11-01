
from pathlib import Path
import subprocess, sys, json, time, shutil
base = Path('/content')
status = base / 'h3_setup_status.json'
def stage(name, **extra):
    status.write_text(json.dumps(dict(stage=name, time=time.time(), **extra)))
    print(name, flush=True)
def run(args, **kw):
    subprocess.run(args, check=True, **kw)
try:
    stage('installing')
    repo = base / 'ComfyUI'
    if not (repo / '.git').exists():
        run(['git', 'clone', '--depth', '1', 'https://github.com/Comfy-Org/ComfyUI.git', str(repo)], timeout=240)
    stage('pytorch-cu130')
    run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'torch', 'torchvision', 'torchaudio', '--index-url', 'https://download.pytorch.org/whl/cu130', '--timeout', '30', '--retries', '2'], timeout=1200)
    stage('comfyui-dependencies')
    run([sys.executable, '-m', 'pip', 'install', '-r', str(repo / 'requirements.txt'), 'huggingface_hub', '--timeout', '30', '--retries', '2'], timeout=1200)
    if not shutil.which('ffmpeg'):
        run(['apt-get', 'update'], timeout=180)
        run(['apt-get', 'install', '-y', 'ffmpeg'], timeout=180)
    run([sys.executable, '-c', 'import torch, torchaudio, comfy_kitchen; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))'], timeout=120)
    rev = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    (base / 'h3_comfy_revision.txt').write_text(rev)
    run([sys.executable, '-m', 'pip', 'freeze'], stdout=open(base / 'h3_requirements_lock.txt', 'w'), timeout=60)
    stage('ready', revision=rev)
except Exception as exc:
    stage('failed', error=str(exc))
    raise
