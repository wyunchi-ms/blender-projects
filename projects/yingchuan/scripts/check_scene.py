import bpy,json
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
for t in [43,71,92,126,136]:
 s.frame_set(t*12+1); bpy.context.view_layer.update()
 print('TIME',t,'CAM',tuple(s.camera.location),tuple(s.camera.rotation_euler))
 for name in ['刘备骑兵组','刘备.001','刘备','关羽.001','张飞.001']:
  o=bpy.data.objects.get(name)
  if o:
   p=o.matrix_world.translation; q=world_to_camera_view(s,s.camera,p); print(name,tuple(p),tuple(o.scale),tuple(q))
