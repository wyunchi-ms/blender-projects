"""Cinematic lighting and asset pass. Load Nine_Skies.blend before running."""
import bpy, math, random, os, sys, time
from math import sin,cos,pi,tau,exp,sqrt
from mathutils import Vector as V, Euler, noise
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
out=root/'output'
out.mkdir(exist_ok=True)

out=out/'cinema'
out.mkdir(exist_ok=True)
s=bpy.context.scene
assert bpy.data.filepath.endswith('Nine_Skies.blend')
s.cycles.max_bounces=3
s.cycles.diffuse_bounces=1
s.cycles.volume_bounces=0
s.cycles.volume_biased=True
s.cycles.volume_max_steps=96
s.cycles.volume_step_rate=5
s.cycles.samples=16
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.055
s.cycles.sample_clamp_indirect=4
s.render.resolution_x=1600
s.render.resolution_y=900
s.camera.data.lens=21
s.view_settings.exposure=-.38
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

mist=next(m for m in bpy.data.node_groups if 'Aerial' in m.name)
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


def old(n):return bpy.data.materials[n]
def use(m):
    global g
    g=m.node_tree
def weather(m,c1,c2,size,relief,var=.19,grain=1):
    use(m)
    n=g.nodes.get('Principled BSDF')
    p=node('TexCoord').outputs['Object']
    t=tex(p,size,5,.64,.18)
    x=tex(val('VectorMath',p,(grain,1,grain),operation='MULTIPLY'),size*8,3,.67)
    plug(n.inputs[0],mix(op('MULTIPLY',3.2,add(t,-.32),clip=True),c1,c2))
    plug(n.inputs['Roughness'],add(n.inputs['Roughness'].default_value-var/2,mul(x,var)))
    bump=node('Bump')
    for k,v in [('Height',x),('Distance',relief),('Strength',.49)]:plug(bump.inputs[k],v)
    plug(n.inputs['Normal'],bump.outputs[0]);arrange()
    return m
def length(v):return node('VectorMath',v,operation='LENGTH').outputs['Value']
def sat(v,k=1):return op('MULTIPLY',k,v,clip=True)
def drop(objs):bpy.data.batch_remove(list(objs))
def proto(b):
    o=b.done('seed',smooth=True);me=o.data
    bpy.data.objects.remove(o,do_unlink=True)
    return me
def lamp(name,direction,energy,color,size):
    ob=obj(name,bpy.data.lights.new(name,'SUN'))
    ob.rotation_euler=V(direction).to_track_quat('Z','Y').to_euler()
    ob.data.angle=size;ob.data.color=color
    keys(ob.data,'energy',[(0,energy),(81,energy),(92,energy*.12),(101,energy*.12),(109,energy)])
    return ob
