"""Nine Skies • original VR180 ride. Run with Blender 5.2 in background."""
import bpy, math, random, os, sys, time
from math import sin,cos,pi,tau,exp,sqrt
from mathutils import Vector as V, Euler, noise
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
out=root/'output'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.use_denoising=True
s.cycles.max_bounces=2
s.cycles.diffuse_bounces=0
s.cycles.glossy_bounces=1
s.cycles.transmission_bounces=0
s.cycles.sample_clamp_indirect=3
s.render.fps=60
s.frame_start=1
s.frame_end=7200
s.render.resolution_x=1440
s.render.resolution_y=810
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.filepath='//proof/'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - High Contrast'
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(72)
R=rng.uniform
def layer(name):
    global col
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
def obj(n,d=None,parent=None):
    o=bpy.data.objects.new(n,d)
    col.objects.link(o)
    o.parent=parent
    if d is None:o.empty_display_size=.25
    return o
def keys(o,name,seq):
    for t,v in seq:
        setattr(o,name,v)
        o.keyframe_insert(data_path=name,frame=min(7200,round(t*60)+1))
def storm(sock,day,dark,dawn=None):
    keys(sock,'default_value',[(0,day),(81,day),(92,dark),(101,dark),(109,day if dawn is None else dawn)])
def rgba(c):
    return (*c,1) if isinstance(c,tuple) and len(c)==3 else c
def graph(nt):
    global g
    g=nt
    g.nodes.clear()
def node(kind,*args,**kw):
    n=g.nodes.new('ShaderNode'+kind)
    for k,v in kw.items():setattr(n,k,v)
    for j,a in enumerate(args):
        if a is not None:plug(n.inputs[j],a)
    return n
def plug(sock,v):
    if isinstance(v,bpy.types.NodeSocket):g.links.new(v,sock)
    else:sock.default_value=rgba(v) if sock.type=='RGBA' else v
def val(kind,*args,**kw):return node(kind,*args,**kw).outputs[0]
def op(what,*args,clip=False):return val('Math',*args,operation=what,use_clamp=clip)
def mul(a,b):return op('MULTIPLY',a,b)
def add(a,b):return op('ADD',a,b)
def scale(v,a):return val('VectorMath',v,None,None,a,operation='SCALE')
def mix(f,a,b,mode='MIX'):return val('MixRGB',f,a,b,blend_type=mode)
def ramp(v,stops):
    n=node('ValToRGB',v)
    r=n.color_ramp
    r.elements.remove(r.elements[1])
    for i,(p,c) in enumerate(stops):
        e=r.elements.new(p) if i else r.elements[0]
        e.position=p
        e.color=rgba(c)
    return n.outputs[0]
def tex(v,size,detail=4,rough=.58,dist=0):
    n=node('TexNoise',v)
    for k,a in [('Scale',size),('Detail',detail),('Roughness',rough),('Distortion',dist)]:plug(n.inputs[k],a)
    return n.outputs[0]
def xyz():return node('NewGeometry').outputs['Position']
def arrange():
    # Place upstream nodes in columns to keep the saved shaders editable.
    dep={}
    def visit(n,d):
        if dep.get(n,-1)>=d:return
        dep[n]=d
        for i in n.inputs:
            for l in i.links:visit(l.from_node,d+1)
    for n in g.nodes:
        if not n.outputs:visit(n,0)
    counts={}
    for n,d in dep.items():
        y=counts.get(d,0);n.location=(400-250*d,-y)
        counts[d]=y+200+len(n.inputs)*24
layer('01 | 云光 · Firmament')
sunDir=V((-.47,.87,.32)).normalized()
sun=obj('斜阳',bpy.data.lights.new('斜阳','SUN'))
sun.rotation_euler=sunDir.to_track_quat('Z','Y').to_euler()
sun.data.angle=.08
keys(sun.data,'energy',[(0,5),(81,5),(92,.65),(101,.65),(109,6)])
keys(sun.data,'color',[(0,(1,.76,.46)),(81,(1,.76,.46)),(92,(.46,.42,1)),(101,(.46,.42,1)),(109,(1,.62,.32))])
s.world=bpy.data.worlds.new('天穹 • Aurora')
s.world.use_nodes=True
graph(s.world.node_tree)
v=scale(node('NewGeometry').outputs['Incoming'],-1)
z=node('SeparateXYZ',v).outputs[2]
# Angular sky and distant cirrus. The lighting branch excludes the solar disc.
f=val('Value');storm(f,0,1)
sky=ramp(z,[(0,(2,1.54,1.14)),(.12,(.42,.87,1.25)),(.38,(.069,.36,.7)),(.85,(.034,.18,.48))])
cloud=tex(scale(v,op('DIVIDE',1,op('MAXIMUM',add(z,.07),.05))),2.4,7,.58,.28)
sky=mix(op('MULTIPLY',4,add(cloud,-.51),clip=True),sky,(2.5,2.27,2.05))
sky=mix(f,sky,ramp(cloud,[(.25,(.006,.009,.05)),(.53,(.06,.04,.18)),(.78,(.46,.28,.62))]))
d=val('VectorMath',v,sunDir,operation='DISTANCE') # scalar output
d=d.node.outputs['Value']
halo=mul(add(1,mul(-1,f)),add(mul(32,op('LESS_THAN',d,.046)),op('DIVIDE',.059,add(.008,mul(d,d)))))
sky=mix(1,sky,scale((1,.69,.31),halo),'ADD')
amb=mix(f,(.35,.52,.68),(.17,.17,.43))
visible=node('LightPath')
bg=mix(add(visible.outputs[0],visible.outputs['Is Glossy Ray']),amb,sky)
node('OutputWorld',val('Background',bg,1))
arrange()
# Shared depth & height haze, avoiding a noisy volume along kilometer-long rays.
mist=bpy.data.node_groups.new('岚 • Aerial perspective','ShaderNodeTree')
mist.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
mist.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
graph(mist)
a=g.nodes.new('NodeGroupInput')
b=g.nodes.new('NodeGroupOutput')
dist=node('CameraData').outputs['View Distance']
h=node('SeparateXYZ',xyz()).outputs[2]
low=op('MULTIPLY',.028,add(44,mul(h,-1)),clip=True)
density=add(.0038,mul(.0018,low))
amount=add(1,mul(-1,op('EXPONENT',mul(-1,op('POWER',mul(density,dist),1.48)))))
band=tex(val('VectorMath',xyz(),(.013,.014,.091),operation='MULTIPLY'),1,4,.54,.19)
wisp=op('MULTIPLY',2.6,add(band,-.53),clip=True)
veil=mul(mul(wisp,op('MULTIPLY',.011,dist,clip=True)),op('MULTIPLY',.021,add(83,mul(-1,h)),clip=True))
amount=add(amount,mul(add(1,mul(-1,amount)),veil))
shade=val('RGB');storm(shade,(.29,.62,.84,1),(.085,.057,.23,1),(1.39,.879,.45,1))
plug(b.inputs[0],val('MixShader',amount,a.outputs[0],val('Emission',shade,1)))
arrange()
def mat(n,c,rough=.65,metal=0,emit=0,haze=True):
    m=bpy.data.materials.new(n)
    m.use_nodes=True
    m.diffuse_color=(*[min(1,x) for x in c],1)
    m.cycles.emission_sampling='NONE'
    graph(m.node_tree)
    if emit:
        surf=node('Emission',c,emit)
    else:
        surf=node('BsdfPrincipled',c)
        surf.inputs['Roughness'].default_value=rough
        surf.inputs['Metallic'].default_value=metal
    x=surf.outputs[0]
    if haze:
        fog=g.nodes.new('ShaderNodeGroup');fog.node_tree=mist
        plug(fog.inputs[0],x);x=fog.outputs[0]
    node('OutputMaterial',x)
    arrange()
    return m
