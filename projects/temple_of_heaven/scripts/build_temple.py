import bpy, math, os, random, json, sys, time
from math import sin, cos, pi
from mathutils import Vector
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'output'); os.makedirs(OUT,exist_ok=True)
random.seed(1420)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
def coll(name):
    global C
    C=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(C); return C
coll('01 | 祈谷坛 · 三层汉白玉台基')
def mat(name,rgb,metal=0,rough=.5,noise=False):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1);m.use_nodes=True
    n=m.node_tree.nodes;p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if noise:
        tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=4;tex.inputs['Detail'].default_value=3
        coord=n.new('ShaderNodeTexCoord');m.node_tree.links.new(coord.outputs['Object'],tex.inputs['Vector'])
        ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*(v*.76 for v in rgb),1);ramp.color_ramp.elements[1].color=(*(min(v*1.12,1) for v in rgb),1)
        m.node_tree.links.new(tex.outputs['Fac'],ramp.inputs[0]);m.node_tree.links.new(ramp.outputs[0],p.inputs['Base Color'])
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.15;bump.inputs['Distance'].default_value=.023;m.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs[0],p.inputs['Normal'])
    return m
stone=mat('汉白玉 | warm weathered marble',(.69,.68,.61),0,.7,True)
stoneLight=mat('新露石面 | pale marble',(.84,.82,.74),0,.62,True)
stoneDark=mat('石缝与浅浮雕阴影',(.36,.37,.34),0,.85)
paving=mat('灰色金砖与石坪',(.27,.285,.28),0,.9,True)
red=mat('朱红漆木',(.38,.036,.022),0,.4,True)
redLight=mat('格扇红木',(.5,.071,.034),0,.43)
blue=mat('群青彩画底色',(.015,.055,.20),.1,.38)
green=mat('石绿斗拱',(.025,.16,.115),.04,.48)
teal=mat('青绿彩画线',(.045,.28,.22),.07,.4)
gold=mat('鎏金与金线',(.76,.48,.095),.72,.29)
ochre=mat('彩画赭金',(.6,.39,.10),.35,.43)
dark=mat('门内阴影',(.018,.011,.008),0,.95)
tiles=[mat('霁蓝琉璃瓦 %02d'%i,(.012+i*.0018,.038+i*.003,.096+i*.009),.18,.26+(.01*i),True) for i in range(7)]
def mesh(name,v,f,m,smooth=False,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me);C.objects.link(o)
    if m: me.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    if uv:
        layer=me.uv_layers.new(name='Reference photo mapping')
        for p in me.polygons:
            for li,vi in zip(p.loop_indices,p.vertices):layer.data[li].uv=uv[vi]
    return o
class Batch:
    def __init__(self,name,m):self.name=name;self.m=m;self.v=[];self.f=[]
    def add(self,v,f):
        k=len(self.v);self.v.extend(v);self.f.extend(tuple(k+i for i in face) for face in f)
    def cube(self,p,s,a=0):
        x,y,z=[t/2 for t in s];v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        self.add([(p[0]+X*cos(a)-Y*sin(a),p[1]+X*sin(a)+Y*cos(a),p[2]+Z) for X,Y,Z in v],[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)])
    def tube(self,pts,r,sides=6):
        v=[]
        for i,p in enumerate(pts):
            tangent=Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(0,i-1)])
            tangent.normalize();ref=Vector((0,0,1)) if abs(tangent.z)<.95 else Vector((1,0,0));u=tangent.cross(ref).normalized();w=tangent.cross(u).normalized()
            for j in range(sides):v.append(Vector(p)+r*(cos(j*2*pi/sides)*u+sin(j*2*pi/sides)*w))
        f=[(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j) for i in range(len(pts)-1) for j in range(sides)]
        f.extend([tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))]);self.add(v,f)
    def finish(self,smooth=False):return mesh(self.name,self.v,self.f,self.m,smooth) if self.v else None
def box(name,p,s,m,a=0):
    b=Batch(name,m);b.cube(p,s,a);return b.finish()
