"""Filter diffuse irradiance, partition for frustum culling, prepare glTF streams."""
import numpy as np, cv2, json, math
from pathlib import Path
from scipy.ndimage import distance_transform_edt
B=Path('build')
cv2.setNumThreads(5)
N,F,W,H,M=np.fromfile(B/'world.meta','I').astype(int)
def read(name):return json.loads((B/(name+'.json')).read_text())
mats=read('palette')
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),.000001)
def ubyte(x):return np.clip(x*255+.5,0,255).astype('u1')
# Compact HDR irradiance. Fill UV margins with the closest valid texel to avoid
# leaking black into the perimeters. Lightmap uses a cube-root transfer curve.
image=np.fromfile(B/'lighting.f32','f').reshape(H,W,3)
covered=(image[:,:,0]>=0)
print('Surface samples:',covered.sum(),flush=True)
rgb=np.cbrt(np.maximum(image,0))
del image
mask=covered.astype('f')
def blur(x,s):return cv2.GaussianBlur(x,(0,0),s)
soft=blur(mask,1.07)[:,:,None]
# Robust filtering in the linear domain preserves light energy from small windows.
smooth=blur(rgb**3,1.06)/np.maximum(soft,1e-6)
rgb=.26*rgb+.74*np.cbrt(smooth)
idx=distance_transform_edt(~covered,return_distances=False,return_indices=True)
rgb=rgb[idx[0],idx[1]]
lm=ubyte(rgb)
cv2.imwrite(str(B/'atlas.jpg'),lm[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,94,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
del rgb,mask,idx,soft,smooth
v=np.fromfile(B/'world.f32','f').reshape(-1,14)
f=np.fromfile(B/'world.u32','I').reshape(-1,3)
lit=np.fromfile(B/'lit.f32','f').reshape(-1,3)
assert len(v)==len(lit)
from extension import complete
v,f,lit,meshes=complete(v,f,lit,read('world'))
N,F=len(v),len(f)
groups={}
off=0
glass=(30,31,39,64,117,121,127,128,129)
flora=(42,43,47,48,49,50,51,52,79,101,102,104,110,114,118,123,177)
for g,m,start,n,tc,name in meshes:
    tri=f[off:off+tc];off+=tc
    p=v[start:start+n,:3]
    # Clip overhanging twigs inside the west wall. This corner of the dining
    # room cannot be seen from the original camera path.
    if g==14 and m in (79,18,19):
        penetration=(p[:,0]>-5.12)&(p[:,0]<-.1)&(p[:,1]<-.07)&(p[:,1]>-7.53)&(p[:,2]<3.8)
        if penetration.any():
            remove=penetration[tri-start].any(1)
            if m==79:remove=np.repeat(remove.reshape(-1,2).any(1),2)
            tri=tri[~remove]
            if not len(tri):continue
    center=p.mean(0)
    x,y,z=center
    zone='house' if g in (20,21,22,23,24,25,26,27,28,29,30,31,32) else ('view' if g in (13,14) else ('court' if g in (6,7,8,9,10,11,12,15,16,17,19,33,37,38) else 'villa'))
    if m in glass:style='window' if m in (30,31) and g not in [21,22,26,27] else 'glass'
    elif m in flora:style='foliage'
    elif m==174:style='water'
    elif m==173:style='jet'
    elif m in (165,166,167):style='stone'
    elif m==78:style='veil'
    else:style='stone'
    if m==47:zone='cypress'+str(int((x+22)/8))+'_'+str(int((y+13)/12))
    if m in (42,43,177,104,110,123,101,102,118) and g in (15,16,17,19,38):zone='plants'+('W' if x<-2 else 'E' if x>3 else 'N')
    if m in (48,49,50,51,52,106) and g in (10,11,12):zone='lemon'
    if m in (42,43) and g==18:zone='vine'+('W' if x<0 else 'E')
    if m in (79,47) and g==33:zone='east'
    key=(zone,mats[m]['map'],mats[m]['nmap'],style)
    groups.setdefault(key,[]).append((start,n,tri,m))
assert off==len(f)
def filtered(s,n,tri,m):
    """Filter across connected patches with similar normals only. Leave chart
    borders and silhouettes intact. The two unwrapped book pages can tolerate
    more diffusion than carved wood and the ridges of the tableware."""
    rgb=lit[s:s+n]
    geom=v[s:s+n]
    if n<20 or not (-7.6<geom[0,1]<-.1 and abs(geom[0,0])<5.1):return rgb
    if m in glass+flora or np.min(geom[:,12])>0:return rgb
    a=(tri-s).ravel()
    b=(np.roll(tri,-1,axis=1)-s).ravel()
    falloff=np.einsum('ij,ij->i',geom[a,3:6],geom[b,3:6])
    d=np.linalg.norm(geom[a,:3]-geom[b,:3],axis=1)
    keep=(geom[a,12]==0)&(geom[b,12]==0)&(falloff>.78)&(d<.093)
    if not keep.any():return rgb
    i,j=a[keep],b[keep]
    k=np.clip((falloff[keep]-.78)/.17,0,1)/(1+(d[keep]/.035)**2)
    from scipy.sparse import coo_matrix
    adj=coo_matrix((k,(i,j)),shape=(n,n)).tocsr()
    adj+=adj.T
    weight=np.array(adj.sum(1))
    for _ in range(9 if m==160 else 4 if m in (68,74,78,180,178) else 2):
        rgb=(adj@rgb+(weight*.36+.09)*rgb)/(weight*1.36+.09)
    return rgb
# Quantization uses packed bytes on disk and standard glTF accessors at runtime.
# Position is rounded to 0.061mm, UVs to 1/32768 of a tile.
desc=[]
with (B/'pack.bin').open('wb') as fd:
    for (zone,tex,normtex,style),items in groups.items():
        count=0
        vv=[];ii=[];mm=[];ll=[]
        for s,n,tri,m in items:
            vv.append(v[s:s+n]);ii.append(tri-s+count);ll.append(filtered(s,n,tri,m));mm.append(np.full(n,m,'i'))
            count+=n
        geo=np.concatenate(vv)
        tri=np.concatenate(ii).astype('u4')
        gi=np.concatenate(ll)
        mat=np.concatenate(mm)
        colors=np.array([m['rgb'] for m in mats],'f')[mat]*geo[:,8:11]
        base=np.minimum(np.maximum(colors.max(0),.01),3.)
        albedo=colors/base
        # Standard glTF coordinates (+Y up), with the root restored to Blender space at runtime.
        xyz=geo[:,[0,2,1]].copy();xyz[:,2]*=-1
        xyz=(np.round(xyz*16384)/16384).astype('f')
        ns=norm(geo[:,[3,5,4]]);ns[:,2]*=-1
        ns[np.linalg.norm(ns,axis=1)<.01]=[0,1,0]
        sn=np.round(np.clip(ns,-1,1)*127).astype('i1')
        uv=geo[:,6:8].copy()
        if not tex:uv[:]=0
        # Every cypress spray uses two connected triangles with four vertices.
        # Each one gets a taper and several smaller branches in the shader.
        needles=mat==47
        if needles.any():
            uv[needles]=np.tile([[.5,0],[1,.48],[0,.44],[.5,1]],(needles.sum()//4,1))
        uv[:,1]=1-uv[:,1]
        uv=np.round(uv*32768)/32768
        rough=np.array([m['rough'] for m in mats],'f')[mat]
        metal=np.array([m['metal'] for m in mats],'f')[mat]
        strength=np.array([m['strength'] for m in mats],'f')[mat]
        sat=np.array([m['sat'] for m in mats],'f')[mat]
        packed=np.zeros((count,40),'u1')
        packed[:,0:12].view('<f')[:]=xyz
        packed[:,12:15].view('i1')[:]=sn
        packed[:,16:24].view('<f')[:]=uv
        packed[:,24:27]=ubyte(albedo)
        packed[:,28:32]=ubyte(np.stack([rough,metal,strength*.5,sat*.5],1))
        packed[:,32:35]=ubyte(np.cbrt(gi))
        packed[:,35]=ubyte((mat==47)*.25+(mat==48)*.5+(mat==42)*.75+(mat==106)*1.0)
        packed[:,36:40].view('<u2')[:]=np.clip(geo[:,12:14]/[W,H]*65535+.5,0,65535).astype('<u2')
        packed.tofile(fd);tri.tofile(fd)
        desc.append(dict(zone=zone,style=style,map=tex,normal=normtex,base=base.tolist(),
            n=count,i=tri.size,min=xyz.min(0).tolist(),max=xyz.max(0).tolist(),ids=list(set(i[3] for i in items))))
(B/'pack.json').write_text(json.dumps(desc))
print(len(desc),'spatial batches;',N,'vertices',sum(m['i']//3 for m in desc),'triangles')
