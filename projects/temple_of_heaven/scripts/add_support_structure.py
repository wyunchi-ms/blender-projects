"""Called by build_temple.py. Simplified geometric load paths, not survey joinery.

Only the 4+12+12 column arrangement and 19.2 m dragon-column height follow the
published description. Member sizes and the support connections below are
modelling assumptions, not a reconstruction of authentic mortise-and-tenons.
"""
coll('09 | 简化承重骨架 · 非测绘结构')
timber_core=mat('承重木构 | 深褐木',(.16,.055,.022),0,.62,True)
iron=mat('匾额固定件 | 深色金属',(.085,.07,.045),.65,.38)
def struct_beam(name,p0,p1,width=.32,height=.46,material=timber_core):
    p0,p1=Vector(p0),Vector(p1);d=p1-p0
    o=box('结构 | '+name,(0,0,0),(d.length,width,height),material)
    o.location=(p0+p1)/2;o.rotation_euler=d.to_track_quat('X','Z').to_euler()
    o['role']='simplified structural connector; capacity not verified';return o
def struct_ring(name,ri,ro,z0,z1):
    return lathe('结构 | '+name,[(ri,z0),(ro,z0),(ro,z1),(ri,z1),(ri,z0)],timber_core,384)

struct_ring('下檐环枋承托',11.97,12.25,13.71,13.97)

# Twelve gold columns carry the middle-level ring through beams and braces.
for i in range(12):
    a=-pi/2+(i-.5)*2*pi/12;p=polar(7.3,a,5.7)
    cylinder('结构 | 金柱 %02d'%(i+1),.36,5.7,13.90,timber_core,p[:2],48)
    cylinder('结构 | 金柱柱础 %02d'%(i+1),.46,5.68,.26,stoneLight,p[:2],40)
    struct_beam('中檐径向梁 %02d'%i,polar(6.95,a,19.38),polar(11.2,a,19.38),.38,.48)
    struct_beam('中檐斜撑 %02d'%i,polar(7.3,a,17.5),polar(10.92,a,19.35),.28,.34)

# Four 19.2 m dragon columns; square ties and crossbeams distribute upper loads.
for i,(x,y) in enumerate([(-3,-3),(3,-3),(3,3),(-3,3)]):
    cylinder('结构 | 龙井柱 %02d'%(i+1),.6,5.7,19.2,timber_core,(x,y),64)
    cylinder('结构 | 龙井柱础 %02d'%(i+1),.76,5.68,.30,stoneLight,(x,y),48)
for level in [22.4,24.94]:
    for edge,(p0,p1) in enumerate([((-3.3,-3,level),(3.3,-3,level)),((3,-3.3,level),(3,3.3,level)),((3.3,3,level),(-3.3,3,level)),((-3,3.3,level),(-3,-3.3,level))]):
        struct_beam('龙井柱枋 %.2f %d'%(level,edge),p0,p1,.44,.64)
struct_beam('上部十字梁 X',(-3.3,0,24.94),(3.3,0,24.94),.5,.64)
struct_beam('上部十字梁 Y',(0,-3.3,24.94),(0,3.3,24.94),.5,.64)
for i in range(12):
    a=2*pi*i/12;rs=3/max(abs(cos(a)),abs(sin(a)))
    struct_beam('上檐径向梁 %02d'%i,polar(rs-.14,a,25.07),polar(7.8,a,25.07),.38,.5)
    struct_beam('上檐斜撑 %02d'%i,polar(rs,a,22.4),polar(7.4,a,25.02),.28,.34)

# Inner roof edges are supported by real ring beams, not painted surfaces.
struct_ring('下屋面内缘承托',11.08,11.285,18.86,19.38)
struct_ring('中屋面内缘承托',7.62,7.835,24.64,25.14)
cylinder('结构 | 中央顶柱',.30,24.60,10.05,timber_core,n=64)
cylinder('结构 | 宝顶承托盘',1.14,34.10,.35,timber_core,n=128)

def roof_z(r,spec):
    R,ri,z0,z1,power=spec;t=(R-r)/(R-ri)
    return z0+(z1-z0)*t**power-.16*sin(pi*min(t*5,1))
specs=[(16.36,11.27,16.66,19.28,1.65),(13.55,7.82,22.54,25.02,1.7),(10.42,1.10,28.31,34.48,2.18)]
for tier,spec in enumerate(specs):
    R,ri,z0,z1,power=spec
    for i in range(24):
        a=i*2*pi/24;b=Batch('结构 | 曲椽 %d %02d'%(tier+1,i),timber_core)
        pts=[]
        for j in range(41):
            r=ri+.025+(R-ri-.14)*j/40;pts.append(polar(r,a,roof_z(r,spec)-.43))
        b.tube(pts,.14,8);b.finish(True)
for i in range(12):
    a=2*pi*i/12;top=roof_z(7.7,specs[2])-.40
    cylinder('结构 | 上层短柱 %02d'%i,.16,25.0,top-25.0,timber_core,polar(7.7,a,0)[:2],32)
struct_ring('顶层檐内承托环',7.52,7.88,roof_z(7.7,specs[2])-.59,roof_z(7.7,specs[2])-.26)

# Fixed plaque brackets: bearing timber + backplates, bolts and triangulated arms.
struct_beam('匾额承托横木',(-1.5,-10.1,27.83),(1.5,-10.1,27.83),.26,.30)
for i,x in enumerate([-.74,.74]):
    plate=box('结构 | 匾额背部固定片 %d'%i,(x,-10.14,27.88),(.23,.12,.48),iron)
    arm=Batch('结构 | 匾额斜撑 %d'%i,iron);arm.tube([(x,-10.14,27.69),(x,-10.94,28.0)],.04,8);arm.finish(True)
    saddle=box('结构 | 匾额框固定片 %d'%i,(x,-10.95,28.0),(.22,.12,.18),iron)
    bolts=Batch('结构 | 匾额螺栓 %d'%i,iron)
    for z in [27.74,28.00]:bolts.tube([(x,-10.30,z),(x,-9.96,z)],.026,10)
    bolts.finish(True)

# The existing roof body represents sheathing and bedding, a structural substrate.
for o in bpy.data.objects:
    if '曲面屋胎' in o.name:
        # Blue outer layer remains visible between barrel tiles; wood on soffit.
        o.data.materials.append(timber_core)
        for face in o.data.polygons:
            if face.index//384>=81:face.material_index=1
        o['role']='combined blue roof bedding and timber underside; detailed layers omitted'