# Lower sun: white-hot core and long lateral amber light through blue air.
layer('11 | 云隙光 · Atmosphere')
sun=bpy.data.objects['斜阳']
sunDir=V((-.485,1,.275)).normalized()
sun.rotation_euler=sunDir.to_track_quat('Z','Y').to_euler()
sun.data.angle=.036
keys(sun.data,'energy',[(0,8.6),(81,8.6),(92,.88),(101,.88),(109,9)])
keys(sun.data,'color',[(0,(1,.64,.33)),(81,(1,.64,.33)),(92,(.42,.54,1)),(101,(.42,.54,1)),(109,(1,.58,.23))])
lamp('天光 · warm bounce',(.72,-.37,.48),1.76,(.75,.88,1),.5)
graph(s.world.node_tree)
v=scale(node('NewGeometry').outputs['Incoming'],-1)
z=node('SeparateXYZ',v).outputs[2]
f=val('Value');storm(f,0,1)
sky=ramp(z,[(0,(2.4,1.52,.92)),(.15,(.86,1.01,1.13)),(.35,(.19,.43,.62)),(.72,(.051,.16,.26))])
d=node('VectorMath',v,sunDir,operation='DISTANCE').outputs['Value']
w=scale(v,op('DIVIDE',1,op('MAXIMUM',add(z,.09),.03)))
c=tex(val('VectorMath',w,(1,2.7,1),operation='MULTIPLY'),1.6,8,.62,.35)
sky=mix(sat(add(c,-.43),3.77),sky,mix(c,(.16,.26,.45),(3.1,2.4,1.68)))
halo=add(mul(54,op('LESS_THAN',d,.023)),op('DIVIDE',.072,add(.004,mul(d,d))))
sky=mix(1,sky,scale((1,.535,.182),halo),'ADD')
sky=mix(f,sky,ramp(c,[(.22,(.011,.017,.045)),(.5,(.067,.086,.18)),(.82,(.54,.44,.67))]))
eye=node('LightPath')
bg=mix(add(eye.outputs[0],eye.outputs['Is Glossy Ray']),mix(f,(.17,.32,.47),(.123,.128,.305)),sky)
node('OutputWorld',val('Background',bg,1));arrange()
graph(mist)
a=g.nodes.new('NodeGroupInput');b=g.nodes.new('NodeGroupOutput')
dist=node('CameraData').outputs['View Distance']
h=node('SeparateXYZ',xyz()).outputs[2]
low=sat(add(68,mul(-1,h)),.018)
density=add(.00324,mul(.0015,low))
amount=add(1,mul(-1,op('EXPONENT',mul(-1,op('POWER',mul(density,dist),1.74)))))
inc=scale(node('NewGeometry').outputs['Incoming'],-1)
sunD=node('VectorMath',inc,sunDir,operation='DISTANCE').outputs['Value']
tint=op('DIVIDE',.045,add(.063,mul(sunD,sunD)))
shade=val('RGB');storm(shade,(.259,.488,.595,1),(.07,.059,.17,1),(.9,.62,.4,1))
glow=val('RGB');storm(glow,(2.4,1.6,.86,1),(.15,.155,.35,1),(4,2.13,.85,1))
plug(b.inputs[0],val('MixShader',amount,a.outputs[0],val('Emission',mix(tint,shade,glow),1)));arrange()
for n,strength in [('灯火',.78),('阳炎',2.65),('金丝',5.3),('灵脉',.82)]:
    old(n).node_tree.nodes.get('Emission').inputs[1].default_value=strength
weather(old('鎏金'),(.089,.041,.013),(.85,.47,.136),3.1,.0015,.37,8)
weather(old('碧玉'),(.004,.016,.018),(.021,.107,.089),3.4,.004,.38)
weather(old('霜刃'),(.145,.196,.178),(.66,.76,.68),2,.00063,.25,13)
weather(old('孔雀蓝琉璃'),(.011,.019,.029),(.043,.07,.062),.79,.033)
weather(old('朱漆'),(.036,.014,.009),(.31,.036,.011),1.4,.01)
blade=next(o for o in s.objects if o.name.startswith('青霜'))
blade.scale=(.74,.84,1.04)
for o in list(s.objects):
    if o.name.startswith('玄门') and o.name.split()[2] in ('17','44','67','69','92','109','114'):
        for c in o.children:c.hide_viewport=c.hide_render=True
    if o.name.startswith('祈愿'):
        o.scale*=.77
        if R(0,1)<.62:o.hide_render=o.hide_viewport=True
    if o.name.startswith('流萤'):
        lo,hi=[int(n) for n in o.name.split()[-1].split('–')]
        count=(hi-lo)*40+int(hi!=120)
        orig=o.data
        b=Batch()
        for side in range(2):
            # Respect V1 bends and vary the radius of the filaments.
            start=side*len(orig.vertices)//2
            if side:
                # Locate the second five-sided strand after beads and hoops.
                ix=np.empty(len(orig.loops),np.int32)
                orig.loops.foreach_get('vertex_index',ix)
                quad=ix.reshape(-1,4)
                start=int(quad[(quad[:,0]>=25*count)&(quad[:,3]-quad[:,0]==5)][0,0])
            for j in [0,2,4]:
                idx=start+count*j*5
                line=[sum((orig.vertices[l].co for l in range(i,i+5)),V((0,0,0)))/5 for i in range(idx,idx+5*count,5)]
                b.line(line,[(.012 if not j else .0038)*(.83+.17*sin(i*.39)) for i in range(count)],old('金丝' if j==0 else '阳炎'),5)
                if not j:
                    for i in range(1,count,2):
                        p=line[i]+V((R(-.27,.27),R(-.16,.16),R(-.19,.25)))
                        r=R(.002,.017)
                        b.ball(p,(r,r*2,r),old('金丝'),4,2)
        o.data=proto(b)
