import bpy,sys
from pathlib import Path
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
w,samples=map(int,args[:2])
s.render.resolution_x=w
s.render.resolution_y=round(w*9/16)
s.cycles.samples=samples
for sec in args[2:]:
    s.frame_set(round(float(sec)*60)+1)
    s.render.filepath=bpy.path.abspath('//')+('draft_' if w<1200 else 'Sky_')+sec+'.png'
    bpy.ops.render.render(write_still=True)