def lathe(name,profile,m,n=192,xy=(0,0)):
    v=[(xy[0]+r*cos(2*pi*i/n),xy[1]+r*sin(2*pi*i/n),z) for r,z in profile for i in range(n)]
    f=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(profile)-1) for i in range(n)]
    return mesh(name,v,f,m,True)
def cylinder(name,r,z,h,m,xy=(0,0),n=96):return lathe(name,[(0,z),(r,z),(r,z+h),(0,z+h)],m,n,xy)
def polar(r,a,z):return (r*cos(a),r*sin(a),z)
def local(x,r,z,a):return (r*cos(a)-x*sin(a),r*sin(a)+x*cos(a),z)
def arc(batch,r,z,a0,a1,width=.04,n=30):batch.tube([polar(r,a0+(a1-a0)*j/n,z) for j in range(n+1)],width)
def relief(batch,r,a,z,w,h):
    # Low-relief cloud/ruyi ornament, modelled as a flowing ribbon.
    pts=[]
    for j in range(41):
        t=j/40;pts.append(local((t-.5)*w,r,z+h*(.27*sin(t*4*pi)+.18*sin(t*8*pi)),a))
    batch.tube(pts,.022,6)

# Terrace drums and moulded stone courses; public dimensional record.
terraces=[(45.15,0,1.73),(39.65,1.73,3.46),(34.1,3.46,5.2)]
for k,(r,z0,z1) in enumerate(terraces):
    lathe('第%d层台基 | Ø %.2f m'%(k+1,r*2),[(0,z0),(r-.3,z0),(r,z0+.12),(r,z0+.28),(r-.22,z0+.4),(r-.28,z1-.4),(r+.03,z1-.27),(r+.06,z1-.08),(r-.04,z1),(0,z1)],stone,512)
    cylinder('坛面铺装 %d'%k,r-.28,z1-.01,.05,paving,n=512)
    lathe('环形压边石 %d'%k,[(r-.7,z1+.055),(r+.08,z1+.055),(r+.08,z1-.08)],stoneLight,512)
    seams=Batch('台基分块石缝 %d'%k,stoneDark)
    for i in range(180):
        a=2*pi*i/180;seams.tube([polar(r-.225,a,z0+.43),polar(r-.225,a,z1-.42)],.008,4)
    seams.finish()

# Rails follow the circular plan, with real openings for stairways.
coll('02 | 汉白玉栏板 · 望柱 · 螭首')
for tier,(r,z0,z) in enumerate(terraces):
    rail=Batch('第%d层石栏板与扶手'%(tier+1),stoneLight);carve=Batch('第%d层栏板卷云浅浮雕'%(tier+1),stone)
    posts=Batch('第%d层望柱'%(tier+1),stoneLight);drains=Batch('第%d层出水石首'%(tier+1),stone)
    R=r-.48;n=round(2*pi*R/2.35)
    def open_at(a):
        return abs(R*cos(a))<6.3 or abs(R*sin(a))<3.65
    for j in range(n):
        a=2*pi*j/n;b=2*pi*(j+1)/n;mid=(a+b)/2
        if open_at(a) or open_at(b) or open_at(mid):continue
        span=2*R*sin((b-a)/2)-.23
        for zz,dep,ht in [(z+.18,.39,.26),(z+.56,.20,.49),(z+1.12,.27,.15)]:rail.cube(polar(R,mid,zz),(dep,span,ht),mid)
        for t in [-.32,0,.32]:rail.cube(local(t*span,R,z+.92,mid),(.18,.15,.3),mid+pi/2)
        posts.cube(polar(R,a,z+.72),(.32,.32,1.44),a)
        posts.cube(polar(R,a,z+.18),(.44,.44,.25),a)
        # Lotus-shaped carved capital via compact profile.
        rr=[(.19,1.32),(.225,1.4),(.20,1.51),(.15,1.57),(.10,1.62),(0,1.65)]
        nv=12;vs=[local(rad*cos(2*pi*q/nv),R+rad*sin(2*pi*q/nv),z+zz,a) for rad,zz in rr for q in range(nv)]
        posts.add(vs,[(h*nv+q,h*nv+(q+1)%nv,(h+1)*nv+(q+1)%nv,(h+1)*nv+q) for h in range(len(rr)-1) for q in range(nv)])
        relief(carve,R+.115,mid,z+.57,span*.82,.36)
        drains.cube(polar(r+.18,a,z-.18),(.55,.3,.25),a)
        drains.tube([polar(r+.18,a,z-.13),polar(r+.48,a,z-.19),polar(r+.53,a,z-.31)],.13,8)
    rail.finish();posts.finish();carve.finish(True);drains.finish(True)

