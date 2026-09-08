"""Render the saved model, verify geometry, and save final presentation settings."""
import bpy, os, json, math, sys
from mathutils import Vector
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'output')
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
views=[('01 | Hero · port bow','01_hero_port_bow.png',2400,1560),
       ('02 | Starboard quarter','02_starboard_quarter.png',2400,1560),
       ('03 | Flight deck plan','03_flight_deck_plan.png',2500,1100),
       ('04 | Island close-up','04_island_detail.png',1800,1600)]
if args:views=[v for v in views if v[1][:2] in args]
# Top view should place the ship length along the wide image axis.
bpy.data.objects['03 | Flight deck plan'].rotation_euler=(0,0,0)
bpy.data.objects['03 | Flight deck plan'].data.ortho_scale=365
s.cycles.samples=40;s.cycles.use_denoising=True
s.render.resolution_percentage=100
invalid=[];empty=[]
for ob in bpy.data.objects:
    if ob.type=='MESH':
        if not ob.data.vertices:empty.append(ob.name)
        if any(not math.isfinite(c) for v in ob.data.vertices for c in v.co):invalid.append(ob.name)
deck=bpy.data.objects.get('Flight deck | asymmetric Nimitz planform')
corners=[deck.matrix_world@Vector(c) for c in deck.bound_box]
dimensions=[max(p[i] for p in corners)-min(p[i] for p in corners) for i in range(3)]
report={'invalid_coordinates':invalid,'empty_meshes':empty,'deck_dimensions_m':dimensions,'camera_count':sum(o.type=='CAMERA' for o in bpy.data.objects),'external_image_dependencies':[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file]}
with open(os.path.join(OUT,'validation.json'),'w') as f:json.dump(report,f,indent=2)
assert not invalid and not empty,report
assert abs(dimensions[0]-333)<.5 and abs(dimensions[1]-76.8)<.5,dimensions
for cam,filename,w,h in views:
    s.camera=bpy.data.objects[cam];s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=os.path.join(OUT,filename)
    print('RENDERING',filename,flush=True);bpy.ops.render.render(write_still=True)
s.camera=bpy.data.objects['01 | Hero · port bow']
s.render.resolution_x=2400;s.render.resolution_y=1560
s.render.filepath='//01_hero_port_bow.png'
for ob in bpy.data.collections['90 | Presentation studio · hide for clean model'].objects:
    ob.hide_set(True)
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            ar.spaces.active.shading.type='SOLID';ar.spaces.active.shading.color_type='MATERIAL'
            ar.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'USS_Abraham_Lincoln_CVN72.blend'))
print('ALL REQUESTED VIEWS COMPLETE',flush=True)