# Rebuild rock surfaces. Keep the placement of the summit architecture.
rock=old('玄武 · striated granite')
use(rock)
surf=g.nodes.get('Principled BSDF')
v=xyz()
grain=val('VectorMath',v,(1,1,.257),operation='MULTIPLY')
wash=tex(grain,.34,7,.68,.18)
bed=tex(val('VectorMath',v,(.12,.12,1),operation='MULTIPLY'),.66,5,.61,.41)
mineral=tex(v,2.7,5,.68,.15)
stone=ramp(add(mul(wash,.73),mul(mineral,.27)),[(.24,(.004,.006,.009)),(.431,(.019,.022,.021)),(.575,(.25,.232,.182)),(.75,(.52,.49,.37))])
bedrock=mix(mul(.57,bed),stone,(.055,.048,.033),'MULTIPLY')
slope=node('SeparateXYZ',node('NewGeometry').outputs['Normal']).outputs[2]
plant=sat(add(add(mul(slope,.83),mul(bed,1.25)),add(mul(mineral,.6),-1.23)),3.5)
fissure=node('TexVoronoi',feature='DISTANCE_TO_EDGE')
plug(fissure.inputs['Vector'],val('VectorMath',grain,scale((.74,.58,.42),mineral),operation='ADD'))
plug(fissure.inputs['Scale'],.53)
vein=add(.44,mul(.56,sat(fissure.outputs[0],26)))
bedrock=mix(mul(.91,vein),(.002,.004,.005),bedrock)
plug(surf.inputs[0],mix(plant,bedrock,mix(wash,(.004,.014,.008),(.087,.157,.036))))
bump=node('Bump')
plug(bump.inputs['Height'],add(mul(vein,.23),add(mul(wash,.38),add(mul(bed,.23),mul(mineral,.16)))))
plug(bump.inputs['Strength'],.78);plug(bump.inputs['Distance'],.58)
plug(surf.inputs['Normal'],bump.outputs[0]);arrange()
# The cloud shader uses world-space erosion, height-dependent density and
# a warm single-scattering approximation in a real absorbing volume.
cloud=bpy.data.materials.new('岚涌 | density field')
cloud.use_nodes=True
cloud.cycles.emission_sampling='NONE'
graph(cloud.node_tree)
loc=node('TexCoord').outputs['Generated']
xx,yy,zz=node('SeparateXYZ',loc).outputs
def edge(v):return sat(mul(v,add(1,mul(v,-1))),12)
p=xyz()
drift=val('Value');keys(drift,'default_value',[(0,0),(120,28)])
v=val('VectorMath',p,scale((1,.116,0),drift),operation='ADD')
big=tex(v,.034,6,.64,.34)
mid=tex(v,.17,5,.67,.17)
u=add(mul(big,.72),mul(mid,.58))
cap=add(add(u,-.29),mul(zz,-.605))
rho=mul(mul(edge(xx),edge(yy)),mul(edge(zz),sat(cap,7.6)))
flight=node('TexCoord');flight.object=next(o for o in s.objects if o.name.startswith('青冥'))
rho=mul(rho,sat(add(283,mul(-1,length(flight.outputs['Object']))),.011))
sunlit=sat(add(mul(zz,1.89),add(mul(cap,-3.58),-.47)))
fade=val('RGB');storm(fade,(.121,.232,.342,1),(.027,.025,.085,1),(.56,.32,.169,1))
bright=val('RGB');storm(bright,(3.52,2.81,1.89,1),(.25,.27,.49,1),(4.1,2.64,1.33,1))
vol=node('VolumePrincipled')
plug(vol.inputs['Density'],mul(rho,.161))
plug(vol.inputs['Color'],(.44,.52,.58))
plug(vol.inputs['Anisotropy'],.32)
plug(vol.inputs['Emission Strength'],mul(rho,.109))
plug(vol.inputs['Emission Color'],val('VectorMath',scale(fade,add(1,mul(-1,sunlit))),scale(bright,sunlit),operation='ADD'))
node('OutputMaterial',None,vol.outputs[0]);arrange()
drop(o for o in s.objects if o.name.startswith(('云海','松','苍龙','回首')))
for x,y,z,dx,dy,dz in [(0,40,52,650,530,66),(0,697,55,610,402,78),(0,1154,6,480,321,44),(0,1450,6,480,255,117),(0,2470,202,700,492,118)]:
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    o=bpy.context.object;o.name='雾海 | %d'%y
    for c in list(o.users_collection):c.objects.unlink(o)
    col.objects.link(o)
    o.data.materials.append(cloud)
    for vt in o.data.vertices:vt.co=V((vt.co.x*dx,vt.co.y*dy,vt.co.z*dz))
    o.display_type='WIRE'
