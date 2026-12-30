"""Independent actor rig stream: original meshes and authored two-frame animation tracks."""
import bpy,numpy as np,json,collections
from pathlib import Path
B=Path('build')
mats=json.loads((B/'palette.json').read_text())
color={x['name']:np.array(x['rgb'],'f') for x in mats}
roots=[o for o in bpy.context.scene.objects if o.type=='EMPTY' and o.users_collection[0].name.startswith('40') and o.children]
print([o.name for o in roots],flush=True)
def read(items,attr,l,d='f'):
    x=np.zeros((len(items),l),d);items.foreach_get(attr,x.ravel());return x
desc=[]
with (B/'rig.bin').open('wb') as fd:
    for root in roots:
        geo=[];ix=[];cnt=0
        for o in root.children:
            if o.type!='MESH':continue
            m=o.data;m.calc_loop_triangles()
            xyz=read(m.vertices,'co',3);norm=read(m.vertices,'normal',3)
            f=read(m.loop_triangles,'vertices',3,'i')
            name=m.materials[0].name
            tint=color[name].copy()
            if 'twill' in name:tint=np.array([.026,.036,.056],'f')
            if 'Marled' in name:tint=np.array([.18,.166,.145],'f')
            geo.append(np.column_stack((xyz,norm,np.tile(tint,[len(xyz),1]))))
            ix.append(f+cnt);cnt+=len(xyz)
        geo=np.concatenate(geo);ix=np.concatenate(ix)
        geo.astype('f').tofile(fd);ix.astype('I').tofile(fd)
        desc.append([root.name,len(geo),ix.size])
    frames=[]
    for i in range(1,1384,2):
        bpy.context.scene.frame_set(i)
        frames.append([(*o.location,*o.rotation_quaternion[1:],o.rotation_quaternion[0],*o.scale) for o in roots])
    np.array(frames,'f').tofile(fd)
    print('rig',len(frames),'poses',fd.tell(),'bytes')
(B/'rig.json').write_text(json.dumps(desc,ensure_ascii=False))
