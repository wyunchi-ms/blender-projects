"""Check camera and ribbon centre lines against the exported triangle meshes."""
import numpy as np, json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
cache=Path(__file__).resolve().parents[1]/'.venv'/'rush'
def load(n):return np.load(cache/(n+'.npy'))
sc=json.loads((cache/'scene.json').read_text(encoding='utf8'))
db={}
c=load('camera')
m=load('static')
dyn=load('dyn')
p=c[:,:3,3]
def test(i,tr,d,t,inds):
    ext=t[1]
    loc=tr[:3,3];scale=np.linalg.norm(tr[:3,:3],axis=0)
    center=loc+tr[:3,:3]@np.asarray(ext)
    dist=np.abs(tr[:3,:3])@t[2]
    a=np.where(np.all(np.abs(inds-center)<=dist+5,axis=1))[0]
    return a
hits=[]
# Cull against the hull of each instance before making costly ray trees.
for i,anim,n in sc['objects']:
    q=sc['models'][i];name=q[0]
    if name in ('流萤','剑气','青霜','接引'):continue
    if anim:
        track=dyn[:,n]
        center=track[:,:3,3]+track[:,:3,:3]@np.asarray(q[1])
        dist=np.abs(track[:,:3,:3])@np.asarray(q[2])
        a=np.where(np.all(np.abs(p-center)<=dist+5,axis=1))[0]
    else:
        a=test(i,m[n],None,q,p)
    if not len(a):continue
    if i not in db:db[i]=BVHTree.FromPolygons(load('v'+str(i))[:,:3].tolist(),load('i'+str(i)).tolist(),all_triangles=True)
    tree=db[i]
    a=a[a<len(p)-1];a=a[np.linalg.norm(p[a+1]-p[a],axis=1)<5]
    if not len(a):continue
    if anim:
        a=a[np.abs(np.linalg.det(track[a,:3,:3]))>.00001]
        inv=np.linalg.inv(track[a])
    else:inv=np.linalg.inv(m[n])
    for x,z in [(0,0),(0,-1.37),(1.54,-1.12),(-1.54,-1.12)]:
        u=p+c[:,:3,0]*x+c[:,:3,1]*z
        start=(inv[...,:3,:3]@u[a,:,None])[:,:,0]+inv[...,:3,3]
        di=(inv[...,:3,:3]@(u[a+1]-u[a])[:,:,None])[:,:,0]
        for t,y,v in zip(a,start,di):
            vec=Vector(v)
            if vec.length>.000001 and tree.ray_cast(Vector(y),vec.normalized(),vec.length)[0] is not None:
                hits.append((round(t/60,3),name,i,n,x,z))
print('Hits',len(hits),sorted(set((round(float(t),1),n,i,j) for t,n,i,j,x,z in hits))[:40],flush=True)
