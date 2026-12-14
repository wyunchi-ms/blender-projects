"""Extract the editable V2 ride for the lightweight 2D review renderer."""
import bpy, math, json, numpy as np
from pathlib import Path
from mathutils import Vector, Euler, Matrix
from collections import Counter
rush=bpy.data.filepath.endswith('_Rush.blend')
out=Path(__file__).resolve().parents[1]/'.venv'/('rush' if rush else 'ride')
out.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene
assert s.frame_end==7200
fps=60 if rush else 30
times=np.arange(0,7200,60//fps)+1
objects=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith('雾海')]
materials=list(bpy.data.materials)
print('input',len(objects),Counter(o.name.split('.')[0].split()[0] for o in objects).most_common(25),flush=True)
print([(i,m.name) for i,m in enumerate(materials)],flush=True)
def curves(o):
    a=o.animation_data
    if a is None or a.action is None:return []
    return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
def arr(coll,key,width,dtype='f'):
    a=np.empty(len(coll)*width,dtype=dtype)
    coll.foreach_get(key,a)
    return a.reshape(-1,width)
def read_mesh(m):
    m.calc_loop_triangles()
    pos=arr(m.vertices,'co',3)
    normals=arr(m.vertices,'normal',3)
    tri=arr(m.loop_triangles,'vertices',3,'i')
    slots=np.array([materials.index(x) for x in m.materials])
    ids=np.zeros(len(pos),'f')
    if len(slots)==1:ids[:]=slots[0]
    else:
        mat=slots[arr(m.loop_triangles,'material_index',1,'i').ravel()]
        for i in range(3):ids[tri[:,i]]=mat
    return np.column_stack((pos,normals,ids)),tri
def write_mesh(idx,data,tri):
    np.save(out/f'v{idx}.npy',data.astype('f'))
    np.save(out/f'i{idx}.npy',tri.astype('i'))
items={};descs=[];models=[]
def geometry(o):
    me=o.data
    if me in items:return items[me]
    i=items[me]=len(items)
    data,tri=read_mesh(me)
    xyz=data[:,:3]
    lo=xyz.min(0);hi=xyz.max(0)
    kind=o.name.split('.')[0].split()[0]
    models.append([kind,((lo+hi)*.5).tolist(),((hi-lo)*.5).tolist(),len(tri)])
    write_mesh(i,data,tri)
    return i
identity=np.eye(4,dtype='f')
cache={}
def motion(o):
    if not o:return identity
    if o in cache:return cache[o]
    fc=curves(o)
    par=motion(o.parent)
    if not fc:local=np.array(o.matrix_basis,dtype='f')
    else:
        # Evaluate Blender's Bezier channels directly, including ZXY bank.
        fields={k:list(getattr(o,k)) for k in ('location','rotation_euler','scale')}
        for f in fc:
            if f.data_path not in fields:continue
            t=f.keyframe_points
            if len(t)==0:continue
            a,b=t[0].co[0],t[-1].co[0]
            lo,hi=np.searchsorted(times,[a,b])
            x=np.empty(len(times),'f')
            x[:lo]=f.evaluate(float(a));x[hi:]=f.evaluate(float(b))
            x[lo:hi]=[f.evaluate(int(i)) for i in times[lo:hi]]
            fields[f.data_path][f.array_index]=x
        local=np.broadcast_to(identity,(len(times),4,4)).copy()
        for d,c in enumerate(fields['scale']):local[:,d,d]=c
        for k in o.rotation_mode:
            d='XYZ'.index(k)
            theta=fields['rotation_euler'][d]
            if np.isscalar(theta) and theta==0:continue
            i=(d+1)%3;j=(d+2)%3
            c=np.cos(theta);sn=np.sin(theta)
            if not np.isscalar(theta):c=c[:,None];sn=sn[:,None]
            x,y=local[:,i,:].copy(),local[:,j,:].copy()
            local[:,i,:]=x*c-y*sn;local[:,j,:]=y*c+x*sn
        for d,c in enumerate(fields['location']):local[:,d,3]=c
    result=par@local
    if fc or o.type!='MESH':cache[o]=result
    return result
cam=motion(s.camera)
np.save(out/'camera.npy',cam)
dyn=[];static=[]
for o in objects:
    m=geometry(o);track=motion(o)
    if track.ndim==2:
        descs.append([m,0,len(static)]);static.append(track)
    else:
        descs.append([m,1,len(dyn)]);dyn.append(track)
    if o.data.shape_keys:
        for f in curves(o.data.shape_keys):
            if 'Undulation 1' in f.data_path:np.save(out/'wave.npy',np.array([f.evaluate(int(i)) for i in times],'f'))
for t in [1,421,2411,3841,4725,6101,7199]:
    s.frame_set(t)
    assert np.max(np.abs(np.array(s.camera.matrix_world)-cam[(t-1)*fps//60]))<.001
np.save(out/'static.npy',np.array(static,dtype='f'))
np.save(out/'dyn.npy',np.stack(dyn,axis=1))
(out/'scene.json').write_text(json.dumps(dict(materials=[[m.name,list(m.diffuse_color)[:3]] for m in materials],objects=descs,models=models,lens=s.camera.data.lens,fps=fps)),encoding='utf8')
print('exported',len(static),len(dyn),len(items),sum(q[3] for q in models),Counter((k,n) for k,c,r,n in models).most_common(22),flush=True)
print('large',[(i,k,n) for i,(k,c,r,n) in enumerate(models) if n>45000],flush=True)
