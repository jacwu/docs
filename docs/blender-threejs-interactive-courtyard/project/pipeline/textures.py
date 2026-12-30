"""Texture mip sources and low-res linear albedo for diffuse interreflection."""
import cv2,numpy as np,os,json
from pathlib import Path
B=Path('build')
A=Path(os.environ.get('MASTER','../publish/Limonaia'))/'assets'
T=B/'images'
T.mkdir(exist_ok=True)
mats=json.loads((B/'materials.json').read_text())
cv2.setNumThreads(4)
def image(p,size):
    a=cv2.imread(str(A/p),cv2.IMREAD_COLOR)
    if a is None:raise ValueError(p)
    h,w=a.shape[:2]
    if size<max(h,w):a=cv2.resize(a,(round(w*size/max(w,h)),round(h*size/max(w,h))),interpolation=cv2.INTER_AREA)
    return a
def save(p,img,q=88):
    cv2.imwrite(str(T/p),img,[cv2.IMWRITE_JPEG_QUALITY,q])
def linear(a):
    a=a.astype('f')/255
    return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
cache={}
def write(tex,size,q):
    k=tex,size
    if k in cache:return cache[k]
    key='t%03d.jpg'%len(cache)
    save(key,image(tex,size),q)
    cache[k]=key
    return key
low=[]
for i,m in enumerate(mats):
    sz=512
    if i in [0,6,8,9,10,12,15,18,44,160]:sz=1536
    elif i<19 or i in [45,48,49,50,51,52,63,69,70,100,106,109,119,120,161,162,175,179]:sz=1024
    if i in (10,9,160):sz=2048
    if i in (101,102,110,123):m['rgb']=[1,1,1]
    if i in (101,102,104,110,114,118,123):m['rough']=.72
    if i in (98,99):m.update(metal=.72,rough=.34)
    if i==106:m['rough']=.38
    m['map']=write(m['tex'],sz,90 if sz>512 else 86) if m['tex'] else ''
    nsize=min(sz,768) if i!=10 else 2048
    m['nmap']=write(m['normal'],nsize,86) if m['normal'] and (i<=18 or i in [44,45,48,63,70,100,106,109,175,179]) else ''
    if m['map']:
        a=linear(image(m['tex'],64))[::-1,:,::-1]
        a=cv2.resize(a,(64,64))
        a= a*m['sat']+(1-m['sat'])*np.max(a,axis=2,keepdims=True)
    else:a=np.ones((64,64,3),'f')
    if m['metal']>.2:a*=.5
    low.append(a*np.array(m['rgb'],'f'))
np.stack(low).astype('f').tofile(B/'albedo.f32')
(B/'palette.json').write_text(json.dumps(mats,ensure_ascii=False))
sky=cv2.imread(str(A/'qwantani/qwantani_8k.hdr'),-1)
# Compress dynamic range smoothly, reconstruct radiance in the shader.
sky=cv2.resize(sky,(4096,2048),interpolation=cv2.INTER_AREA)[:,:,::-1]
l=sky[::8,::8].copy()
l=np.minimum(l,[2.2,2.38,2.7])*[1.99,1.64,1.15]
l.astype('f').tofile(B/'env.f32')
sky=sky*np.array([1.17,1.075,.94],'f')
a=np.sqrt(sky/(sky+.78))
save('sky.jpg',np.clip(a[:,:,::-1]*255+.5,0,255).astype('u1'),94)
print(len(cache)+1,'images',round(sum(f.stat().st_size for f in T.glob('*.jpg'))/1e6,1),'MB')
