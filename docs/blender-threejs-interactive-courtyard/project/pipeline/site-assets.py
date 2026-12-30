from pathlib import Path
import json,cv2,shutil,os
B=Path('build')
P=Path('public/assets')
P.mkdir(exist_ok=True,parents=True)
for name in ('Limonaia.glb','clearance.u8','height.u8','images/sky.jpg','atlas.jpg','rig.json','rig.bin'):
    shutil.copy2(B/name,P/Path(name).name)
route=json.loads((B/'route.json').read_text())
trim=json.loads(Path('pipeline/trim.json').read_text())
for i,q in enumerate(route):q[7]=round(q[7]+trim[i],4)
(P/'camera.json').write_text(json.dumps(route,separators=(',',':')))
for i,f in enumerate([958,334,449,621,813,1,1359]):
    img=Path(f'qa/s{f}.jpg')
    if img.exists():
        cv2.imwrite(str(P/('view%d.jpg'%(i+1))),cv2.resize(cv2.imread(str(img)),(192,108),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,87])
    elif not (P/('view%d.jpg'%(i+1))).exists():raise RuntimeError('No view thumbnails')