def natural(n,colors,freq,stretch,bump=.2,rough=.8,metal=0):
    m=mat(n,colors[1],rough,metal)
    surf=g.nodes.get('Principled BSDF')
    vec=val('VectorMath',xyz(),stretch,operation='MULTIPLY')
    t=tex(vec,freq,6,.62,.23)
    fine=tex(vec,freq*7,4)
    colr=ramp(add(mul(t,.77),mul(fine,.23)),list(zip([.29,.47,.61,.74],colors)))
    plug(surf.inputs[0],colr)
    normal=node('Bump')
    plug(normal.inputs['Height'],fine);plug(normal.inputs['Strength'],.52);plug(normal.inputs['Distance'],bump)
    plug(surf.inputs['Normal'],normal.outputs[0])
    arrange()
    return m
rock=natural('玄武 · striated granite',[(.009,.015,.022),(.049,.07,.081),(.19,.2,.19),(.49,.44,.36)],.21,(1,1,.25),.34)
moss=natural('苔 · juniper',[(.008,.023,.012),(.031,.096,.054),(.135,.21,.056),(.34,.39,.096)],.52,(1,1,1),.17)
snow=natural('云涛 · mist banks',[(.21,.41,.56),(.71,.84,.92),(.99,.93,.81),(1,1,1)],.066,(1,1,1),1.6)
lake=natural('镜湖 · ripples',[(.004,.043,.052),(.009,.143,.163),(.045,.31,.34),(.18,.51,.42)],.6,(1,4,1),.037,.15,.48)
fall=natural('银河 · waterfalls',[(.09,.4,.53),(.43,.73,.83),(.9,.99,1),(1,1,1)],1.1,(1,1,.029),.08,.26)
bark=mat('虬枝',(.058,.028,.019))
needles=[mat('苍松 %d'%i,c) for i,c in enumerate([(.007,.05,.037),(.027,.096,.048),(.092,.16,.051)])]
red=mat('朱漆',(.46,.035,.016),.32)
roof=mat('孔雀蓝琉璃',(.012,.105,.124),.29,.25)
ebony=mat('乌木',(.032,.013,.012))
stone=mat('汉白玉',(.62,.56,.43))
gold=mat('鎏金',(.87,.43,.065),.245,.74)
window=mat('灯火',(1,.38,.058),emit=3)
silk=mat('绯红祈愿',(.72,.014,.004))
fire=mat('阳炎',(1,.236,.009),emit=4)
core=mat('金丝',(1,.49,.075),emit=7)
jade=mat('碧玉',(.009,.19,.195),.21,.56,haze=False)
blade=mat('霜刃',(.43,.77,.82),.15,.81,haze=False)
aqua=mat('灵脉',(.025,.96,1),emit=3)
purple=mat('天雷',(.54,.31,1),emit=16)
# Mesh batches use material indices so that complex motifs remain inexpensive.
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1));O=V((0,0,0))
class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.ms={};self.ids=[]
    def face(self,idx,m):
        self.f.append(idx);self.ids.append(self.ms.setdefault(m,len(self.ms)))
    def strip(self,rows,m,wrap=False):
        j=len(self.v);k=len(rows[0])
        for i,row in enumerate(rows):
            self.v.extend(row)
            if i:
                for a in range(k if wrap else k-1):
                    b=(a+1)%k
                    self.face((j-k+a,j-k+b,j+b,j+a),m)
            j+=k
    def tube(self,p,q,r,m,end=None,k=7):
        p=V(p);q=V(q);n=(q-p).normalized()
        u=n.orthogonal().normalized();v=n.cross(u)
        w=[cos(t*tau/k)*u+sin(t*tau/k)*v for t in range(k)]
        j=len(self.v)
        self.strip([[p+r*d for d in w],[q+(r if end is None else end)*d for d in w]],m,True)
        self.face(tuple(range(j+k-1,j-1,-1)),m);self.face(tuple(range(j+k,j+2*k)),m)
    def ball(self,p,r,m,k=8,l=5,jit=0):
        p=V(p);a,b,c=r
        rows=[]
        for i in range(l+1):
            t=pi*(i/l-.5);w=max(.002,cos(t))
            rows.append([p+V((a*w*cos(j*tau/k),b*w*sin(j*tau/k),c*sin(t)))*(R(1-jit,1+jit) if jit else 1) for j in range(k)])
        self.strip(rows,m,True)
    def line(self,points,r,m,k=6):
        rows=[]
        for i,p in enumerate(points):
            n=(V(points[min(i+1,len(points)-1)])-V(points[max(0,i-1)])).normalized()
            if not i:u=n.orthogonal().normalized()
            v=n.cross(u).normalized();u=v.cross(n)
            a=r[i] if isinstance(r,list) else r
            rows.append([V(p)+a*(cos(j*tau/k)*u+sin(j*tau/k)*v) for j in range(k)])
        self.strip(rows,m,True)
    def done(self,n,par=None,smooth=False):
        me=bpy.data.meshes.new(n)
        me.from_pydata(self.v,[],self.f)
        for m in self.ms:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.array(self.ids,dtype=np.int32))
        if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        me.update()
        return obj(n,me,par)
