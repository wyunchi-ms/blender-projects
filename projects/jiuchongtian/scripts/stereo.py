"""One side-by-side VR180 still, width of each eye supplied on command line."""
import bpy,sys
args=sys.argv[sys.argv.index('--')+1:]
# Cycles parses the optional backend itself, e.g. --cycles-device OPTIX.
if '--cycles-device' in args:
    args=args[:args.index('--cycles-device')]
sec,width,samples=map(int,args)
assert 0<=sec<120 and width>0 and samples>0
s=bpy.context.scene
s.frame_set(sec*60+1)
s.camera=bpy.data.objects['VR180 | 双目']
r=s.render
r.use_multiview=True
r.views_format='STEREO_3D'
r.image_settings.views_format='STEREO_3D'
r.image_settings.stereo_3d_format.display_mode='SIDEBYSIDE'
r.image_settings.stereo_3d_format.use_squeezed_frame=False
r.resolution_x=r.resolution_y=width
s.cycles.samples=samples
r.filepath=bpy.path.abspath('//')+f'NineSkies_{sec}_180_LR.png'
bpy.ops.render.render(write_still=True)
