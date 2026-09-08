"""Render a read-only exposed-frame illustration; do not save visibility changes."""
import bpy, os
from mathutils import Vector
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'output','audit')
os.makedirs(OUT,exist_ok=True)
keep=('结构 | ','檐柱 ','柱础 ','殿身石须弥座','室内地坪','祈年殿匾','九龙匾','匾额 ·','匾额悬挂铜件')
cores=('下檐额枋 木基层','下檐大额枋 木基层','中檐环枋 木基层','上檐环枋 木基层')
for o in bpy.data.objects:
    if o.type not in ('CAMERA','LIGHT'):
        o.hide_render=not(o.name.startswith(keep) or o.name in cores)
s=bpy.context.scene
cam=bpy.data.objects['03 | 檐部与匾额特写'];cam.location=(34,-51,33)
cam.rotation_euler=(Vector((0,0,19))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=39;s.camera=cam
s.render.engine='BLENDER_WORKBENCH'
s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL'
s.display.shading.show_shadows=True;s.display.shading.show_cavity=True
s.display.shading.cavity_type='BOTH';s.display.shading.background_type='WORLD'
s.world.color=(.18,.21,.25)
s.render.resolution_x=1500;s.render.resolution_y=1500;s.render.resolution_percentage=100
s.render.filepath=os.path.join(OUT,'05_support_frame.png')
bpy.ops.render.render(write_still=True)
print('READ-ONLY FRAME PREVIEW COMPLETE',flush=True)