print('Atmosphere ready',flush=True)

# Split-granite ribs and erosion lines around the existing temple platforms.
layer('12 | 苍崖 · Eroded cliffs')
needles=[old('苍松 %d'%i) for i in range(3)]
bark=old('虬枝')
for m,c in zip(needles,[(.008,.019,.014),(.027,.064,.033),(.093,.125,.044)]):
    m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(*c,1)
pine=[]
for n in range(5):
    b=Batch()
    trunk=[V((.078*sin(i*.82+n),.039*cos(i*1.68+n),i*.115)) for i in range(10)]
    b.line(trunk,[.041*(1-i/10) for i in range(10)],bark,5)
    for k in range(21):
        i=2+k//3
        d=uv(2.399*k+n);p=trunk[i];w=R(.24,.51)*(1-k/27)
        tip=p+w*d+Z*R(.027,.166)
        b.line([p,tip-.077*Z,tip],[.015,.011,.003],bark,4)
        for j in range(9):
            a=j*2.4
            v=tip+uv(a)*w*R(.12,.65)+Z*R(-.054,.066)
            m=rng.choice(needles)
            for l in range(7):
                e=uv(a+l*2.4)*R(.018,.086)
                start=len(b.v);b.v.extend([v+e,v+Z*R(.055,.129)+e*.37,v+uv(a+l*2.4+.95)*.07-Z*.02])
                b.face((start,start+1,start+2),m)
    pine.append(proto(b))
# Continuous 2-D fBm on a periodic domain. Sharp shears break up silhouettes.
nr=np.random.default_rng(732)
def terrain(nx,nz,width,height):
    block=nr.random((height+2,width))
    xx=np.arange(nx)*width/nx
    zz=np.linspace(0,height,nz)[:,None]
    i=xx.astype(int);j=zz.astype(int)
    f=xx-i;d=zz-j
    a=(i+1)%width
    return (1-d)*((1-f)*block[j,i]+f*block[j,a])+d*((1-f)*block[j+1,i]+f*block[j+1,a])-.5
def reshape(o):
    src=o.data
    k,l,fac={352:(16,10,2),2356:(38,30,2),8664:(76,56,3)}[len(src.vertices)]
    verts=np.empty(len(src.vertices)*3,np.float32);src.vertices.foreach_get('co',verts)
    pts=verts.reshape(l+1,2,k,3)[:,0]
    cen=V(src.vertices[-1].co)
    if o.name=='嶙峋 | 1216':
        cen.x+=62;pts[:,:,0]+=62
    rr=np.mean(np.linalg.norm(pts[int(l*.59),:,:2]-np.array(cen[:2]),axis=-1))
    # Subdivide long ribs in both directions before fracturing.
    nx=k*fac;nz=l*fac+1
    ax=np.arange(nx)/fac;az=np.arange(nz)[:,None]/fac
    i=ax.astype(int);j=az.astype(int)
    fx=(ax-i)[...,None];fz=(az-j)[...,None]
    def interp(j):return pts[j,i]*(1-fx)+pts[j,(i+1)%k]*fx
    rows=interp(j)*(1-fz)+interp(np.minimum(j+1,l))*fz
    z=az/l;angle=ax*tau/k
    ribs=terrain(nx,nz,18,3)
    crags=terrain(nx,nz,34,10)
    strata=terrain(nx,nz,8,41)
    shatter=terrain(nx,nz,88,77)
    split=terrain(nx,nz,7,5)
    exposure=np.minimum(1,(1-z)*9+.22)
    if k<76:exposure=1
    relief=(.38*ribs+.177*np.tanh(10*ribs)+.198*crags+.153*strata+.101*shatter+.19*split)
    if k==76:relief*=.71
    fluting=np.sin(angle*21+5*split+.4*np.sin(z*17))
    shift=rr*exposure*(relief+.038*fluting)
    if pts[0,0,2]>0:shift*=np.minimum(1,.1+z*3)
    rows[:,:,0]+=np.cos(angle)*shift
    rows[:,:,1]+=np.sin(angle)*shift
    rows[:,:,2]+=rr*exposure*(.12*strata+.102*crags+.046*shatter+.1*split)
    if k<76:rows[:,:,2]+=rr*(.36*split+.15*ribs)*z**3
    rows=np.concatenate([rows,np.broadcast_to(np.array(cen),(1,nx,3))],axis=0)
    # A linked crown on ledges is cheaper than tessellating leaves per spire.
    if k>16:
        ct=138 if k==76 else 43
        for v in range(ct):
            iz=int(R(.45,.996)*nz) if v>ct*.4 else nz-1
            ix=rng.randrange(nx)
            p=V(rows[iz,ix])
            if p.z<1:continue
            size=R(1.35,5.1)*min(1,rr*.081)
            ob=dupe(rng.choice(pine),'崖松',p-Z*size*.11,size,R(0,tau))
            ob.rotation_euler.x=R(-.19,.19);ob.rotation_euler.y=R(-.17,.17)
    me=bpy.data.meshes.new('柱状节理')
    n=nx*nz
    faces=np.arange(n,dtype=np.int32);adj=faces+1;adj[nx-1::nx]-=nx
    me.vertices.add(n+nx);me.vertices.foreach_set('co',rows.astype('f').ravel())
    me.loops.add(4*n);me.loops.foreach_set('vertex_index',np.stack([faces,adj,adj+nx,faces+nx],axis=1).ravel())
    me.polygons.add(n);me.polygons.foreach_set('loop_start',faces*4)
    me.materials.append(rock);me.materials.append(old('苔 · juniper'))
    me.polygons.foreach_set('material_index',(faces>=n-nx).astype('i'))
    me.polygons.foreach_set('use_smooth',np.ones(n,dtype=bool))
    me.update(calc_edges=True)
    o.data=me