def dupe(me,n,p,size=1,rot=0,par=None):
    o=obj(n,me,par);o.location=p;o.scale=(size,)*3;o.rotation_euler.z=rot
    return o
def uv(a):return V((cos(a),sin(a),0))
def polar(a):return V((cos(a),0,sin(a)))

# The velocity profile is authored in seconds, not constant-speed path offsets.
layer('02 | 御剑 · Flight')
knots=np.array([
(0,0,0,82),(6,0,16,84),(14,-7,78,91),(21,6,152,84),
(28,24,231,49),(35,5,317,12),(41,-17,400,6),(47,0,482,12),
(54,25,571,57),(60,8,656,104),(64,0,715,112),(68,-6,784,88),
(72,14,880,29),(76,58,1010,9),(80,25,1160,42),(84,-55,1305,114),
(87,-77,1428,128),(91,-29,1581,74),(94,61,1719,33),(97,83,1857,61),
(100,8,2010,28),(102,-35,2104,18),(105,-66,2225,89),(109,-39,2340,222),
(112,-12,2391,261),(116,-1.5,2434,273),(120,0,2445,274)],float)
times=knots[:,0];pos=knots[:,1:]
vel=np.gradient(pos,times,axis=0);vel[0]=vel[-1]=0
vel[-2]=(.86,6.8,.61)
def path(t):
    t=max(0,min(120,t))
    i=min(len(times)-2,int(np.searchsorted(times,t,side='right'))-1)
    dt=times[i+1]-times[i];u=(t-times[i])/dt
    return V((1-u)**2*((1+2*u)*pos[i]+u*dt*vel[i])+u*u*((3-2*u)*pos[i+1]-(1-u)*dt*vel[i+1]))
def heading(t):
    d=path(t+.43)-path(t-.43)
    return -math.atan2(d.x,d.y)
def orient(t):
    d=path(t+.43)-path(t-.43)
    pitch=math.atan2(d.z,sqrt(d.x**2+d.y**2))
    bank=min(.225,max(-.225,(heading(t+.7)-heading(t-.7))*.64))
    return Euler((pitch,bank,heading(t)),'ZXY')
ride=obj('青冥 | trajectory • 120 s')
ride.rotation_mode='ZXY'
for frame in list(range(1,7200,6))+[7200]:
    t=(frame-1)/60
    ride.location=path(t);ride.rotation_euler=orient(t)
    for key in ['location','rotation_euler']:ride.keyframe_insert(data_path=key,frame=frame)
def camera(n,vr=False):
    c=obj(n,bpy.data.cameras.new(n),ride)
    c.rotation_euler.x=pi/2-.066
    c.data.clip_start=.04;c.data.clip_end=4500
    c.data.lens=18.5
    if vr:
        c.data.type='PANO';c.data.panorama_type='EQUIRECTANGULAR'
        c.data.longitude_min=-pi/2;c.data.longitude_max=pi/2
        st=c.data.stereo
        st.convergence_mode='PARALLEL';st.interocular_distance=.064
        st.use_spherical_stereo=True;st.use_pole_merge=True
    return c
s.camera=camera('Preview | 观景')
vr=camera('VR180 | 双目',True)
for sec,n in [(0,'出岫'),(21,'千峰'),(35,'镜湖'),(54,'云梯'),(64,'俯冲'),(76,'逐龙'),(90,'雷劫'),(104,'破界'),(112,'升仙')]:
    s.timeline_markers.new(n,frame=sec*60+1)
# Crystal blade with raised spine, inlaid split fuller and sculpted gilt wings.
b=Batch()
def sword(x,y,z):return V((x*.79,y*.88,-1.38+.015*y+z))
prof=[(-1,.43),(.9,.43),(1.35,.51),(1.72,.43),(3.9,.30),(4.85,.21),(5.85,.001)]
sections=[(-1,0),(-.79,.076),(-.49,.09),(-.17,.125),(0,.17),(.17,.125),(.49,.09),(.79,.076),(1,0),(0,-.11),(-1,0)]
for j,m in enumerate([blade,jade,jade,blade,blade,jade,jade,blade,jade,jade]):
    b.strip([[sword(w*x,y,z*w/.43) for x,z in sections[j:j+2]] for y,w in prof],m)