coll('03 | 四向台阶 · 御路石')
steps=Batch('九级石阶',stone);stairrail=Batch('斜栏板与扶手',stoneLight);carved=Batch('御路云龙纹浮雕示意',stoneLight)
for ti,(r,z0,z1) in enumerate(terraces):
    for a in [-pi/2,0,pi/2,pi]:
        wide=abs(sin(a))>.9;lanes=[(-4.15,3.3),(4.15,3.3)] if wide else [(0,6.2)]
        length=4.25;outer=r+length-.42;inner=r-.42
        for x,w in lanes:
            for j in range(9):
                depth=length*(9-j)/9
                steps.cube(local(x,inner+depth/2,z0+(z1-z0)*(j+1)/18,a),(w,depth,(z1-z0)*(j+1)/9),a-pi/2)
        rails=[-6.05,-2.28,2.28,6.05] if wide else [-3.4,3.4]
        for x in rails:
            p0=local(x,outer,z0,a);p1=local(x,inner,z1,a)
            for h,rr in [(.22,.14),(.62,.11),(1.18,.13)]:stairrail.tube([(p0[0],p0[1],p0[2]+h),(p1[0],p1[1],p1[2]+h)],rr,8)
            for t in [0,.5,1]:
                pp=Vector(p0).lerp(Vector(p1),t);stairrail.cube((pp.x,pp.y,pp.z+.7),(.3,.3,1.45),a)
            # One continuous sloped solid: no overlapping coplanar block faces.
            vv=[local(x+dx,rr,zz+hh,a) for dx in [-.095,.095] for rr,zz,hh in [(outer,z0,.20),(inner,z1,.20),(inner,z1,.96),(outer,z0,.96)]]
            stairrail.add(vv,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            # Solid sloping cheek beneath each rail, seated in the lower terrace.
            slope=(z1-z0)/length;end=.22
            toppts=[local(x+dx,rr,zz,a) for dx,rr,zz in [(-.32,outer+end,z0+.15-end*slope),(.32,outer+end,z0+.15-end*slope),(.32,inner-end,z1+.15+end*slope),(-.32,inner-end,z1+.15+end*slope)]]
            bottompts=[(px,py,z0-.05) for px,py,pz in toppts]
            mesh('阶侧承托石 %d %.3f %.2f'%(ti,a,x),toppts+bottompts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],stone)
        if wide:
            vs=[local(x,y,z,a) for x,y,z in [(-2.0,outer,z0+.05),(2.0,outer,z0+.05),(2.0,inner,z1+.05),(-2.0,inner,z1+.05)]]
            lower=[(px,py,z0-.05) for px,py,pz in vs]
            mesh('御路石 %d %s'%(ti,a),vs+lower,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],stone)
            for j in range(7):
                t=(j+.5)/7;rr=outer-length*t;zz=z0+(z1-z0)*t+.10
                pts=[local(1.6*(u/30-.5),rr+.15*sin(u/30*4*pi),zz+.05*sin(u/30*4*pi),a) for u in range(31)]
                carved.tube(pts,.045,6)
steps.finish();stairrail.finish();carved.finish(True)