for o in list(s.objects):
    if o.name.startswith('嶙峋'):reshape(o)
print('Granite ready',flush=True)

layer('13 | 沧溟 · Celestial wyrm')
# A continuous tapered body. Local Y points towards the tail.
def hide(n,a,b,f,d=.045,r=.39,met=.24):
    return weather(mat(n,a,r,met),a,b,f,d,.28,1.7)
scute=hide('沧溟 · malachite',(.004,.023,.026),(.018,.32,.323),1.65,.023,.28,.46)
scale2=hide('沧溟 · weathered scales',(.002,.012,.024),(.03,.134,.155),1.2,.042,.29,.51)
skin=hide('沧溟 · draconic skin',(.002,.006,.009),(.026,.088,.092),1.12,.094)
nose=hide('沧溟 · basalt',(.003,.003,.006),(.073,.081,.072),2,.044,.36)
horn=hide('沧溟 · horn',(.075,.033,.013),(.66,.399,.178),1.52,.052,.41)
tooth=hide('沧溟 · ivory',(.213,.13,.049),(.83,.69,.44),2,.023)
ridge=hide('沧溟 · gilded crest',(.074,.026,.006),(.55,.291,.061),1.12,.072,.34,.51)
ventral=hide('沧溟 · ventral plates',(.043,.038,.026),(.463,.359,.166),1.3)
lip=hide('沧溟 · jaw',(.006,.003,.005),(.121,.026,.022),2.5)
mane=[mat('鬣 · %d'%i,c,.42,.16) for i,c in enumerate([(.002,.009,.011),(.012,.041,.042),(.164,.113,.046),(.074,.165,.14),(.45,.314,.126)])]
iris=mat('琥珀 · iris',(1,.296,.016),emit=2.7)
spark=mat('眼神光',(1,.89,.52),emit=7)
ink=mat('玄瞳',(.0006,.001,.0009),.17)
def curve(b,points,width,m,k=7,n=5):
    # Cubic Hermite segments through the spine of each horn or hair.
    ps=[V(p) for p in points]
    if isinstance(width,(int,float)):width=[width]*len(ps)
    line=[];rad=[]
    for i,(p,q) in enumerate(zip(ps,ps[1:])):
        a=(q-ps[max(0,i-1)])*.5;c=(ps[min(len(ps)-1,i+2)]-p)*.5
        for j in range(n):
            t=j/n
            line.append((1-t)**2*((1+2*t)*p+t*a)+t*t*((3-2*t)*q-(1-t)*c))
            rad.append(width[i]*(1-t)+width[i+1]*t)
    b.line(line+[ps[-1]],rad+[width[-1]],m,k)
