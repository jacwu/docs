import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from film import *

config()
log(
    "GPU/CPU",
    scene.cycles.device,
    "samples",
    scene.cycles.samples,
    "resolution",
    scene.render.resolution_x,
)
render()