coll('04 | 殿身 · 十二檐柱 · 格扇门窗')
cylinder('殿身石须弥座',12.7,5.24,.44,stoneLight,n=256)
cylinder('室内地坪 · 为后续内饰预留',11.9,5.64,.10,paving,n=192)
cylinder('门内遮光衬层 · 制作内饰时移除',11.60,5.73,7.0,dark,n=192)
# Twelve bays with four tall door leaves each; southern central leaves open.
frames=Batch('门窗边框与槛墙',red);goldframes=Batch('格扇描金边线',ochre);lattice=Batch('菱花格栅 · 实体细木条',redLight);panels=Batch('门扇裙板',red);recess=Batch('格眼阴影',dark)
wallR=11.95;bottom=5.7;top=12.85;bay=2*pi/12
def rectbars(batch,x,r,z,w,h,a,th=.04):
    for dx in [-w/2,w/2]:batch.cube(local(x+dx,r,z,a),(th,.055,h),a-pi/2)
    for dz in [-h/2,h/2]:batch.cube(local(x,r,z+dz,a),(w,.055,th),a-pi/2)
for i in range(12):
    a=-pi/2+i*bay
    for side in [-.5,.5]:
        p=polar(12.1,a+side*bay,5.7)
        if side<0:
            cylinder('檐柱 %02d'%(i+1),.36,5.7,7.7,red,p[:2],48)
            lathe('柱础 %02d'%i,[(.48,5.68),(.48,5.83),(.41,5.94),(.37,6.02)],stoneLight,40,p[:2])
    width=2*wallR*math.tan(bay/2)-.68
    frames.cube(polar(wallR,a,12.30),(.32,width,.98),a)
    frames.cube(polar(wallR,a,5.89),(.34,width,.35),a)
    for j in range(4):
        x=(j-1.5)*width/4;w=width/4-.10
        is_open=i==0 and j in [1,2]
        if not is_open:
            panels.cube(local(x,wallR,8.53,a),(w,.17,5.35),a-pi/2)
            recess.cube(local(x,wallR+.10,9.32,a),(w-.22,.018,3.16),a-pi/2)
            rectbars(goldframes,x,wallR+.15,9.32,w-.17,3.32,a,.055)
            rectbars(goldframes,x,wallR+.15,6.76,w-.18,.70,a,.043)
            # Diamond grid clipped to each panel.
            ww=w-.28;hh=3.05
            for direction in [-1,1]:
                for n in range(-18,19):
                    c=n*.22;pts=[]
                    for xx in [-ww/2,ww/2]:
                        zz=direction*xx+c
                        if -hh/2<=zz<=hh/2:pts.append((xx,zz))
                    for zz in [-hh/2,hh/2]:
                        xx=(zz-c)/direction
                        if -ww/2<=xx<=ww/2:pts.append((xx,zz))
                    if len(pts)>=2:lattice.tube([local(x+xx,wallR+.145,9.32+zz,a) for xx,zz in pts[:2]],.018,4)
        else:
            # Recessed opened door leaf shows a real entrance without modelling an interior.
            panels.cube(local(x+(-.45 if j==1 else .45),wallR-.7,8.45,a),(.15,1.5,5.3),a-pi/2)
        recess.cube(local(x,wallR+.18,11.91,a),(w-.2,.025,.56),a-pi/2)
        rectbars(goldframes,x,wallR+.21,11.91,w-.15,.64,a,.045)
        for t in range(7):lattice.cube(local(x+(t-3)*(w-.3)/7,wallR+.23,11.91,a),(.022,.04,.54),a-pi/2)
        for dz in [-.18,0,.18]:lattice.cube(local(x,wallR+.23,11.91+dz,a),(w-.25,.04,.022),a-pi/2)
frames.finish();panels.finish();recess.finish();goldframes.finish();lattice.finish()