def loft(b,sections,m):
    rows=[]
    for y,w,z,h in sections:
        rows.append([V((w*cos(t),y,z+h*sin(t))) for t in np.arange(48)*tau/48])
    b.strip(rows[::-1],m,True)
def tuft(b,pts,w,count,light=False):
    curve(b,pts,[w*.33,w*.67,w*.51,w*.18,.002],mane[1 if not light else 2],9)
    for j in range(count):
        a=R(0,tau);u=V((cos(a),R(-.5,.5),sin(a)))
        weight=R(.068,.178)*w
        ps=[p+u*w*(.65+.24*i)+V((R(-.18,.18),R(-.11,.11),R(-.16,.16)))*w for i,p in enumerate(pts)]
        ps[-1]+=(pts[-1]-pts[-2])*R(-.73,.88)
        curve(b,ps,[weight,weight*.82,weight*.68,weight*.44,.002],rng.choice(mane[2:] if light else mane[:4]),4,3)
base=obj('沧溟 | Cloudbreaker')
ride=next(o for o in s.objects if o.name.startswith('青冥'))
s.frame_set(4741)
A=ride.matrix_world.to_3x3().normalized()
origin=ride.matrix_world.translation.copy()
base.rotation_euler=A.to_euler()
keys(base,'location',[(71,origin+A@V((-26,54,-33))),(79,origin),(83,origin+A@V((-26,-18,25))),(92,origin+A@V((-109,-64,52)))])
def spine(t):
    return V((-13.45-13*sin(6.8*t)+45*t,26+64*t,1.53+10.8*sin(6.65*t)+7*sin(3.9*t)))
b=Batch();rows=[]
frames=[]
for j in range(191):
    t=j/190;p=spine(t);n=(spine(t+.0001)-spine(t-.0001)).normalized()
    if not j:u=X
    v=u.cross(n).normalized();u=n.cross(v).normalized()
    r=(3.3+.182*sin(14*t))*(1-.993*t**2.36)
    frames.append((p,n,u,v,r))
    row=[]
    for i in range(42):
        a=tau*(i+.5*(j%2))/42
        d=cos(a)*u+sin(a)*v
        row.append(p+d*r*.989)
        if j>=184:continue
        side=n.cross(d)
        # Convex, overlapping lamellae with an inlaid rim on the dorsal rows.
        w=.093*r;h=.99*(1-t**4)
        if sin(a)<-.7:
            if i==31:
                b.strip([[p+r*(u*cos(x)+v*sin(x))*f+n*h*z for x in np.linspace(3.91,5.53,19)] for f,z in [(.97,-.43),(1.023,-.15),(1.023,.29),(.998,.53)]],ventral)
            continue
        rows2=[]
        for l,width,high in [(-.62,.61,.975),(-.13,1.02,1.006),(.42,.81,1.027),(.79,.03,1.038)]:
            rows2.append([p+n*h*l+side*(x*w*width)+d*r*(high+.018*(1-x*x)) for x in [-1,0,1]])
        b.strip(rows2,rng.choice([scale2,scute,scute]) if sin(a)<.84 else ridge)
        if i%3==0:
            b.line([rows2[2][0],rows2[3][1],rows2[2][-1]],.004*r,ridge,4)
    rows.append(row)
    if j%3==0:
        q=p+r*v*.9
        curve(b,[q,q+v*.48*r+n*.25*r,q+.77*v*r+n*.59*r,q+.95*v*r+n*1.06*r],[r*.18,r*.14,r*.055,.002],horn,8,3)
        if j<145:
            for side in (-1,1):
                d=.58*v+.84*side*u;q=p+d*r*.91
                tuft(b,[q,q+.29*r*d+n*.3*r,q+.57*r*d+n*.91*r,q+.45*r*d+n*r*1.42,q+.78*r*d+n*1.96*r],r*.105,6)
b.strip(rows,skin,True)
# Paired jointed legs, tendons and hooked talons.
for j in (34,104):
    p,n,u,v,r=frames[j]
    for side in (-1,1):
        a=p+u*r*.72*side-v*r*.34
        elbow=a+u*r*.95*side+n*1.26*r-v*r*.92
        wrist=elbow+u*r*.25*side-n*1.41*r-v*r*.88
        curve(b,[a,elbow,wrist,wrist-v*.45*r],[.45*r,.35*r,.178*r,.24*r],scale2,14)
        for i in range(-1,3):
            q=wrist-v*r*.3+side*(i-.5)*u*.24
            t=q-n*1.58+u*side*.62*(i-1)-v*.96
            curve(b,[q,(q+t)*.5+v*.24,t],[.35,.27,.176],scute)
            curve(b,[t,t-n*.61-v*.4,t-n*.54-v*1.05],[.188,.143,.003],tooth)
