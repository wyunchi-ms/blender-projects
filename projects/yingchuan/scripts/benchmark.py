import bpy,time
from pathlib import Path
s=bpy.context.scene
out=Path(bpy.data.filepath).parent/'previews'
s.frame_set(337)
for engine in ['BLENDER_WORKBENCH','BLENDER_EEVEE']:
 s.render.engine=engine
 if engine=='BLENDER_WORKBENCH':
  s.display.shading.light='STUDIO'; s.display.shading.studiolight_rotate_z=.5; s.display.shading.color_type='MATERIAL'; s.display.shading.show_shadows=True; s.display.shading.show_cavity=True; s.display.shading.cavity_type='BOTH'; s.display.shading.background_type='WORLD'; s.display.shading.show_specular_highlight=False; s.display.render_aa='8'
 else: s.eevee.taa_render_samples=4
 s.render.filepath=str(out/(engine+'.png')); t=time.time(); bpy.ops.render.render(write_still=True); print('BENCH',engine,time.time()-t,flush=True)
 s.frame_set(338); t=time.time(); bpy.ops.render.render(write_still=False); print('BENCH_WARM',engine,time.time()-t,flush=True)