# Original flat albedo atlas, redrawn from researched Hexi painting references.
paint=mat('原创龙凤和玺彩画 | 蓝绿底金线',(.06,.28,.20),.05,.53)
im=bpy.data.images.load(os.path.join(ROOT,'textures','hexicaihua_albedo_v2.png'));im.pack()
nt=paint.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=im;nt.links.new(t.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
# Gold paint mask from the warm-color component, excluding blue/green pigments.
sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(t.outputs['Color'],sep.inputs['Color'])
sub=nt.nodes.new('ShaderNodeMath');sub.operation='SUBTRACT';nt.links.new(sep.outputs['Red'],sub.inputs[0]);nt.links.new(sep.outputs['Blue'],sub.inputs[1])
mask=nt.nodes.new('ShaderNodeMapRange');mask.inputs['From Min'].default_value=.10;mask.inputs['From Max'].default_value=.40;mask.inputs['To Min'].default_value=.02;mask.inputs['To Max'].default_value=.62;nt.links.new(sub.outputs[0],mask.inputs['Value']);nt.links.new(mask.outputs['Result'],nt.nodes.get('Principled BSDF').inputs['Metallic'])
coll('05 | 梁枋彩画 · 三层檐下斗拱')
def painted_ring(name,r,z,h,n):
    # Texture lives ON the curved beam surface, not on intersecting flat decals.
    lathe(name+' 木基层',[(r-.24,z),(r-.0005,z),(r-.0005,z+h),(r-.24,z+h),(r-.24,z)],blue,n=n*64)
    rim=Batch(name+' 金绿线脚',ochre)
    for dz in [.035,h-.035]:arc(rim,r+.026,z+dz,0,2*pi,.032,256)
    for i in range(n):
        a=2*pi*i/n;b=2*pi*(i+1)/n;vs=[];uv=[];v0,v1=(.506,.994) if i%2==0 else (.006,.494)
        for k in range(65):
            th=a+(b-a)*k/64
            vs.extend([polar(r,th,z+.06),polar(r,th,z+h-.06)]);uv.extend([(k/64,v0),(k/64,v1)])
        mesh(name+' 原创龙凤画心 %03d'%i,vs,[(2*k,2*k+2,2*k+3,2*k+1) for k in range(64)],paint,True,uv)
        rim.tube([polar(r+.035,a,z+.02),polar(r+.035,a,z+h-.02)],.027,6)
    rim.finish(True)
painted_ring('下檐额枋',12.18,12.8,.94,12)
painted_ring('下檐大额枋',12.28,13.93,.85,12)
painted_ring('中檐环枋',11.3,19.28,1.10,12)
painted_ring('上檐环枋',7.85,25.02,1.14,8)
def bracket_ring(label,r,z,n,reach,height):
    bg=Batch(label+' 青绿翘拱',green);bb=Batch(label+' 群青斗口',blue);trim=Batch(label+' 拱缘金线',ochre);rafters=Batch(label+' 放射椽飞',red);ends=Batch(label+' 椽端彩头',teal)
    for i in range(n):
        a=2*pi*i/n
        for level in range(4):
            rr=r+level*reach/4;zz=z+level*height/4
            # Keep neighboring bracket silhouettes separate around the circumference.
            w=min(.62+level*.19,.83*2*pi*(rr-.17)/n)
            # Upturned transverse gong profile extruded in the radial direction.
            coords=[(-w/2,.16),(-w/2,.34),(-w*.3,.23),(-w*.2,.05),(w*.2,.05),(w*.3,.23),(w/2,.34),(w/2,.16),(w*.28,-.12),(-w*.28,-.12)]
            vs=[local(x,rr+d,zz+y,a) for d in [-.17,.17] for x,y in coords];l=len(coords)
            (bg if level%2==0 else bb).add(vs,[tuple(reversed(range(l))),tuple(range(l,2*l))]+[(j,(j+1)%l,(j+1)%l+l,j+l) for j in range(l)])
            for x in [-w*.32,w*.32]:bb.cube(local(x,rr,zz+.33,a),(.23,.36,.23),a-pi/2)
            trim.tube([local(x,rr+.18,zz+y,a) for x,y in coords[:7]],.019,5)
            bg.cube(polar(rr+.28,a,zz+.20),(.85,.20,.21),a)
        p0=polar(r-.28,a,z+height*.5);p1=polar(r+reach+.5,a,z+height+.24);rafters.tube([p0,p1],.075,8)
        ends.cube(p1,(.17,.16,.16),a)
    bg.finish();bb.finish();trim.finish(True);rafters.finish();ends.finish()
bracket_ring('下檐斗拱',12.2,14.68,120,3.25,1.45)
bracket_ring('中檐斗拱',11.1,20.34,108,1.8,1.68)
bracket_ring('上檐斗拱',7.7,26.07,84,2.12,1.62)

coll('06 | 三重檐蓝琉璃瓦 · 瓦垄 · 滴水瓦当')
def roof(label,R,ri,z0,z1,count,rows,power):
    def shape(r):
        t=(R-r)/(R-ri)
        return z0+(z1-z0)*(t**power)-.16*sin(pi*min(t*5,1))
    profile=[(R-(R-ri)*j/80,shape(R-(R-ri)*j/80)) for j in range(81)]
    lathe(label+' 曲面屋胎',[(r,z-.10) for r,z in profile]+[(r,z-.32) for r,z in reversed(profile)]+[(R,z0-.10)],tiles[2],384)
    batches=[Batch(label+' 筒瓦色阶 %d'%i,m) for i,m in enumerate(tiles)]
    pans=Batch(label+' 底瓦接缝',tiles[1]);eaves=Batch(label+' 圆形龙纹瓦当',tiles[4]);drip=Batch(label+' 尖瓣滴水',tiles[3]);dots=Batch(label+' 瓦当浮纹',tiles[6]);fascia=Batch(label+' 红色连檐板',red)
    lathe(label+' 封檐板',[(R-.1,z0-.27),(R+.02,z0-.27),(R+.02,z0-.11),(R-.1,z0-.11)],red,512)
    for i in range(count):
        a=2*pi*i/count;da=2*pi/count
        for j in range(rows):
            t0=j/rows;t1=min((j+1.10)/rows,1);ra=R-(R-ri)*t0;rb=R-(R-ri)*t1
            # Tapered barrel tile, open underside. Individual overlaps produce real shadows.
            vs=[];w=min(.12,ra*da*.28)
            for k in range(3):
                r=ra+(rb-ra)*k/2;ww=min(.12,r*da*.28)
                for q in range(7):
                    ph=q*pi/6;vs.append(local(ww*cos(ph),r,shape(r)+.035+ww*sin(ph)+.035*(1-k/2),a))
            batches[random.randrange(7)].add(vs,[(k*7+q,k*7+q+1,(k+1)*7+q+1,(k+1)*7+q) for k in range(2) for q in range(6)])
        # Eave end disc is vertical, looking radially outward.
        center=polar(R+.035,a,z0+.045);vs=[center]+[local(.132*cos(q*2*pi/12),R+.05,z0+.045+.132*sin(q*2*pi/12),a) for q in range(12)]
        eaves.add(vs,[(0,q+1,(q+1)%12+1) for q in range(12)])
        dots.tube([local(.091*cos(q*2*pi/12),R+.057,z0+.045+.091*sin(q*2*pi/12),a) for q in range(13)],.012,5)
        ad=a+da/2;drip.add([local(-.12,R,z0,ad),local(.12,R,z0,ad),local(.08,R+.02,z0-.19,ad),local(0,R+.03,z0-.25,ad),local(-.08,R+.02,z0-.19,ad)],[(0,1,2,3,4)])
        fascia.cube(polar(R-.02,a,z0-.21),(.13,.09,.19),a)
    for b in batches:b.finish(True)
    eaves.finish();dots.finish(True);drip.finish();fascia.finish()
    for j in range(1,rows):
        r=R-(R-ri)*j/rows;arc(pans,r,shape(r)+.025,0,2*pi,.013,384)
    pans.finish(True)
roof('第一重檐',16.36,11.27,16.66,19.28,420,22,1.65)
roof('第二重檐',13.55,7.82,22.54,25.02,348,24,1.7)
roof('第三重檐',10.42,1.10,28.31,34.48,276,43,2.18)

coll('07 | 鎏金宝顶 · 九龙匾额')
lathe('宝顶蓝釉须弥座',[(1.12,34.25),(1.3,34.36),(1.31,34.55),(1.15,34.65),(1.14,35.02),(.88,35.18)],tiles[3],144)
lathe('鎏金宝顶 · 莲座束腰与珠体',[(.88,35.05),(.98,35.15),(.95,35.32),(.68,35.43),(.63,35.68),(.77,35.85),(.87,35.98),(.94,36.24),(1.08,36.60),(1.13,37.00),(1.03,37.4),(.8,37.76),(.43,38.02),(0,38.13)],gold,160)
lotus=Batch('宝顶莲瓣与箍线',gold)
for z,r in [(35.22,.97),(35.43,.71),(35.72,.72)]:arc(lotus,r,z,0,2*pi,.046,96)
for j in range(24):
    a=2*pi*j/24;lotus.tube([polar(.86,a,35.12),polar(1.00,a+.04,35.27),polar(.76,a+.07,35.44)],.031,6)
lotus.finish(True)
# Front faces south (-Y), vertical plaque hangs from the upper eave.
box('祈年殿匾 · 蓝地', (0,-9.88,26.67),(2.05,.20,3.75),blue)
border=Batch('九龙匾 · 透雕金框',gold)
for x in [-1.15,1.15]:
    border.cube((x,-10.02,26.7),(.26,.18,4.16))
    for j in range(15):
        z=24.78+j*.27;pts=[(x+.15*cos(t*2*pi/20),-10.15,z+.20*sin(t*2*pi/20)) for t in range(21)];border.tube(pts,.038,6)
for z in [24.65,28.73]:
    border.cube((0,-10.02,z),(2.58,.18,.22))
    for j in range(9):
        x=(j-4)*.28;border.tube([(x+.19*cos(t*2*pi/20),-10.16,z+.14*sin(t*2*pi/20)) for t in range(21)],.035,6)
border.finish(True)
font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf')
for i,ch in enumerate('祈年殿'):
    cu=bpy.data.curves.new('匾额金字 '+ch,'FONT');cu.body=ch;cu.font=font;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=.91;cu.extrude=.012;cu.bevel_depth=.006
    o=bpy.data.objects.new('匾额 · '+ch,cu);C.objects.link(o);o.location=(0,-10.04,27.8-i*1.1);o.rotation_euler=(pi/2,0,0);cu.materials.append(gold)
for o in C.objects:
    if '匾' in o.name:
        o.location.z-=.70
        o.location.y-=1.00
    if o.name.startswith('匾额 ·'):o.location.y+=.0425
# Two visible hangers terminate at the plaque top; the plaque clears the eaves.
hangers=Batch('匾额悬挂铜件',gold)
for x in [-.74,.74]:hangers.tube([(x,-10.15,28.0),(x,-10.95,28.0)],.045,8)
hangers.finish(True)

# Minimal load-bearing geometry is independent of ornamental interiors.
exec(compile(open(os.path.join(ROOT,'scripts','add_support_structure.py'),encoding='utf-8').read(),'add_support_structure.py','exec'))

coll('08 | 室外石坪')
box('广场基底',(0,0,-.19),(2000,2000,.38),paving)
# Paving joint grid rendered via shader, real-world scale.
nt=paving.node_tree;n=nt.nodes;p=n.get('Principled BSDF')
tex=n.new('ShaderNodeTexBrick');tex.inputs['Color1'].default_value=(.25,.27,.265,1);tex.inputs['Color2'].default_value=(.34,.35,.33,1);tex.inputs['Mortar'].default_value=(.13,.14,.14,1);tex.inputs['Scale'].default_value=1;tex.inputs['Mortar Size'].default_value=.009;tex.inputs['Brick Width'].default_value=1.2;tex.inputs['Row Height'].default_value=.8
coord=n.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],tex.inputs['Vector']);nt.links.new(tex.outputs['Color'],p.inputs['Base Color'])