for side in [-1,1]:
    for frac,z,r,m in [(.8,.082,.019,gold),(.71,.092,.008,aqua),(.23,.128,.014,gold),(.13,.153,.009,aqua)]:
        b.line([sword(side*frac*w,y,w*z/.43) for y,w in prof],r,m)
    for j in range(7):
        y=1.6+j*.4;w=.42-.049*(y-1.6)
        b.line([sword(side*w*x,y+v,w*.132/.43) for x,v in [(.22,0),(.55,.19),(.53,.31),(.74,.43)]],.009,gold)
    for j in range(3):
        pts=[sword(side*x*(1-.13*j),y+j*.20,z) for x,y,z in [(.06,.47,.16),(.52,.9,.2),(.76,1.15,.24),(.82,1.58,.26),(.86,1.96,.32)]]
        b.line(pts,[.075,.125,.088,.048,.002],gold,9)
        b.line([p+.07*Z for p in pts],[.03,.056,.039,.021,.001],jade)
b.ball(sword(0,1.57,.17),(.16,.41,.082),gold,12)
b.ball(sword(0,1.57,.222),(.107,.33,.058),aqua,12)
b.done('青霜 • engraved jade',ride)
# Double strands, inner filaments, passing beads and suspended prayer sparks.
layer('03 | 金线 · Spirit current')
def rail(t,side,x=0,z=0):
    return path(t)+orient(t).to_matrix()@V((side*(1.48+x),0,-1.12+z))
for start,end in [(0,34),(34,62),(62,81),(81,100),(100,104),(111,120)]:
    b=Batch()
    steps=np.arange(start*40,end*40+1)/40
    if end==120:steps=steps[:-1]
    for side in [-1,1]:
        pts=[rail(t,side) for t in steps]
        length=0
        phases=[]
        for i,p in enumerate(pts):
            if i:length+=(p-pts[i-1]).length
            phases.append(length*.75)
        for j in range(5):
            r,m=[(.027,fire),(.012,core),(.008,core),(.011,fire),(.005,core)][j]
            line=[pts, [rail(t,side,0,.026) for t in steps]][j] if j<2 else [rail(t,side,.11*(j-1)*sin(a+j*2),.069*(j-1)*cos(a+j*2)) for t,a in zip(steps,phases)]
            b.line(line,r,m,5)
        for i in range(int(length*4)):
            t=R(start,end);r=R(.003,.026)
            b.ball(rail(t,side,R(-.38,.38),R(-.26,.61)),(r,r,r*1.4),core,4,2)
        for i in range(4,len(steps)-1,26):
            p=pts[i];u=orient(steps[i]).to_matrix()
            b.line([p+u@V((.175*cos(a),0,.175*sin(a))) for a in np.linspace(0,tau,9)],.017,core)
    b.done('流萤 | %03d–%03d'%(start,end))
# Continue the two luminous rails towards the final courtyard.
b=Batch()
for side in [-1,1]:
    p=rail(119.975,side)
    for i in [-1,0,1]:
        b.line([p+V((i*.15*sin(j*.7),j,-.067*j+.1*i*cos(j*.7))) for j in range(93)],.026 if i==0 else .009,fire)
