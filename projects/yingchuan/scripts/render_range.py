"""Resume-safe frame rendering. Usage: blender -b scene.blend -P render_range.py -- START END"""
import bpy,sys,time
from pathlib import Path
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
start,end=map(int,args[:2])
out=Path(bpy.data.filepath).parent/'frames'
s.render.use_persistent_data=True
begin=time.time()
for f in range(start,end+1):
 path=out/f'frame_{f:04}.png'
 if path.exists(): continue
 s.frame_set(f); s.render.filepath=str(path)
 bpy.ops.render.render(write_still=True)
 if f%12==0: print('PROGRESS',f,'ELAPSED',round(time.time()-begin,1),flush=True)
print('RANGE_COMPLETE',start,end,flush=True)