coll('90 | 日光与摄影机')
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True
s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100
s.world.use_nodes=True;n=s.world.node_tree.nodes;n.clear();out=n.new('ShaderNodeOutputWorld');bg=n.new('ShaderNodeBackground');bg.inputs[0].default_value=(.43,.59,.8,1);bg.inputs[1].default_value=.65;s.world.node_tree.links.new(bg.outputs[0],out.inputs[0])
ld=bpy.data.lights.new('午后日光','SUN');ld.energy=2.6;ld.angle=.12;ob=bpy.data.objects.new('午后日光',ld);C.objects.link(ob);ob.rotation_euler=(math.radians(28),math.radians(-25),math.radians(-32))
ld=bpy.data.lights.new('天空柔光','AREA');ld.energy=1800;ld.shape='DISK';ld.size=35;ob=bpy.data.objects.new('天空柔光',ld);C.objects.link(ob);ob.location=(0,-30,35);ob.rotation_euler=(Vector((0,0,17))-ob.location).to_track_quat('-Z','Y').to_euler()
def camera(name,pos,target,lens=50,ortho=None):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);C.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_end=1000
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    return o
hero=camera('01 | 南面整体', (43,-129,43),(0,0,14.7),43)
camera('02 | 正南立面',(0,-105,18),(0,0,20),68)
camera('03 | 檐部与匾额特写',(13,-41,22),(0,0,24.8),61)
camera('04 | 台基与屋面俯视',(70,-96,101),(0,0,8),51)
camera('05 | 正南正交图',(0,-120,22),(0,0,22),50,99)
s.camera=hero;s.render.resolution_x=1800;s.render.resolution_y=1400
s.view_settings.view_transform='AgX'
try:s.view_settings.look='AgX - Medium High Contrast'
except:pass
s.render.film_transparent=False
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type=='VIEW_3D':
            ar.spaces.active.shading.type='SOLID';ar.spaces.active.shading.color_type='MATERIAL';ar.spaces.active.clip_end=1000;ar.spaces.active.region_3d.view_perspective='CAMERA'