b.done('接引')
# Split crown pines, linked instances.
layer('04 | 松风 · Pines')
pines=[]
for j in range(4):
    b=Batch()
    trunk=[V((.11*sin(i*1.54+j),.067*cos(i*1.64+j),i*.18)) for i in range(6)]
    b.line(trunk,[.056,.046,.035,.027,.018,.008],bark)
    for i in range(12):
        a=i*2.4
        p=trunk[2+i//3]
        w=R(.24,.46)*(1-i/19)
        q=p+uv(a)*w+Z*R(.047,.17)
        b.line([p,q-.072*Z,q],[.023,.013,.006],bark,5)
        for h1 in range(5):
            v=q+uv(a+2.4*h1)*w*.32+R(0,.08)*Z
            b.ball(v,(.47*w,.41*w,R(.048,.088)),rng.choice(needles),6,3,.38)
    pines.append(b.done('松母株',None).data)
    bpy.data.objects.remove(col.objects[-1],do_unlink=True)
def pine(p,size):
    dupe(rng.choice(pines),'松',p,size,R(0,tau))
# Granite spires have a common large-scale silhouette and fractured ribs.
layer('05 | 仙山 · Stone forest')
def peak(x,y,top,r,base=-42,detail=1,flat=False,trees=True):
    b=Batch();k,l=[(16,10),(38,30),(76,56)][detail]
    seed=R(0,90);ox=R(-.26,.26);oy=R(-.25,.25)
    rows=[]
    for i in range(l+1):
        u=i/l
        row=[]
        for j in range(k):
            a=tau*j/k;d=uv(a);n=V((d.x*2.2+seed,d.y*2.2,1.65*u+seed))
            v=noise.fractal(n,1,2.08,4,noise_basis='PERLIN_NEW')
            w=1.26-.48*u+.18*sin(u*6+seed)
            w*=1+.32*v+.116*sin(a*7+seed)+.058*sin(a*13+u*4)+.038*sin(29*a+u*7)
            if u>.84:w*=1-(.26 if flat else .69)*((u-.84)/.16)**2
            if base>0:w*=min(1,.045+u*2.1)
            z=base+u*(top-base)+r*(.13*sin(3*a+seed)+v*.22)*(.15 if flat and i==l else 1)
            row.append(V((x+r*(w*d.x+ox*(1-u)),y+r*(w*d.y+oy*(1-u)),z)))
        rows.append(row)
    rows.append([V((x,y,top+(.002 if flat else .18)*r))]*k)
    for i in range(l+1):
        j=len(b.v);b.v.extend(rows[i]+rows[i+1])
        for a in range(k):
            aa=(a+1)%k
            p=rows[i][a]
            normal=(rows[i][aa]-p).cross(rows[i+1][a]-p).normalized()
            green=normal.z>.48 or i==l or (i>l*.74 and R(0,1)<.13)
            b.face((j+a,j+aa,j+k+aa,j+k+a),moss if i==l else rock)
            if trees and detail and i>.44*l and (green or i==l-1) and R(0,1)<(.094 if detail==2 else .123):
                pine(p-Z*.47,min(8,r*.29)*R(.48,1.5))
    return b.done('嶙峋 | %.0f'%y,None,True)
def x_at(y):
    return np.interp(y,pos[:,1],pos[:,0])
for side in [-1,1]:
    for j in range(55):
        y=R(-150,3000);x=side*R(300,760)
        peak(x,y,R(93,304),R(52,142),-70,0)
    for y in range(-45,2800,54):
        y+=R(-23,23);r=R(17,54)
        x=x_at(y)+side*(r*1.8+R(68,224))
        peak(x,y,R(64,159)+(145 if y>2225 else 0),r,-48,1,trees=False)
    for y in range(705,2210,72):
        y+=R(-20,20);r=R(8,21)
        x=x_at(y)+side*(r*1.8+R(17,48))
        peak(x,y,R(57,151),r,-40,1)
for x,y,z,r in [(-38,38,106,18),(47,70,71,26),(-59,142,67,28),(68,182,138,22),
(-33,250,98,24),(78,298,75,26),(-64,370,43,18),(39,423,35,19),
(-55,516,105,24),(84,562,104,27),(-42,653,126,19),(53,721,126,22),
(-51,2405,300,24),(67,2460,328,26),(0,2550,264,67)]:
    peak(x,y,z,r,-42,2,True)
# Layered banks below the ridge tops, leaving a navigable opening above the lake.
for y0,y1,z0 in [(-260,320,49),(470,850,41),(2080,2820,157)]:
    b=Batch();rows=[]
    for y in np.arange(y0,y1,4.):
        row=[]
        for x in np.arange(-480,484,4.):
            h1=noise.fractal(V((x*.024,y*.024,6.7)),1,2,5,noise_basis='PERLIN_NEW')
            fade=max(0,min(1,(min(y-y0,y1-y)-7)/96))
            dy=abs(x-x_at(y))
            floor=np.interp(y,pos[:,1],pos[:,2])-24+max(0,dy-30)*.27
            z=min(z0+18*h1,floor+7*h1)-((1-fade)**2)*(z0+40)
            row.append((x,y,z))
        rows.append(row)
    b.strip(rows,snow);b.done('云海',smooth=True)
b=Batch();b.strip([[(-1550,y,0),(1550,y,0)] for y in [-900,3500]],lake);b.done('镜湖')


layer('06 | 天阙 · Pilgrim towers')
def pavilion(floors):
    b=Batch()
    for i in range(floors):
        z=i*4.32;w=5.2*.92**i
        for dz,r,h,m in [(0,1.13,.39,stone),(.39,1.08,.16,gold),(.55,.69,3.45,red),(.95,.7,2.6,window),(3.55,.96,.3,ebony),(3.85,1.04,.24,red),(4.09,1.15,.21,gold)]:
            b.tube(Z*(z+dz),Z*(z+dz+h),w*r,m,k=8)
        for j in range(8):
            a=j*tau/8;u=uv(a);v=uv(a+pi/4)
            p=u*w*.92+Z*(z+.48)
            b.tube(p,p+3.62*Z,.217,red,k=9)
            for dz in [0,.32,3.04,3.32]:
                b.tube(p+Z*dz,p+Z*(dz+.13),.28,gold,k=9)
            b.tube(p,p+(v-u)*w*.92,.11,ebony)
            for k in range(8):
                h=(1-k/8)*u+v*k/8
                q=h*w*.713+Z*(z+.94)
                b.tube(q,q+Z*2.7,.118 if k%4==0 else .044,ebony,k=4)
                q=h*w*1.085+Z*(z+.42)
                b.tube(q,q+Z*.91,.083,red,k=5)
            for dz in [.76,1.33]:
                b.tube(u*w*1.085+Z*(z+dz),v*w*1.085+Z*(z+dz),.072,red)
            # Concave tile slopes with rising corner rafters.
            def eave(t,h):
                r=1.58-(1.57 if i==floors-1 else .93)*h
                rise=(4.57 if i==floors-1 else 1.84)*h**2
                return (u*(1-t)+v*t)*w*r+Z*(z+4.13+rise+1.11*(2*t-1)**4*(1-h)**2)
            for k in range(17):
                pts=[eave(k/16,h/7) for h in range(8)]
                if k:b.strip([prev,pts],roof)
                b.line(pts,.105 if k==0 else .043,gold if k==0 else roof,5)
                prev=pts
            for dz,m in [(0,gold),(-.13,red),(-.25,ebony)]:
                b.line([eave(k/16,0)+dz*Z for k in range(17)],.082,m)
            p=eave(0,0)
            b.line([p,p+.43*u+.17*Z,p+.69*u+.64*Z],[.14,.11,.01],gold)
            b.tube(p,p-Z*1.63,.028,gold)
            b.ball(p-Z*1.12,(.237,.237,.377),window)
            b.ball(p-Z*1.6,(.073,.073,.12),red)
    p=Z*(z+8.35)
    b.tube(p,p+Z*3,.32,gold,.016,10)
    for j in range(5):b.ball(p+Z*j*.42,(.57-j*.072,)*2+(.19,),gold)
    o=b.done('阁母株');m=o.data;bpy.data.objects.remove(o,do_unlink=True)
    return m
towers=[pavilion(n) for n in (1,3,5)]
def temple(p,size,n):
    dupe(towers[n],'琉璃阁',p,size,pi/8)
for x,y,z,sc,n in [(-38,38,106,1,1),(47,70,71,1.56,2),(-59,142,67,1.7,1),
(68,182,138,1,1),(-33,250,98,1.35,2),(78,298,75,1.78,1),(-64,370,43,1.2,2),(39,423,35,1.5,1),
(-55,516,105,1.4,2),(84,562,104,1.45,1),(-42,653,126,1.15,1),(53,721,126,1.33,2),
(-51,2405,300,1.2,1),(67,2460,328,1.73,1),(0,2550,264,3,2)]:
    temple((x,y,z),sc,n)
for x,y,z,r in [(-19,95,71,11),(33,144,95,14),(5,210,82,9),(-4,276,44,11),(-37,573,63,12),(47,615,78,13),
(23,756,80,13),(-61,2487,242,26),(38,2494,258,18),(-109,2550,284,26),(117,2540,257,34),(-24,2625,327,21)]:
    peak(x,y,z,r,z-2.55*r,2,True)
    temple((x,y,z),r*.083,1 if r>=12 else 0)
for side in [-1,1]:
    temple((side*28,2542,264),1.38,1)
    temple((side*19,2525,264),1.01,0)
# Lake shrines on marble terraces.
for x,y,r,n in [(-17,339,7,0),(15,391,9,1),(-37,437,9,2),(26,470,8,0),(-6,509,10,1)]:
    b=Batch()
    for i in range(4):b.tube((x,y,i*.39-.18),(x,y,(i+1)*.39),r-i*.46,stone,k=16)
    b.done('白玉台');temple((x,y,1.56),r*.107,n)
def torrent(x,y,z,r,a,floating=False):
    b=Batch()
    for i in range(26):
        w=R(-.14,.14)
        h=R(.014,.046)
        pts=[]
        for j in range(37):
            t=j/36
            q=V((x,y,z))+uv(a+w)*r*(.22+(.68 if floating else 1.3)*(1-exp(-t*14)))+Z*(.48-t*t*(z+1))
            q+=uv(a+pi/2)*.23*sin(j*.53+i)
            pts.append([q-h*r*uv(a+pi/2),q+h*r*uv(a+pi/2)])
        b.strip(pts,fall)
    b.done('飞瀑',smooth=True)
for x,y,z,r,a in [(47,70,71,26,3.77),(-59,142,67,28,-.6),(-33,250,98,24,-.32),
(78,298,75,26,3.52),(-64,370,43,18,-.64),(39,423,35,19,3.8),(-55,516,105,24,-.52),(53,721,126,22,3.56)]:
    torrent(x,y,z,r,a)
torrent(33,144,95,14,3.88,True)
# Red votive lanterns with tassels.
b=Batch()
for i in range(3):
    b.ball((0,0,0),(.31-i*.012,.31-i*.012,.42+i*.016),silk if i==0 else window,12,6)
for j in range(12):
    b.line([uv(j*tau/12)*(.313*cos(a))+Z*.422*sin(a) for a in np.linspace(-1.24,1.24,9)],.011,gold)
for side in [-1,1]:b.tube(Z*side*.36,Z*side*.44,.18,gold)
b.tube(-Z*.44,-Z*.66,.033,fire)
b.tube(-Z*.66,-Z*1.04,.047,red,.096)
o=b.done('灯母株');lantern=o.data;bpy.data.objects.remove(o,do_unlink=True)
for t0 in [10,17,36,40,45,58,113,118]:
    for j in range(38):
        t=R(t0-3,t0+2)
        p=path(t)+V((rng.choice([-1,1])*R(4,32),R(-2,2),R(-6,16)))
        q=dupe(lantern,'祈愿',p,R(.42,1.38))
        keys(q,'location',[(max(0,t0-10),p-2*Z),(t0+9,p+3*Z)])
# Ancient brass astrolabes and rotating trigrams.
layer('07 | 八卦 · Golden thresholds')
def gate(t,r,spin=1):
    hub=obj('玄门 | %g s'%t)
    hub.location=path(t);hub.rotation_euler=orient(t)
    b=Batch()
    def arc(rad,y,w,m,start=0,end=tau,k=168):
        b.line([polar(a)*rad+Y*y for a in np.linspace(start,end,k+1)],w,m,7)
    for rad,y,w,m in [(1.04,.09,.10,jade),(1.14,0,.028,gold),(.952,0,.021,gold),
        (.923,0,.008,core),(.99,-.098,.005,fire),(1.08,-.11,.005,fire),(1.22,0,.012,gold),(1.27,0,.004,core)]:
        arc(rad,y,w,m)
    for j in range(64):
        a=tau*j/64
        u=polar(a)
        b.line([u*1.156,u*(1.24 if j%4==0 else 1.194)],.008,fire)
        b.line([polar(a+k*.0196)*r1-.114*Y for k,r1 in enumerate([1,1.06,1.01,1.056,1.03,1])],.005,gold)
        if j%8==0:
            v=polar(a+pi/2)
            b.line([u*r1+v*w for r1,w in [(1.08,0),(1.23,.086),(1.57,0),(1.23,-.086),(1.08,0)]],.023,gold)
            b.ball(u*1.25,(.055,)*3,aqua)
            for k in range(3):
                for l,h in ([(-.097,-.015),(.015,.097)] if (j//8)&(1<<k) else [(-.097,.097)]):
                    b.line([u*(.8+.041*k)+w*v for w in (l,h)],.011,core)
        else:
            b.line([polar(a-.046)*.92,polar(a)*.84,polar(a+.046)*.92],.006,fire)
    q=b.done('乾坤轮',hub,True);q.scale=(r,)*3
    keys(q,'scale',[(max(0,t-23),(0,)*3),(max(0,t-17),(r,)*3),(t+8,(r,)*3)])
    keys(q,'rotation_euler',[(0,(0,-t*spin*.12,0)),(120,(0,(120-t)*spin*.12,0))])
for t,r,spin in [(17,12,1),(44,6,-1),(61,15,1),(67,10,-2),(69,9,2),(71,8,-3),(92,12,2),(98,10,-3),(104,16,4),(109,27,-1),(114,19,1)]:
    gate(t,r,spin)


layer('08 | 苍龙 · Keeper of the pass')
teal=mat('孔雀青',(.013,.32,.304),.32,.31)
dark=mat('黛鳞',(.005,.054,.086),.29,.46)
belly=mat('龙腹',(.53,.385,.17),.5,.18)
ivory=mat('龙角',(.95,.77,.37),.35)
eye=mat('琥珀',(1,.41,.024),emit=5)
base=obj('苍龙 | leap')
A=orient(79).to_matrix()
base.rotation_euler=A.to_euler()
origin=path(79)
keys(base,'location',[(70,origin+A@V((12,54,-36))),(79,origin),(83,origin+A@V((-21,-18,19))),(92,origin+A@V((-92,-63,52)))])
# Center line in local space. Use a parallel-transport frame for the scales.
def spine(t):
    return V((-15-7*sin(t*7.5)+48*t,32+76*t,4+13*sin(t*7.5)+5*sin(t*14)))
b=Batch()
rows=[]
for j in range(117):
    t=j/116;p=spine(t);n=(spine(t+.001)-spine(t-.001)).normalized()
    if not j:u=X
    v=u.cross(n).normalized();u=n.cross(v).normalized()
    r=(3.16+.24*sin(t*14))*(1-.991*t**3)
    row=[]
    for i in range(24):
        a=tau*i/24
        d=cos(a)*u+sin(a)*v
        row.append(p+d*r)
        if j%2==0 and j<114:
            q=p+d*r*.969
            side=n.cross(d)
            m=belly if sin(a)<-.74 else (teal if (i+j//2)%3 else jade)
            b.strip([[q+n*(l*r*.31)+d*(.092*r*sin(l*pi/2))+side*(h*r*.143*(1-.43*l)) for h in (-1,0,1)] for l in (-.6,.7,1.4)],m)
    if j%2==0:
        q=p+v*r*.91
        b.line([q,q+v*.49*r+n*.22*r,q+.79*v*r+n*.94*r],[r*.24,r*.15,.001],gold,7)
        for side in (-1,1):
            q=p+(.66*v+.74*side*u)*r
            b.line([q,q+n*1.3+.46*v*r,q+n*3+.6*v*r+side*u*.94],[r*.13,r*.11,.001],teal)
    rows.append(row)
b.strip(rows,dark,True)
body=b.done('苍龙 • scales',base,True)
body.shape_key_add(name='Basis')
for sign in [1,-1]:
    k=body.shape_key_add(name='Ripple %s'%sign)
    for vert in k.data:
        t=(vert.co.y-32)/76
        vert.co.z+=sign*3*sin(8*t)*t
        vert.co.x+=sign*4*sin(11*t)*t
    keys(k,'value',[(i,1 if (i%4==0)==(sign==1) else 0) for i in range(68,96,2)])
head=obj('回首',None,base)
head.location=spine(0)
keys(head,'rotation_euler',[(76,(.14,.1,.28)),(79,(.04,-.09,.69)),(81,(-.31,-.22,1.32)),(86,(-.46,.15,1.8))])
b=Batch()
b.ball(O,(3.49,4,3.34),teal,28,16)
b.ball((0,-3.7,-.54),(2.42,4.3,1.78),jade,24,14)
b.ball((0,-4.4,-2.17),(2.03,3.03,.94),belly,22,11)
b.ball((0,-6.48,-.28),(2.42,1.88,1.31),dark,22,12)
for side in [-1,1]:
    def pt(x,y,z):return V((side*x,y,z))
    def hair(ps,rad,m,k=9):b.line([pt(*p) for p in ps],rad,m,k)
    b.ball(pt(1.12,-7.88,.13),(.53,.24,.3),ebony)
    b.ball(pt(2.29,-2.63,.86),(.92,.75,.87),dark,18,10)
    b.ball(pt(2.55,-2.99,.89),(.61,.58,.62),eye,18,10)
    b.ball(pt(2.69,-3.47,.95),(.16,.13,.49),ebony)
    hair([(1,-4,.88),(2.09,-3.52,1.42),(3.18,-2.36,1.82),(4.04,-1.25,2.75),(4.13,.65,3.05)],[.14,.45,.5,.37,.01],gold)
    hair([(1.53,-.3,2.24),(2.18,.68,4.79),(3.28,2.2,6.2),(3.45,4.86,7.15),(4.48,6.86,8.72)],[.76,.56,.44,.25,.008],ivory)
    hair([(2.87,1.71,5.83),(3.5,1.33,7.17),(3.7,1.96,8.63)],[.39,.2,.01],ivory)
    hair([(3.41,4.58,7.1),(5.06,5.3,7.33),(5.96,6.53,7.85)],[.29,.19,.008],ivory)
    hair([(1.57,-7.5,-.94),(2.26,-5.71,-1.23),(2.23,-2.78,-1.78),(3.05,-1,-1.04)],[.13,.18,.19,.04],ebony)
    for j in range(5):
        p=pt(1.86+.057*j,-6.55+j*.7,-1.06-j*.14)
        b.tube(p,p-Z*(.87 if j==0 else .46),.21,ivory,.009)
    for j in range(23):
        y=R(-1.8,1.7);z=R(-2.8,2.8);x=sqrt(12-z*z)*.85
        hair([(x,y,z),(x+1.57,y+1,z*1.4),(x+2.1,y+3,z*1.56+.75),(x+1.45,y+R(5,9),z*1.73+1.47)],[.54,.6,.38,.009],[jade,dark,gold,teal][j%4])
    hair([(1.46,-7.72,-.29),(3.36,-8.05,-.5),(5.09,-7.03,.44),(6.71,-5.8,.65),(8.83,-4.75,-.28),(10.2,-3.3,-2.61),(10.26,-.66,-3.43),(9.3,1.98,-2.88),(8.44,4.4,-1.07)],[.21,.16,.13,.11,.09,.08,.064,.037,.004],core)
    for i in range(5):
        hair([(.38*i,-5.44,-2.44),(.46*i,-4.66,-3.61),(.65*i,-2,-4.3),(.8*i,.09,-5.8+i*.42)],[.33,.29,.18,.01],gold)
b.done('苍龙 • horns, beard and whiskers',head,True)
# Forked lightning. Each bolt flashes locally and recedes before the next crest.
layer('09 | 劫云 · Tempest')
def bolt(t,side):
    p=path(t)+side*X*R(17,29)
    b=Batch()
    def fork(a,d,mag,levels):
        ps=[a,d]
        for j in range(levels):
            nextp=[a]
            for k in range(1,len(ps)):
                q=(ps[k-1]+ps[k])*.5
                q+=V((R(-1,1),R(-1,1),R(-.32,.32)))*(ps[k]-ps[k-1]).length*.17
                nextp.extend([q,ps[k]])
            ps=nextp
        b.line(ps,[mag*R(.47,1.43) for _ in ps],purple,5)
        if levels>4:
            for h in range(9):
                q=rng.choice(ps[12:-6])
                fork(q,q+V((R(-32,32),R(-15,15),R(-45,-13))),mag*.37,4)
    fork(Z*143,-Z*51,.205,7)
    q=b.done('裂空');q.location=p
    start=t-1.94
    keys(q,'scale',[(start-.23,(0,)*3),(start,(1,)*3),(t-.32,(1,)*3),(t-.12,(0,)*3)])
    li=obj('雷光',bpy.data.lights.new('霹雳','POINT'));li.location=p+Z*9
    li.data.color=(.37,.26,1);li.data.shadow_soft_size=6
    keys(li.data,'energy',[(start-.18,0),(start,34000),(start+.3,6600),(t-.45,17000),(t-.11,0)])
for j in range(11):bolt(90+j*1.52,(-1)**j)
for i in range(265):
    t=R(88,105)
    p=path(t)+orient(t).to_matrix()@V((rng.choice([-1,1])*R(7,39),0,R(-21,28)))
    r=R(.4,3.6)
    b=Batch();b.ball(O,(r,r*.74,r*1.4),rock,7,4,.45)
    if i%4==0:b.line([V((r*cos(a),r*sin(a),.22*r*sin(3*a))) for a in np.linspace(0,tau,14)],.037,purple)
    o=b.done('浮石');o.location=p
    keys(o,'rotation_euler',[(80,(0,R(-1,1),0)),(110,(R(-6,6),R(-6,6),3))])


layer('10 | 归鹤 · Wind')
# Black primary feathers and articulating wings on a moving flock.
white=mat('鹤羽',(.9,.86,.74))
charcoal=mat('墨羽',(.007,.011,.023))
b=Batch()
b.ball(O,(.21,.63,.22),white,12,8)
b.line([O,.57*Y+.07*Z,1.08*Y+.12*Z,1.39*Y+.16*Z],[.18,.1,.064,.065],charcoal)
b.ball((0,1.42,.16),(.108,.18,.116),white)
b.ball((0,1.42,.232),(.08,.11,.057),red)
b.tube(1.56*Y+.18*Z,1.93*Y+.14*Z,.062,gold,.005)
for side in [-1,1]:
    b.tube(-.37*Y+.08*X*side,-1.32*Y+.106*X*side,.027,charcoal,.01)
crane=b.done('鹤身').data;bpy.data.objects.remove(col.objects[-1],do_unlink=True)
b=Batch()
for j in range(16):
    t=j/15;p=V((t*1.46,.15+.15*sin(t*pi),.25*sin(t*pi)))
    d=V((t**2*.49,-.85+.45*t**3,.055))
    b.strip([[p+X*x+d*y+Z*.068*sin(pi*y) for x in (-w,w)] for w,y in [(.12,0),(.114,.52),(.044,1)]],white if j<10 else charcoal)
wing=b.done('鹤翼').data;bpy.data.objects.remove(col.objects[-1],do_unlink=True)
for sec,side in [(7,-1),(32,1),(114,1)]:
    for i in range(7):
        home=path(sec)+V((side*(7+i*2.8),21+4.5*i,3.75+2*sin(i*2.4)))
        q=dupe(crane,'归鹤',home,1.3,side*.67)
        keys(q,'location',[(sec-8,home-V((-side*45,50,6))),(sec+8,home+V((-side*45,50,6)))])
        for sign in [-1,1]:
            o=dupe(wing,'展翼',(.05*sign,0,.07),1,0,q);o.scale.x=sign
            keys(o,'rotation_euler',[(sec-9+i*.15+j*.62,(0,sign*(.38*(-1)**j-.16),0)) for j in range(32)])

# Bloom in scene-linear space.
tree=bpy.data.node_groups.new('霓光 • bloom','CompositorNodeTree')
s.compositing_node_group=tree
tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
rl=tree.nodes.new('CompositorNodeRLayers');rl.location=(-430,0)
gl=tree.nodes.new('CompositorNodeGlare');gl.location=(-190,0)
for name,value in [('Type','Fog Glow'),('Quality','High'),('Threshold',2.3),('Strength',.68),('Size',.58)]:
    gl.inputs[name].default_value=value
output=tree.nodes.new('NodeGroupOutput');output.location=(120,0)
tree.links.new(rl.outputs[0],gl.inputs[0]);tree.links.new(gl.outputs[0],output.inputs[0])
s.frame_set(361)
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.clip_end=4500
            sp.region_3d.view_perspective='CAMERA'
            sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'
            sp.shading.show_cavity=True
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Nine_Skies.blend'),compress=True)
print('Scene saved',flush=True)
