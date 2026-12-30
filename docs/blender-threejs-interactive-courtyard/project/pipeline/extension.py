"""Complete the orchard below the parapet where the master camera never looked.
These supplemental meshes are bundled in the GLB. Terrain normals and an
approximation to diffuse sky are analytic. Shrubs reuse the actual garden scans."""
import numpy as np
def complete(v,f,lit,meshes):
    rows=[];triangles=[];gi=[];items=[]
    rng=np.random.default_rng(1703)
    count=len(v)
    def add(name,a,q,b,mat):
        nonlocal count
        rows.append(a);gi.append(b);triangles.append(q+count)
        items.append([13,mat,count,len(a),len(q),name]);count+=len(a)
    def terrain(x,y):
        z=-2.88-.105*np.maximum(0,y-19.1)-.008*np.maximum(0,y-28)**2
        return z+.13*np.cos(x*.59+y*.32)+.133*np.sin(x*.21-y*.62)+.061*np.sin(x*2.7-y*.99)
    x,y=np.meshgrid(np.linspace(-32.,32.,217),np.linspace(13.52,58.,157))
    z=terrain(x,y)
    h,w=x.shape
    k=np.arange(h*w).reshape(h,w)[:-1,:-1].ravel()
    t=np.column_stack([k,k+1,k+w+1,k+w+1,k+w,k]).reshape(-1,3).astype('u4')
    dy,dx=np.gradient(z,y[1,0]-y[0,0],x[0,1]-x[0,0])
    a=np.zeros((h*w,14),'f')
    a[:,:3]=np.stack([x,y,z],2).reshape(-1,3)
    a[:,3:6]=np.stack([-dx,-dy,np.ones_like(x)],2).reshape(-1,3)
    a[:,3:6]/=np.linalg.norm(a[:,3:6],axis=1)[:,None]
    a[:,6:8]=a[:,:2]/2.65
    path=np.abs(y-24.-np.sin(.38*x)*1.75)
    mix=np.clip((path-.49)/.41,0,1).ravel()[:,None]
    base=(.79+.16*np.sin(x*1.95+y*.78)+.14*np.cos(x*.42-y*1.58)+rng.random(x.shape)*.20).ravel()[:,None]
    a[:,8:11]=(mix*np.array([1.80,2.53,1.29])+(1-mix)*np.array([4.65,4.7,3.85]))*base
    # Break up the continuous colour field below the olive canopy.
    patch=np.cos(x*3.21+y*.74)*np.cos(y*3.14)+.39*np.sin(x*1.71-y*2.8)
    a[:,8:11]*=(.88+.17*patch.ravel())[:,None]
    a[:,11]=11
    add('Orchard • terraced hillside',a,t,np.tile([.181,.185,.218],(len(a),1)).astype('f'),11)
    proto=[];offset=0
    for group,m,s,n,it,name in meshes:
        if m==118 and group==14 and name not in (p[0] for p in proto):
            proto.append((name,s,n,f[offset:offset+it]-s))
        offset+=it
    for i in range(115):
        x=rng.uniform(-17,16);y=rng.uniform(16.8,35.5)
        if i<30:x=rng.uniform(-11,11);y=rng.uniform(15.7,20.5)
        if abs(y-24.-np.sin(.38*x)*1.75)<1.3:continue
        _,s,n,q=proto[rng.integers(len(proto))]
        a=v[s:s+n].copy();sky=lit[s:s+n].copy()
        a[:,:2]-=a[:,:2].mean(0)
        a[:,2]-=a[:,2].min()
        angle=rng.uniform(0,np.pi*2)
        rot=np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
        a[:,:2]=a[:,:2]@rot
        a[:,3:5]=a[:,3:5]@rot
        a[:,:3]*=rng.uniform(.46,1.76)/a[:,2].max()
        a[:,0]+=x;a[:,1]+=y;a[:,2]+=terrain(x,y)-.155
        a[:,8:11]*=rng.uniform(.68,1.25)
        add('Orchard • myrtle',a,q,sky,118)
    # Keep a wall on the open side of the model staircase. A bright, recessed
    # frosted opening remains above the landing, seen from the dining room.
    pts=[[2.96,-12.60,-.13],[2.96,-9.40,-.13],[2.96,-9.4,3.12],[2.96,-12.60,3.12]]
    a=np.zeros((4,14),'f')
    a[:,:3]=pts;a[:,3]=-1;a[:,6:8]=np.array(pts)[:,1:]/2.3;a[:,8:11]=1;a[:,11]=3
    add('Passage • return wall',a,np.array([[0,2,1],[0,3,2]],'u4'),np.tile([.053,.044,.031],(4,1)).astype('f'),3)
    return np.concatenate([v,*rows]),np.concatenate([f,*triangles]),np.concatenate([lit,*gi]),meshes+items