for o in bpy.context.selected_objects:o.select_set(False)
readme=bpy.data.texts.new('READ ME | 模型范围与精度');readme.write('北京天坛祈年殿外观重建。单位：米。北 +Y，南立面 -Y。主体与三层祈谷坛已建；内饰留后续。外檐柱径向直径24.2m；下檐外径32.72m；坛面直径90.3/79.3/68.2m，高5.2m；地面至宝顶38.13m。公开尺寸口径存在差异，分层高度、瓦件数量、斗拱构造、雕纹是照片比例重建，非测绘级模型。集合01—08是外观，09为可隐藏的简化承重骨架，90为灯光相机。骨架为几何支撑示意，非真实榫卯测绘，未做承载力验算。彩画是参考实物重新绘制的平光蓝绿金色贴图，已打包，源文件在textures。详见项目references/SOURCES.md。')
exec(compile(open(os.path.join(ROOT,'scripts','organize_scene.py'),encoding='utf-8').read(),'organize_scene.py','exec'))
bpy.ops.file.pack_all()
s.render.filepath='//01_south_hero.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'Temple_of_Heaven_Qiniandian.blend'))
stats={'objects':len(bpy.data.objects),'vertices':sum(len(m.vertices) for m in bpy.data.meshes),'faces':sum(len(m.polygons) for m in bpy.data.meshes),'dimensions':{'terrace_diameters_m':[90.3,79.3,68.2],'terrace_height_m':5.2,'outer_column_diameter_m':24.2,'lower_eave_diameter_m':32.72,'ground_to_finial_m':38.13}}
with open(os.path.join(OUT,'model_stats.json'),'w',encoding='utf-8') as f:json.dump(stats,f,indent=2)
print('BUILD COMPLETE',stats,flush=True)
if '--render' in sys.argv:
    s.render.resolution_x=1400;s.render.resolution_y=1100;s.cycles.samples=24;s.render.filepath=os.path.join(OUT,'preview.png');bpy.ops.render.render(write_still=True)
