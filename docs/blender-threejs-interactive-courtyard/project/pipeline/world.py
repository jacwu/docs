"""Expand instances for unique lighting. Preserve author space (+Z up) in
intermediates and compute a second parameterization for large flat surfaces."""
import os,json,collections,math
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
B=Path('build')
DENSITY=float(os.getenv('DENSITY','25'))
ATLAS=4096
MARGIN=4
def read(s):return json.loads((B/(s+'.json')).read_text())
desc=read('lod')
mats=read('palette')
vt=[];faces=[];meshes=[];charts=[]
water=[165,166,167,173,174]
glass=[30,31,39,64,117,121,127,128,129]
flora=[42,43,47,48,49,50,51,52,67,79,101,102,104,110,114,118,123,177]
def flatgroups(p,f,mat):
    # Restrict the UV2 atlas to surfaces where interpolation between corner
    # irradiances is visibly insufficient. Small props get vertex irradiance.
    if mat==10:
        return [(np.arange(len(f)),p[:,:2],DENSITY*1.4)]
    pts=p[f]
    cross=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
    weight=np.linalg.norm(cross,axis=1)
    if weight.max()<.002:return []
    normal=cross/np.maximum(1e-9,weight[:,None])
    ix=np.where(weight>.00009)[0]
    pairs=np.stack((f[ix],np.roll(f[ix],-1,axis=1)),axis=2).reshape(-1,2)
    select=np.repeat(ix,3)
    links=coo_matrix((np.ones(len(pairs)),(pairs[:,0],pairs[:,1])),shape=(len(p),len(p)))
    _,label=connected_components(links,directed=False)
    # Coplanar contiguous faces, even in a mesh with many beveled boxes.
    key=np.column_stack([label[f[ix,0]],np.rint(normal[ix]*40).astype('i')])
    _,t=np.unique(key,axis=0,return_inverse=True)
    t=t.ravel()
    totals=np.bincount(t,weights=weight[ix])
    order=np.argsort(t)
    regions=[]
    for group in np.split(ix[order],np.where(np.diff(t[order]))[0]+1):
        area=weight[group].sum()*.5
        if area<.010:continue
        ids=np.unique(f[group].ravel())
        a=p[ids]
        n=normal[group[weight[group].argmax()]]
        axis=np.argmax(abs(n))
        c=np.delete(a,axis,axis=1).copy()
        dim=np.ptp(c,axis=0)
        if dim.min()<.025 or dim.prod()>5.*area:continue
        center=a.mean(0)
        x,y,z=center
        scale=DENSITY
        if z<-.55 or z>4.35 or (y<-.05 and z<-.055) or y>14.79 or abs(x)>9.42 or y<-7.65:scale*=.28
        elif y<-.06 and abs(x)<5.1:
            # Dense UVs on the table, kitchen worksurfaces and the visible tile floor.
            if .62<z<1.35 and abs(x)<4.96 and -7.4<y<-2:scale*=5.
            else:scale*=1.95
        elif y<4. and abs(x)<5.5:scale*=1.45
        elif abs(x)>5.35 and y<0:scale*=.58
        if area<.2:scale*=1.35
        if dim.max()*scale>ATLAS-2*MARGIN-2:scale=(ATLAS-2*MARGIN-2)/dim.max()
        regions.append((group,c,scale))
    return regions
offset=0
with (B/'lod.bin').open('rb') as fd:
    for d in desc:
        geo=np.fromfile(fd,'<f',count=d['n']*11).reshape(-1,11)
        fi=np.fromfile(fd,'<u4',count=d['i']).reshape(-1,3)
        mat=d['mat']
        for group,xfrm in d['instances']:
            matrix=np.array(xfrm,'f').reshape(3,4)
            linear=matrix[:,:3]
            if abs(np.linalg.det(linear))<1e-12:continue
            a=geo.copy()
            a[:,:3]=a[:,:3]@linear.T+matrix[:,3]
            a[:,3:6]=a[:,3:6]@np.linalg.inv(linear)
            a[:,3:6]/=np.maximum(np.linalg.norm(a[:,3:6],axis=1,keepdims=True),1e-12)
            f=fi.copy() if np.linalg.det(linear)>0 else fi[:,::-1].copy()
            lo=a[:,:3].min(0);hi=a[:,:3].max(0)
            if (hi-lo).max()<.001:continue
            verts=np.zeros((len(a),14),'f')
            verts[:,:11]=a
            verts[:,11]=mat
            if mat not in water+glass+flora and mat not in (19,106,168,170) and (hi-lo).max()>.24 and group not in (13,14,15,16,17,18,19,38):
                regions=flatgroups(a[:,:3],f,mat)
                # Duplicate only shared corners that border more than one chart.
                if regions:
                    ids=np.zeros(len(f),dtype='i')
                    for r,(g,c,s) in enumerate(regions):ids[g]=r+1
                    split=f.astype('int64')+ids[:,None]*len(a)
                    unique,inv=np.unique(split.ravel(),return_inverse=True)
                    verts=verts[unique%len(a)]
                    f=inv.astype('u4').reshape(-1,3)
                    for r,(g,c,s) in enumerate(regions):
                        vi=np.unique(f[g])
                        q=(c-c.min(0))*s
                        if np.ptp(q[:,0])<np.ptp(q[:,1]):q=q[:,::-1]
                        w,h=np.ceil(q.max(0)).astype(int)+1+2*MARGIN
                        charts.append((int(w),int(h),vi+offset,q))
            vt.append(verts);faces.append(f+offset)
            meshes.append([group,mat,offset,len(verts),len(f),d['name']])
            offset+=len(verts)
assert fd.closed
v=np.concatenate(vt)
f=np.concatenate(faces).astype('<u4')
order=sorted(charts,key=lambda a:(-a[1],-a[0]))
# Skyline packing. Align to two pixels so the first downsample is well defined.
profile=np.zeros(ATLAS//2,dtype=np.int32)
for w,h,vid,c in order:
    from scipy.ndimage import maximum_filter1d
    w2=(w+1)//2
    heights=maximum_filter1d(profile,w2,origin=-(w2//2))[:len(profile)-w2+1]
    x=heights.argmin()
    y=heights[x]
    assert y>=profile[x:x+w2].max()
    profile[x:x+w2]=y+h
    v[vid,12:14]=(c+[2*x+MARGIN+.5,y+MARGIN+.5])
H=int(math.ceil(profile.max()/64)*64)
print('World',len(v),'verts,',len(f),'triangles;',len(charts),'charts',ATLAS,H,'texture area',int(sum(w*h for w,h,*_ in charts)),flush=True)
if H>6000:raise RuntimeError('Decrease DENSITY for this scene.')
v.astype('<f').tofile(B/'world.f32')
f.tofile(B/'world.u32')
(B/'world.json').write_text(json.dumps(meshes,ensure_ascii=False))
np.array([len(v),len(f),ATLAS,H,len(mats)],'<u4').tofile(B/'world.meta')
