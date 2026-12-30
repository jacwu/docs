"""Read the Limonaia master without saving. Run using Blender in background mode."""
from pathlib import Path
import collections, json, sys, os
import bpy
import numpy as np

base = Path(bpy.data.filepath).parent
sys.path.insert(0, str(base/'src'))
import walk
out = Path('build')
out.mkdir(exist_ok=True)
scene = bpy.context.scene
scene.frame_set(958)
assert abs(scene.camera.data.lens-21.8)<0.01
assets = base/'assets'
materials = []
byMat = {}
def getmat(mat):
    # The palette is stable in the original Limonaia.blend. Use the material
    # names recorded with this release to allow reordering in future files.
    return byMat[mat.name]

namesPath = Path('pipeline/palette.json')
if not namesPath.exists():
    namesPath.write_text(json.dumps([m.name for m in bpy.data.materials],ensure_ascii=False,indent=1))
for i,name in enumerate(json.loads(namesPath.read_text())):
    m=bpy.data.materials[name]
    byMat[name]=i
    ns = list(m.node_tree.nodes) if m.node_tree else []
    tex=[n for n in ns if n.type=='TEX_IMAGE' and n.image]
    def rel(t):
        return Path(bpy.path.abspath(t.image.filepath)).resolve().relative_to(assets.resolve()).as_posix()
    rgb = list(m.diffuse_color)[:3]
    bs = next((n for n in ns if n.type=='BSDF_PRINCIPLED'),None)
    rough = float(bs.inputs['Roughness'].default_value) if bs else .14
    metal = float(bs.inputs['Metallic'].default_value) if bs else 0.
    useTint=any(n.type=='VERTEX_COLOR' for n in ns)
    if bs and bs.inputs['Base Color'].links:
        n=bs.inputs['Base Color'].links[0].from_node
        if n.type=='VALTORGB': rgb=list(n.color_ramp.evaluate(.5))[:3]
    if useTint: rgb=[1]*3
    t1=next((t for t in tex if t.image.colorspace_settings.name!='Non-Color'),None)
    if t1:rgb=[1]*3
    scale=[1.,1.]
    turn=False
    if t1 and t1.inputs[0].links:
        n=t1.inputs[0].links[0].from_node
        if n.type=='VECT_MATH' and n.operation=='MULTIPLY':
            scale=list(n.inputs[1].default_value)[:2]
            n=n.inputs[0].links[0].from_node
        turn=n.type=='COMBXYZ' or n.bl_idname=='ShaderNodeCombineXYZ'
    t2=next((t for t in tex if 'nor_gl' in t.image.name),None)
    strength=next((float(n.inputs['Strength'].default_value) for n in ns if n.type=='NORMAL_MAP'),0)
    saturation=next((float(n.inputs['Saturation'].default_value) for n in ns if n.type=='HUE_SAT'),1.)
    if t1:
        mul=next((n for n in ns if n.type=='MIX_RGB' and n.blend_type=='MULTIPLY' and not n.inputs[2].links and n.inputs[1].links),None)
        if mul: rgb=list(mul.inputs[2].default_value)[:3]
    if i in (48,49,50,51,52):rgb=[1.02,1.025,.87]
    if i in [30,31,39,64,117,121,127,128,129]: rgb=list(m.diffuse_color)[:3]
    materials.append(dict(name=name,rgb=rgb,rough=rough,metal=metal,tint=useTint,sat=saturation,tex=rel(t1) if t1 else '',
        normal=rel(t2) if t2 else '',strength=strength,scale=scale,turn=turn))
(out/'materials.json').write_text(json.dumps(materials,ensure_ascii=False))
(out/'route.json').write_text(json.dumps([[round(float(v),6) for v in (*pos,*rot,f,e)] for pos,rot,f,e in (walk.position(i/30) for i in range(1380))]))
print('Materials, camera poses ready',flush=True)

def read(items,prop,width=1,dtype='f'):
    a=np.empty(len(items)*width,dtype=dtype)
    items.foreach_get(prop,a)
    return a.reshape(-1,width) if width>1 else a
def grid_index(idx):
    a,b,c,d=idx[...,:-1,:-1].ravel(),idx[...,:-1,1:].ravel(),idx[...,1:,1:].ravel(),idx[...,1:,:-1].ravel()
    return np.stack([a,b,c,c,d,a],1).reshape(-1,3)