body=b.done('云龙 | scales and talons',base,True)
body.shape_key_add(name='Basis')
for sign in [1,-1]:
    k=body.shape_key_add(name='Undulation %s'%sign)
    arr=np.empty(len(k.data)*3,'f')
    k.data.foreach_get('co',arr);arr=arr.reshape(-1,3)
    t=np.clip((arr[:,1]-26)/64,0,1)
    arr[:,2]+=sign*6*np.sin(9*t)*t;arr[:,0]+=sign*8*np.sin(11*t)*t
    k.data.foreach_set('co',arr.ravel())
    keys(k,'value',[(i,int((i%4==0)==(sign==1))) for i in range(68,96,2)])
head=obj('沧溟 | 回眸',None,base)
head.location=spine(0)
keys(head,'rotation_euler',[(76,(.25,.04,.46)),(79,(.023,-.10,.94)),(81,(-.33,-.27,1.65)),(86,(-.49,.11,1.92))])
b=Batch()
loft(b,[(-9.24,.01,.08,.02),(-9.14,1.28,.01,.66),(-8.56,2.14,.09,1.27),(-7.8,2.31,.1,1.39),(-7.1,1.99,.13,1.27),(-5.42,1.83,.21,1.22),(-4.18,2.39,.35,1.87),(-3.4,2.91,.23,2.42),(-2.14,3.39,.03,3.11),(-.27,3.75,.23,3.66),(1.4,3.43,.48,3.51),(3,3.24,.51,3.1),(5,2.64,.69,2.6),(6,.01,1,.02)],skin)
loft(b,[(-8.98,.02,-1.45,.045),(-8.62,1.2,-1.77,.52),(-7.68,1.94,-1.96,.62),(-5.01,2.18,-2.08,.74),(-2.54,2.72,-1.94,1.16),(1,3.1,-1.72,1.43),(2,.2,-1.5,.34)],ventral)
loft(b,[(-8.81,.16,-1.07,.08),(-7.9,1.97,-1.1,.54),(-5,1.82,-1.08,.51),(-2.1,2.69,-1,.74)],lip)
for sign in (-1,1):
    def pt(x,y,z):return V((sign*x,y,z))
    def line(ps,w,m,k=9):curve(b,[pt(*p) for p in ps],w,m,k)
    # Swept branched antlers with growth rings and tapered tips.
    line([(1.41,-.17,2.47),(2.48,.3,4.79),(2.87,1.55,6.1),(3.98,3.62,7.25),(4.31,5.82,8.24),(5.51,8.03,10.63)],[.91,.66,.49,.38,.255,.008],horn,15)
    for ps in [[(2.69,1.18,5.72),(3.62,.34,7.11),(3.51,.35,8.28),(4.32,.44,9.98)],[(3.64,3,6.88),(5.36,3.03,7.87),(6.27,4.43,8.36),(7.57,5.52,9.8)],[(4.17,5.44,8),(3.92,5.37,9.22),(4.08,5.69,10.47),(3.77,6.04,11.32)]]:
        line(ps,[.41,.267,.182,.004],horn,12)
    for i in range(8):
        b.ball(pt(2+.08*i,.16+i*.054,3.71+i*.164),(.8-.017*i,.8-.017*i,.158),ridge,13,6)
    # Eye socket, amber iris, narrow pupil, lids, cheek armour.
    b.ball(pt(2.44,-3.2,1.12),(.981,.71,.71),nose,24,14)
    b.ball(pt(2.67,-3.58,1.16),(.596,.445,.477),iris,24,16)
    b.ball(pt(2.85,-3.986,1.16),(.104,.073,.384),ink,16,12)
    b.ball(pt(2.76,-4.037,1.34),(.083,.039,.062),spark,10)
    for z in (1,-1):
        line([(2.08,-3.89,1.06),(2.48,-4.02,1.18+z*.31),(2.95,-3.95,1.21+z*.32),(3.35,-3.46,1.53)],[.04,.129,.118,.013],skin)
    for i in range(4):
        line([(1.06,-4.84,.89+i*.23),(1.89,-4.11,1.34+i*.22),(3.06,-3.61,1.84+i*.24),(3.61,-2.49,2.35+i*.23),(4.56,-.45,2.95+i*.25)],[.123,.29,.33,.198,.009],ridge if i==0 else scute)
    for i in range(5):
        line([(1.8,-4.21,.56-i*.26),(2.84,-3.33,.61-i*.29),(3.78,-2.08,.65-i*.45),(4.51,.18,1.79-i*.67)],[.154,.334,.48,.01],scute if i%2 else scale2)
    b.ball(pt(1.09,-8.46,.84),(.97,.86,.706),nose,24,14)
    b.ball(pt(1.32,-9.081,1.04),(.48,.24,.328),ink,18,12)
    line([(.83,-9.25,1.06),(1.31,-9.21,1.42),(1.83,-8.83,1.31),(1.91,-8.12,.85)],[.105,.217,.183,.04],scute)
    line([(.25,-9.02,-.58),(2.03,-8.59,-.49),(2.15,-7.49,-.81),(1.91,-5.83,-.73),(2.72,-3.18,-.93),(3.17,-1.51,-.41)],[.18,.24,.19,.142,.265,.038],nose)
    for j in range(10):
        y=-8.27+j*.52;x=2.04-.28*sin(j*.47)
        h=.53 if j!=1 else 1.36
        line([(x,y,-.61),(x+.071,y,-.91),(x+.082,y+.28,-.88-h)],[.209,.15,.006],tooth)
    # Broken scale ridges across the bridge of the nose.
    for j in range(6):
        for i in range(8):
            x=.165+i*.205;y=-7.08+j*.465+.12*(i%2)
            z=.171+(1.29+.52*(j/6)**4)*sqrt(max(.022,1-(x/(1.95+.37*(j/6)**3))**2))
            b.ball(pt(x,y,z),(.151,.25,.121),scale2 if j%2 else scute,7,4)
    # Fanned mane and beard with hundreds of separately tapered filaments.
    for i in range(58):
        a=R(-1.23,1.43);z=sin(a)*3.6;x=cos(a)*3.66
        p=pt(x,R(-2.3,1.8),z)
        w=R(1.3,3.56);h=R(5,10.1)
        tuft(b,[p,p+pt(w*.72,.98,z*.36),p+pt(w*1.43,h*.38,z*.59+.61),p+pt(w*1.13,h*.72,z*.63+1.39),p+pt(w*.63,h,z*.78+R(.74,2.62))],R(.155,.405),14,i%6==0)
    for i in range(21):
        p=pt(R(.06,1.76),R(-8.43,-5.62),-2.2);h=R(2.7,4.8)
        tuft(b,[p,p+pt(.29,.24,-1.08),p+pt(.8,1.71,-2.38),p+pt(1.5,3.25,-h*.81),p+pt(1.35,6.2,-h)],R(.11,.26),8,True)
    for j in range(2):
        line([(1.55,-8.62,.19),(3.42,-9.4,.06),(5.98,-8.86,.47+j*.31),(8.32,-7.33,.72+j*.94),(10.61,-5.82,-1.44+j*1.09),(11.21,-2.72,-3.65+j*1.33),(10.52,1.22,-4.13+j*.9),(9.92,4.06,-3.82),(11.11,6.89,-2.63+j)],[.211,.132,.112,.094,.072,.063,.043,.023,.002],ridge if j==0 else horn,9)
for i in range(13):
    z=1.37+i*.113
    b.ball((0,-7.9+.412*i,z),(.35+i*.037,.42,.241),scale2 if i%2 else scute,12,8)
b.done('龙首 | crown, eyes & mane',head,True)
# A broad warm key brings out the eye during the pass.
key=obj('返照',bpy.data.lights.new('返照','AREA'),base)
key.location=(1,10,12)
key.rotation_euler=(spine(0)-key.location).to_track_quat('-Z','Y').to_euler()
key.data.shape='DISK';key.data.size=14;key.data.color=(.89,.94,1)
keys(key.data,'energy',[(72,0),(78,8800),(81,8800),(86,0)])
print('Dragon ready',flush=True)

s.frame_set(421)
s.render.filepath='//proof/'
bpy.context.preferences.filepaths.save_version=0
print('Timeline ready',flush=True)
if 'save' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Nine_Skies_Cinema.blend'),compress=True)
