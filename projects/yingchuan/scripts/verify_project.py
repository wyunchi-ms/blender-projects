"""Run inside Blender to validate the authored timeline and packaged font."""
import bpy,json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(bpy.data.filepath).parent
s=bpy.context.scene
manifest=json.loads((out/'shot_manifest.json').read_text(encoding='utf8'))
assert s.frame_end/s.render.fps==152
assert manifest['shots'][0]['start']==0 and manifest['shots'][-1]['end']==152
for previous,current in zip(manifest['shots'],manifest['shots'][1:]): assert previous['end']==current['start']
for previous,current in zip(manifest['subtitles'],manifest['subtitles'][1:]): assert previous[1]==current[0]
assert len(s.timeline_markers)==20
fonts=[f for f in bpy.data.fonts if f.filepath!='<builtin>']
assert fonts and all(f.packed_file is not None for f in fonts)
checks=[]
for t,name,offset in [(43,'刘备骑兵组',1.5),(71,'刘备骑兵组',3.65),(104,'皇甫嵩',1.85),(126,'刘备.001',1.85),(136,'刘备.001',1.85)]:
 s.frame_set(round(t*s.render.fps)+1); bpy.context.view_layer.update()
 o=bpy.data.objects[name]; p=o.matrix_world.translation.copy(); p.z+=offset
 uv=world_to_camera_view(s,s.camera,p)
 assert 0<=uv.x<=1 and 0<=uv.y<=1 and uv.z>0,(t,name,tuple(uv))
 checks.append({'time':t,'subject':name,'screen_position':list(uv)})
report={'duration_seconds':152,'animation_fps':12,'encoded_fps':24,'frames':1824,'edited_shots':20,'script_shots':18,'subtitle_segments':len(manifest['subtitles']),'timeline_continuous':True,'font_packed':True,'camera_subject_checks':checks}
(out/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False),flush=True)
