import bpy
import math
from mathutils import Vector
s=bpy.context.scene
g=bpy.context.evaluated_depsgraph_get()
p=s.camera.parent
def check():
    # Test segments every 0.2 s. Exclude the current and sword from ray casts.
    for o in s.objects:
        if o.name.startswith(('流萤','接引','青霜')):
            o.hide_set(True)
    hits=0
    speed=[0,0]
    angular=0
    prev=None
    for i in list(range(1,7201,12))+[7200]:
        s.frame_set(i)
        m=p.matrix_world.copy()
        if prev:
            dt=(i-last)/60
            j=int(i>3601)
            speed[j]=max(speed[j],(m.translation-prev.translation).length/dt)
            delta=m.to_quaternion().rotation_difference(prev.to_quaternion())
            angular=max(angular,math.degrees(delta.angle)/dt)
            for x,z in [(0,0),(0,-1.35),(-1.55,-1.1),(1.55,-1.1)]:
                a=prev@Vector((x,0,z));b=m@Vector((x,0,z))
                hit,loc,n,idx,ob,mat=s.ray_cast(g,a,(b-a).normalized(),distance=(b-a).length)
                if hit:
                    hits+=1
                    print(i,ob.name,loc,flush=True)
        prev=m
        last=i
    print('Peak speed (m/s) by half',speed,'Peak rotation (deg/s)',angular,'Hits',hits)
    assert not bpy.utils.blend_paths(absolute=True), 'Unexpected external asset'
check()
