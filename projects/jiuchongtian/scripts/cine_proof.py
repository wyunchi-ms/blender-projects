import bpy, sys
from pathlib import Path
s=bpy.context.scene
params=sys.argv[sys.argv.index('--')+1:]
w,samples=map(int,params[:2])
path=Path(__file__).resolve().parents[1]/'output'/'cinema'
path.mkdir(exist_ok=True)
s.render.resolution_x=w
s.render.resolution_y=round(w*9/16)
s.cycles.samples=samples
if w<1050:s.cycles.diffuse_bounces=0
for sec in params[2:]:
    if sec=='save':continue
    s.frame_set(round(float(sec)*60)+1)
    s.render.filepath=str(path/(('draft_' if w<1100 else 'Cinema_')+sec+'.png'))
    bpy.ops.render.render(write_still=True)