def get_geo(m):
    xyz=read(m.vertices,'co',3)
    lv=read(m.loops,'vertex_index',1,'i')
    ns=read(m.corner_normals,'vector',3)
    uv=read(m.uv_layers.active.data,'uv',2) if m.uv_layers.active else np.zeros((len(lv),2),'f')
    color=m.color_attributes.get('Tint')
    if color:
        assert color.domain=='POINT'
        cols=read(color.data,'color',4)[:,:3]
    else:
        cols=np.ones((len(xyz),3),'f')
    ma=[getmat(a) for a in m.materials if a]
    main=ma[0]
    if materials[main]['turn']:uv=uv[:,::-1]
    uv=uv*np.array(materials[main]['scale'],'f')
    # Sample parametric surfaces by entire rows, preserving UVs, shadows,
    # and natural silhouettes; never throw away arbitrary half-triangles.
    if m.name.startswith(('Irregular flags','Citrus foliage','Citrus young','Foliage • sun','Italian cypress','Olivo')):
        first=np.zeros(len(xyz),'i')
        first[lv]=np.arange(len(lv),dtype='i')
        v=np.column_stack((xyz,ns[first],uv[first],cols))
        if m.name.startswith('Irregular flags'):
            np.save(out/'stone.npy',xyz[:,2].reshape(605,786))
            gx=np.r_[np.arange(0,785,5),785]
            gy=np.r_[np.arange(0,604,5),604]
            tri=grid_index(gy[:,None]*786+gx[None,:])
        elif m.name.startswith(('Italian cypress','Olivo')):
            cy=main==47
            stride=14 if cy else 5
            ids=np.arange(len(v),dtype='i').reshape(-1,4)[::stride]
            pv=xyz[ids]
            mid=pv.mean(1,keepdims=True)
            v[ids,:3]=mid+(pv-mid)*(2.21 if cy else 1.67)
            tri=ids[:,[0,2,1,1,2,3]].reshape(-1,3)
        else:
            detail=10 if 'foliage' in m.name else 9 if 'young' in m.name else 14
            full=detail==14
            ids=np.arange(len(v),dtype='i').reshape(-1,detail,3)
            rows=np.round(np.linspace(0,detail-1,7 if full else 5)).astype(int)
            if full: tri=grid_index(ids[:,rows])
            else: tri=grid_index(ids[:,rows,::2])
        keep,inv=np.unique(tri.ravel(),return_inverse=True)
        yield main,v[keep],inv.ravel()
        return
    m.calc_loop_triangles()
    tri=read(m.loop_triangles,'loops',3,'i')
    which=read(m.loop_triangles,'material_index',1,'i') if len(ma)>1 else None
    for j,mat in enumerate(ma):
        f=(tri[which==j] if which is not None else tri).ravel()
        if not len(f):continue
        ids=lv[f]
        values=np.column_stack((xyz[ids],ns[f],uv[f],cols[ids])).astype('f',order='C')
        if not np.isfinite(values).all():raise ValueError('invalid mesh '+m.name)
        values[values==0]=0
        keys=values.view('V44').ravel()
        _,take,index=np.unique(keys,return_index=True,return_inverse=True)
        yield mat,values[take],index.ravel()

def mat44(ob):return [round(float(t),8) for row in list(ob.matrix_world)[:3] for t in row]
unique=collections.defaultdict(list)
deps=bpy.context.evaluated_depsgraph_get()
for o in scene.objects:
    if o.type not in ('MESH','FONT','CURVE') or o.hide_render or not o.visible_camera:continue
    group=int(o.users_collection[0].name[:2])
    if group>=39:continue
    unique[o.data.name].append((group,mat44(o),o))
desc=[]
with (out/'raw.bin').open('wb') as fd:
    for name,instances in unique.items():
        group,matx,o=instances[0]
        # Most distant bevels contribute little. Keep architectural edges and
        # solidified linen, and retain precise topology for small ceramics.
        m=o.data
        if o.type!="MESH":
            m=o.evaluated_get(deps).to_mesh()
            print("Converted",o.name,len(m.vertices))
        if o.modifiers and (group in [1,3,5,7,20,21,24,26] and len(m.polygons)<1800 or o.modifiers[0].type=='SOLIDIFY'):
            m=o.evaluated_get(deps).data
        for mat,v,index in get_geo(m):
            # Preserve the complete forms of the fruit players can inspect close up.
            batches=([a for a in instances if a[0] not in (11,12)], [a for a in instances if a[0] in (11,12)]) if mat==106 else (instances,)
            for batch in batches:
                if not batch:continue
                d=dict(name=name,mat=mat,group=batch[0][0],n=len(v),i=len(index),instances=[(g,matx) for g,matx,_ in batch])
                desc.append(d)
                fd.write(v.astype('<f').tobytes())
                fd.write(index.astype('<u4').tobytes())
(out/'raw.json').write_text(json.dumps(desc,ensure_ascii=False))
print('Exported',len(desc),'meshes, after grid reduction',sum(d['i']*len(d['instances'])//3 for d in desc),'triangles')
