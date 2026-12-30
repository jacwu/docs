"""Build a clearance field for a vertical walking capsule with a rounded footprint.
A surface is included when it intersects the span between shin and head, relative
to the terrace, paving or indoor floor. Render foliage is not a solid wall."""
from pathlib import Path
import numpy as np,json,cv2
B=Path('build')
M=64
X0,Y0=-10,-8
W,H=M*20,M*24
r=.208
def uv(x,y):return (round((x-X0)*M),round((y-Y0)*M))
def to_uv(xy):return np.rint((xy-[X0,Y0])*M).astype('i')
def rect(a,b,c,d):cv2.rectangle(blocked,uv(a,b),uv(c,d),255,-1)
def disk(x,y,R):cv2.circle(blocked,uv(x,y),round(M*R),255,-1)
v=np.fromfile(B/'world.f32','f').reshape(-1,14)
f=np.fromfile(B/'world.u32','I').reshape(-1,3)
meshes=json.loads((B/'world.json').read_text())
blocked=np.zeros((H,W),'u1')
# Top-down floor survey, using the same elevations as villa.py and garden.py
yy,xx=np.indices((H,W),dtype='f');xx=xx/M+X0;yy=yy/M+Y0
stone=cv2.remap(np.load(B/'stone.npy'),(xx+10)*(785/20),(yy+.19)*(604/15.84),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def ground(x,y,flags=-.43):
    return np.select([y<.05,(abs(x)<5.36)&(y<3.19),(abs(x)<5.57)&(y<3.544),(abs(x)<5.79)&(y<3.914)],[0,-.009,-.151,-.291],default=flags)
z=ground(xx,yy,stone)
offset=0
for g,mat,s,n,it,name in meshes:
    tri=f[offset:offset+it];offset+=it
    if (g==14 and mat!=18) or g in (2,4,6,9,11,12,13,15,17,18,19,21,22,37,38) or mat in (42,43,47,48,49,50,51,52,67,72,78,79,101,102,104,106,110,114,118,123,165,166,167,170,177):continue
    p=v[tri,:3]
    low=p[:,:,2].min(1)
    high=p[:,:,2].max(1)
    mid=p.mean(1)
    x,y=mid[:,:2].T
    floor=ground(x,y)
    valid=(high>floor+.165)&(low<floor+1.77)&(x>-10)&(x<10)&(y>-8)&(y<16)
    if g==3:valid&=(high>.10)
    if not valid.any():continue
    polys=to_uv(p[valid,:,:2])
    for poly in polys:cv2.fillConvexPoly(blocked,poly,255)
# Openings stop at the physical edges of the furnished rooms.
rect(-10,-8,10,-7.425)
rect(-10,-8,-4.87,-.26);rect(4.93,-8,10,-.26)
rect(-10,-.47,-1.04,0);rect(1.04,-.47,10,0)
rect(-10,-8,-8.94,16);rect(8.94,-8,10,16);rect(-10,14.40,10,16)
# Outer cheek blocks of the loggia, trees, planting beds and basin coping.
for s in [-1,1]:
    rect(*((5.13,0,5.39,3.18) if s==1 else (-5.39,0,-5.13,3.18)))
    rect(*((5.30,3.14,5.57,3.55) if s==1 else (-5.57,3.14,-5.30,3.55)))
for a in [(-8.82,-7.58,1.5,13.26),(-7.72,-4.77,12.79,14.63),(4.19,9.04,12.56,14.57),(7.93,9.22,1,13.1),(5.66,8.53,.03,2.28),(-8.23,-5.83,0,2.31)]:
    rect(a[0]-.065,a[2]-.065,a[1]+.065,a[3]+.065)
disk(-2.65,7.22,1.467);disk(1.83,11.39,1.14)
disk(6.451,8.46,.35);disk(7.95,12.644,.64);disk(8.724,5.228,.75);disk(-8.65,12.41,.60)
# Seal tiny gaps in meshes. Distance is in metres, stored in 1/256 m units.
blocked=cv2.morphologyEx(blocked,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
distance=cv2.distanceTransform(255-blocked,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)/M
walk=(distance>=r).astype('u1')
_,labels=cv2.connectedComponents(walk)
start=uv(-1.875,11.82)
assert labels[start[1],start[0]]>0
can=labels==labels[start[1],start[0]]
distance[(walk!=0)&(~can)]=0
clearance=np.clip(np.rint(distance*256),0,255).astype('u1')
smooth=cv2.GaussianBlur(z,(0,0),M*.086)
height=np.clip(np.rint((smooth+.50)*500),0,255).astype('u1')
clearance.tofile(B/'clearance.u8')
height.tofile(B/'height.u8')
route=np.array(json.loads((B/'route.json').read_text()))
u=to_uv(route[:,:2])
ok=can[u[:,1],u[:,0]]
print('Free area %.2f m², valid route samples %d of %d'%(can.sum()/(M*M),ok.sum(),len(ok)))
if not ok.all():
 for v in np.split(np.flatnonzero(~ok),np.where(np.diff(np.flatnonzero(~ok))!=1)[0]+1):
    print('blocked at',v[0]+1,v[-1]+1,'xy',np.round(route[v[len(v)//2],:2],3))
dbg=np.zeros((H,W,3),'u1')+33
dbg[blocked==0]=(88,81,73)
dbg[can]=(206,213,226)
for y in range(-7,15):
    for x in range(-9,10):cv2.circle(dbg,uv(x,y),2,(128,127,125),-1)
for (x,y),valid in zip(u,ok):
    cv2.circle(dbg,(x,y),3,(16,142,43) if valid else (5,15,245),-1)
for key in (0,333,448,620,812,957,1379):
    cv2.circle(dbg,u[key],12,(33,164,229),3)
cv2.imwrite(str(B/'nav.png'),cv2.resize(dbg[::-1],(640,768),interpolation=cv2.INTER_AREA))
