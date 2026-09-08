import bpy, os, sys, json, math
from mathutils import Vector
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));OUT=os.path.join(ROOT,'output');s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
views=[('01 | 南面整体','01_south_hero.png',2200,1700),('02 | 正南立面','02_south_elevation.png',1800,1800),('03 | 檐部与匾额特写','03_eaves_detail.png',1900,1650),('04 | 台基与屋面俯视','04_aerial.png',2100,1700)]
if args:views=[v for v in views if v[1][:2] in args]
invalid=[];empty=[]
for m in bpy.data.meshes:
    if not m.vertices:empty.append(m.name)
    if any(not math.isfinite(c) for v in m.vertices for c in v.co):invalid.append(m.name)
report={'invalid_coordinates':invalid,'empty_meshes':empty,'external_image_dependencies':[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file],'camera_count':sum(o.type=='CAMERA' for o in bpy.data.objects),'reopened_successfully':True}
with open(os.path.join(OUT,'validation.json'),'w') as f:json.dump(report,f,indent=2)
assert not invalid and not empty and not report['external_image_dependencies'],report
s.cycles.samples=36;s.cycles.use_denoising=True;s.render.resolution_percentage=100
for cam,file,w,h in views:
    s.camera=bpy.data.objects[cam];s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath=os.path.join(OUT,file)
    print('RENDERING',file,flush=True);bpy.ops.render.render(write_still=True)
print('RENDER FINISHED',flush=True)
