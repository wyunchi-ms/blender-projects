import bpy, math, random, os, json, time
from mathutils import Vector
from math import sin, cos, pi
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
os.makedirs(OUT, exist_ok=True)
random.seed(72)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != 'Collection': bpy.data.collections.remove(c)
base=bpy.data.collections.get('Collection'); base.name='00 | CVN-72'
COL=base
def collection(name):
    global COL
    COL=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(COL)
    return COL
def move(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    COL.objects.link(o); return o
def mat(name,color,metal=0,rough=.5):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    return m
gray=mat('Haze gray | painted naval steel',(.34,.40,.44),.22,.52)
light=mat('Upperworks | light gray',(.49,.55,.58),.15,.47)
edge=mat('Deck edges | muted gray',(.26,.31,.34),.25,.62)
dark=mat('Recesses / shadow',(.027,.038,.043),.1,.68)
black=mat('Boot topping',(.028,.033,.036),.1,.67)
red=mat('Antifouling | oxide red',(.24,.055,.035),.12,.6)
deck=mat('Nonskid | fine worn graphite',(.105,.125,.137),.12,.87)
white=mat('Weathered white deck paint',(.75,.76,.69),.03,.78)
yellow=mat('Safety yellow',(.72,.44,.055),.05,.65)
redpaint=mat('Safety red',(.5,.065,.035),.05,.62)
glass=mat('Bridge glass | blue black',(.018,.068,.09),.6,.18)
steel=mat('Cables / exposed steel',(.095,.12,.13),.75,.38)
bronze=mat('Propeller bronze',(.35,.22,.075),.75,.3)
rubber=mat('Tires',(.018,.02,.022),0,.9)
jetmat=mat('Aircraft ghost gray',(.49,.53,.54),.25,.45)
canopy=mat('Aircraft canopy',(.022,.064,.078),.67,.17)
# Real-scale procedural paint variation, independent of external texture files.
for material,scale,strength in [(gray,.42,.085),(light,.65,.045),(deck,2.4,.14),(red,.7,.06)]:
    nt=material.node_tree; p=nt.nodes.get('Principled BSDF')
    tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale
    tex.inputs['Detail'].default_value=3
    coord=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB'); color=material.diffuse_color[:3]
    ramp.color_ramp.elements[0].position=.15; ramp.color_ramp.elements[1].position=.85
    ramp.color_ramp.elements[0].color=(*(v*.80 for v in color),1)
    ramp.color_ramp.elements[1].color=(*(v*1.12 for v in color),1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=.055
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],p.inputs['Normal'])
def mesh(name,verts,faces,material,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); COL.objects.link(ob)
    if material: me.materials.append(material)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return ob
def bevel(o,w=.15):
    mod=o.modifiers.new('Machined / welded edge softening','BEVEL'); mod.width=w; mod.segments=2
    return o
def box(name,loc,size,material,bev=0):
    x,y,z=[v/2 for v in size]
    vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    o=mesh(name,vs,[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],material);o.location=loc
    if bev:bevel(o,bev)
    return o
def poly(name,pts,z,h,material,bev=0):
    n=len(pts); vs=[(x,y,z) for x,y in pts]+[(x,y,z+h) for x,y in pts]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,vs,fs,material)
    if bev:bevel(o,bev)
    return o
def cyl(name,loc,r,depth,material,rot=None,vertices=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=move(bpy.context.object);o.name=name;o.data.materials.append(material)
    if rot:o.rotation_euler=rot
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o
def sphere(name,loc,scale,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc)
    o=move(bpy.context.object);o.name=name;o.scale=scale;o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    return o
def line(name,pts,r,material):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=r;cu.bevel_resolution=1
    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,v in zip(sp.points,pts):p.co=(*v,1)
    o=bpy.data.objects.new(name,cu);COL.objects.link(o);cu.materials.append(material);return o
def rod(name,a,b,r,material):return line(name,[a,b],r,material)
def stripe(name,a,b,width,material,z=20.64):
    a,b=Vector(a),Vector(b);d=b-a;n=Vector((-d.y,d.x)).normalized()*width/2
    return poly(name,[a+n,b+n,b-n,a-n],z,.012,material)
def text(name,body,loc,size,material,rotation=(0,0,0)):
    cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.008
    o=bpy.data.objects.new(name,cu);COL.objects.link(o);o.location=loc;o.rotation_euler=rotation;cu.materials.append(material);return o
# Compact geometry batches for thousands of fittings.
class Batch:
    def __init__(self,name,material):self.name=name;self.material=material;self.v=[];self.f=[]
    def cube(self,loc,size):
        x,y,z=loc;a,b,c=[s/2 for s in size];k=len(self.v)
        self.v += [(x+i*a,y+j*b,z+l*c) for i,j,l in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        self.f += [tuple(k+i for i in f) for f in [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]]
    def beam(self,a,b,r,sides=6):
        a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.cross(Vector((0,0,1)))
        if u.length<.01:u=d.cross(Vector((0,1,0)))
        u.normalize();v=d.cross(u);k=len(self.v)
        for p in [a,b]:
            for j in range(sides):self.v.append(tuple(p+r*(cos(j*2*pi/sides)*u+sin(j*2*pi/sides)*v)))
        self.f += [tuple(k+j for j in reversed(range(sides))),tuple(k+sides+j for j in range(sides))]
        self.f += [(k+j,k+(j+1)%sides,k+(j+1)%sides+sides,k+j+sides) for j in range(sides)]
    def finish(self):return mesh(self.name,self.v,self.f,self.material)
rails=Batch('Safety railings | stanchions and two courses',light)
def railing(a,b,height=1.05):
    a,b=Vector(a),Vector(b);n=max(1,int((b-a).length/2.4))
    for i in range(n+1):
        p=a+(b-a)*i/n;rails.beam(p,p+Vector((0,0,height)),.045)
    for z in [height*.5,height]:rails.beam(a+Vector((0,0,z)),b+Vector((0,0,z)),.038)
print('BUILD: hull',flush=True)
collection('01 | Hull · 333 m · full underwater body')
# Longitudinal stations, stern -> bow. Half-breadths refer to waterline.
stations=[(-160,11),(-153,15.8),(-140,18.6),(-115,20),(-80,20.4),(-35,20.4),(20,20.4),(70,20),(105,17.3),(130,12.4),(150,5.5),(160,1.7),(165,.15)]
levels=[(-11.3,.18),(-10,.55),(-7,.87),(-2,1),(0,1),(2,1.015),(8,1.045),(14,1.10),(19.6,1.16)]
verts=[]
for z,m in levels:
    for x,w in stations:
        # Raised stern bottom, sharp fine bow and full midships.
        zz=z
        if z< -2:zz += max(0,(-x-118)/42)*(-z-2)*.55
        verts.append((x,w*m,zz))
    for x,w in reversed(stations):
        zz=z
        if z< -2:zz += max(0,(-x-118)/42)*(-z-2)*.55
        verts.append((x,-w*m,zz))
n=len(stations)*2;faces=[]
for j in range(len(levels)-1):
    for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
faces+=[tuple(reversed(range(n))),tuple(range((len(levels)-1)*n,len(levels)*n))]
hull=mesh('CVN-72 | continuous faired hull',verts,faces,gray,True)
hull.data.materials.append(red);hull.data.materials.append(black)
for p in hull.data.polygons:
    z=sum(hull.data.vertices[i].co.z for i in p.vertices)/len(p.vertices)
    p.material_index=1 if z< -2 else (2 if z<2 else 0)
sub=hull.modifiers.new('Faired frames','SUBSURF');sub.levels=2;sub.render_levels=2
# Bilge keels and underwater shafts / rudders.
for s in [-1,1]:
    poly('Bilge keel',[(x,s*y) for x,y in [(-85,18),(-80,19.8),(67,19.3),(77,17.9)]],-6,.24,red)
for y in [-13,-5,5,13]:
    rod('Shaft fairing',(-112,y,-6),(-155,y,-7.7),.8,red)
    rod('Exposed propeller shaft',(-151,y,-7.6),(-162,y,-8.1),.36,bronze)
    sphere('Propeller hub',(-159,y,-8),(1.8,.75,.75),bronze)
    for j in range(5):
        a=j*2*pi/5
        vs=[(-159.3,y+.6*cos(a),-8+.6*sin(a)),(-158.2,y+2.8*cos(a+.2),-8+2.8*sin(a+.2)),(-159,y+3.2*cos(a+.55),-8+3.2*sin(a+.55)),(-160,y+1.2*cos(a+.6),-8+1.2*sin(a+.6))]
        mesh('Five-bladed screw',vs,[(0,1,2,3)],bronze)
for y in [-9,9]:box('Rudder',(-163,y,-6.6),(4.4,.65,6.2),red,.3)
deckpts=[(166.5,-7),(161,-13.5),(143,-19),(109,-23.5),(78,-25),(72,-30),(52,-30),(45,-27),(5,-27),(-5,-32),(-28,-32),(-33,-29),(-74,-29),(-84,-33),(-140,-33),(-159,-26),(-166.5,-24),(-166.5,22),(-151,29),(-125,40),(-108,43.8),(51,43.8),(69,31),(86,26),(117,22),(150,15),(166.5,7)]
collection('02 | Flight deck · shaped overhangs and galleries')
poly('Flight deck | asymmetric Nimitz planform',deckpts,19.65,.86,edge,.12)
poly('Nonskid wearing surface',deckpts,20.50,.11,deck)
# Deep structural sponsons under outboard deck.
for s in [-1,1]:
    for x,length,w in [(-116,38,32),(-63,43,31),(-9,43,31),(37,37,30),(88,25,25)]:
        outer=w if s<0 else (41 if x<45 else w)
        pts=[(x-length/2,s*20),(x+length/2,s*20),(x+length/2-3,s*outer),(x-length/2+3,s*outer)]
        poly('Cantilevered gallery / sponson',pts,15,3.9,gray,.18)
        for xx in range(int(x-length/2)+3,int(x+length/2)-2,5):
            vs=[(xx,s*21,8.5),(xx,s*21,18.8),(xx,s*(outer-.5),18.8)]
            ob=mesh('Triangular gallery knee',vs,[(0,1,2)],edge);so=ob.modifiers.new('Web thickness','SOLIDIFY');so.thickness=.18
# Narrow catwalks, safety nets and deck-edge ribbing.
net=Batch('Outboard safety net frames and woven mesh',steel)
rib=Batch('Deck edge stiffeners',gray)
for a,b in zip(deckpts,deckpts[1:]+deckpts[:1]):
    a,b=Vector(a),Vector(b);d=b-a;u=Vector((-d.y,d.x)).normalized()
    mid=(a+b)/2
    if (mid+u).length<mid.length:u=-u
    # Low perimeter catwalk: horizontal safety net never an upright fence on flight deck.
    stripe('Recessed perimeter catwalk',a+u*.5,b+u*.5,1,gray,19.35)
    n=max(1,int(d.length/2))
    for j in range(n+1):
        p=a+d*j/n;rib.cube((p.x,p.y,19.78),(.22,.22,1.25))
        q=p+u*2.1;net.beam((p.x,p.y,19.6),(q.x,q.y,19.8),.045)
    for off in [.5,1,1.5,2.1]:
        p=a+u*off;q=b+u*off;net.beam((p.x,p.y,19.6+off*.095),(q.x,q.y,19.6+off*.095),.02 if off<2 else .055)
net.finish();rib.finish()
print('BUILD: deck systems',flush=True)
collection('03 | Elevators · hatches · catapults · arresting gear')
for num,x,y in [(1,62,-23),(2,-16,-25),(3,-105,-26),(4,-122,34)]:
    box('Aircraft elevator %d | 22 x 15 m'%num,(x,y,20.65),(22,14,.14),edge,.12)
    for dx in [-10.8,10.8]:stripe('Elevator yellow boundary',(x+dx,y-6.8),(x+dx,y+6.8),.16,yellow,20.74)
    for dy in [-6.8,6.8]:stripe('Elevator yellow boundary',(x-10.8,y+dy),(x+10.8,y+dy),.16,yellow,20.74)
    # Seams on elevator surface.
    for dx in [-5,0,5]:stripe('Elevator panel seam',(x+dx,y-6.5),(x+dx,y+6.5),.045,steel,20.75)
    box('Elevator edge lift housing',(x,y+(-7 if y<0 else 7),16.7),(18,.6,4.5),gray,.08)
    text('Elevator designation',str(num),(x,y,20.76),1.6,white)
for i,(a,b) in enumerate([((55,-8),(157,-8)),((49,10),(155,10)),((-57,11),(43,27)),((-69,24),(32,40))],1):
    a,b=Vector(a),Vector(b);d=(b-a).normalized();per=Vector((-d.y,d.x))
    stripe('C%d | steel catapult trough'%i,a,b,.66,steel,20.77)
    for side in [-1,1]:stripe('Catapult rail',a+per*.4,b+per*.4 if side==1 else b-per*.4,.08,light,20.79) if side==1 else stripe('Catapult rail',a-per*.4,b-per*.4,.08,light,20.79)
    stripe('Catapult launch shuttle',a+d*12,a+d*14,.9,light,20.81)
    c=a-d*7; ang=math.atan2(d.y,d.x)
    # Flush deflector panels retain readable carrier deck layout.
    o=box('C%d | jet blast deflector'%i,(c.x,c.y,20.72),(5,13,.18),edge,.04);o.rotation_euler.z=ang
    for j in range(-2,3):
        p=c+per*j*2.5;stripe('JBD panel hinge',p-d*2.4,p+d*2.4,.075,steel,20.84)
    text('Catapult number',str(i),(a.x+3,a.y+1.3,20.82),1.6,yellow,rotation=(0,0,ang-pi/2))
# Angled landing area: centerline offsets toward port in the forward direction.
start=Vector((-160,-4));end=Vector((65,30));u=(end-start).normalized();normal=Vector((-u.y,u.x))
for side in [-1,1]:
    stripe('Landing area | white edge',start+normal*side*10.2,end+normal*side*10.2,.42,white)
    stripe('Landing area | dark border',start+normal*side*10.65,end+normal*side*10.65,.12,black)
for d in range(0,216,9):
    a=start+u*d;stripe('Landing centerline | dashed',a,a+u*4.7,.42,white,20.68)
stripe('Landing centerline | yellow datum',start+normal*.75,end+normal*.75,.12,yellow,20.69)
for d in [17,27,37,47]:
    p=start+u*d
    for s in [-1,1]:stripe('Touchdown distance bars',p+normal*s*6.3,p+normal*s*9.5,1.3,white,20.69)
for i,d in enumerate([35,48,61,74],1):
    p=start+u*d
    a=p-normal*12;b=p+normal*12
    line('Arresting cable %d'%i,[(a.x,a.y,20.82),(p.x,p.y,20.77),(b.x,b.y,20.82)],.075,steel)
    for q in [a,b]:box('Arresting wire sheave',(q.x,q.y,20.8),(.75,.6,.32),gray,.06)
# Starboard foul line and forward taxi line.
for a,b in [((-155,-19),(-72,-17)),((-72,-17),(28,-16)),((28,-16),(145,-16)),((74,22),(142,16))]:
    a,b=Vector(a),Vector(b);d=b-a;n=Vector((-d.y,d.x)).normalized()
    count=int(d.length/3)
    for j in range(count):
        p=a+d*j/count;q=a+d*(j+.65)/count
        stripe('Alternating red / white foul line',p,q,.25,white if j%2==0 else redpaint,20.7)
text('Bow deck number','72',(140,0,20.72),11,white,(0,0,-pi/2))
text('Stern deck number','72',(-154,12,20.72),8,white,(0,0,-pi/2))
# Tie-down sockets distributed over the usable deck, inset so the silhouette remains clean.
def inside(x,y):
    ok=False;j=len(deckpts)-1
    for i in range(len(deckpts)):
        xi,yi=deckpts[i];xj,yj=deckpts[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi:ok=not ok
        j=i
    return ok
ties=Batch('Deck | recessed five-point tie-down sockets',steel)
for x in range(-158,159,4):
    for y in range(-31,43,4):
        if not all(inside(x+dx,y+dy) for dx,dy in [(-2,-2),(2,2),(-2,2),(2,-2)]):continue
        for a in [0,pi/2]:ties.beam((x-.14*cos(a),y-.14*sin(a),20.635),(x+.14*cos(a),y+.14*sin(a),20.635),.043,5)
ties.finish()
print('BUILD: island',flush=True)
collection('04 | Island · bridge · primary flight control')
# Island sits on the STARBOARD quarter. Forward is +X, port is +Y.
poly('Island lower tapered footprint',[(-69,-28),(-69,-17),(-60,-15),(-28,-15),(-23,-19),(-25,-28)],20.65,11,gray,.15)
box('Island central tower',(-46,-23,36),(34,11.5,15),light,.17)
box('Navigation bridge wing',(-32,-22,35),(18,16,3.1),light,.22)
box('Navigation bridge visor',(-32,-22,36.75),(19,17,.35),edge,.1)
box('Flag bridge forward',(-28,-22.5,30.9),(12,14,2.5),gray,.17)
box('Flag bridge roof',(-28,-22.5,32.3),(13,15,.35),edge,.08)
box('Primary flight control aft overhang',(-60,-20.5,40.2),(13,17,3.5),light,.24)
box('Pri-Fly roof',(-60,-20.5,42.1),(14.2,18,.45),edge,.1)
box('Island upper roof',(-43,-23,44.2),(26,12,.7),gray,.16)
box('Upper equipment house',(-41,-24,46.2),(12,8,3.4),light,.14)
windows=Batch('Bridge and Pri-Fly | individual tinted windows',glass)
frames=Batch('Bridge | mullions and window eyebrows',light)
for cx,cy,z,l,w in [(-32,-22,35,18,16),(-28,-22.5,30.9,12,14),(-60,-20.5,40.2,13,17)]:
    for sy in [-1,1]:
        for j in range(int(l/1.55)):
            x=cx-l/2+.95+j*1.55
            windows.cube((x,cy+sy*(w/2+.02),z+.17),(1.24,.055,1.15))
            frames.cube((x,cy+sy*(w/2+.09),z+.85),(1.5,.20,.10))
    for sx in [-1,1]:
        for j in range(int(w/1.55)):
            y=cy-w/2+.9+j*1.55
            windows.cube((cx+sx*(l/2+.02),y,z+.17),(.055,1.24,1.15))
windows.finish();frames.finish()
text('Island number | inboard','72',(-45,-16.98,37.4),6.1,white,(pi/2,0,pi))
text('Island number | outboard','72',(-46,-28.79,38.4),6.3,white,(pi/2,0,0))
text('Name board','ABRAHAM LINCOLN',(-47,-14.94,25.4),1.05,white,(pi/2,0,pi))
text('Island aft number','72',(-69.06,-22,26.8),3.9,white,(pi/2,0,-pi/2))
# Platforms, ladders, ventilation louvers and access doors.
for cx,cy,z,l,w in [(-47,-14,28,28,2),(-47,-15,33,23,1.8),(-59,-20.5,42.4,14,18),(-43,-23,44.7,26,12),(-43,-29.6,32,29,2)]:
    if w<3:box('Island catwalk',(cx,cy,z),(l,w,.2),gray,.05)
    railing((cx-l/2,cy+w/2,z+.15),(cx+l/2,cy+w/2,z+.15))
    railing((cx-l/2,cy-w/2,z+.15),(cx+l/2,cy-w/2,z+.15))
for x in [-64,-56,-31]:
    for y in [-15.04,-28.9]:
        box('Weather door',(x,y,23),(1.05,.08,2),edge,.08)
        cyl('Door wheel',(x,y+(.08 if y>-20 else -.08),23.1),.18,.05,light,(pi/2,0,0))
for x,z in [(-60,30),(-45,30),(-52,42),(-34,40)]:
    box('Ventilation grille recess',(x,-28.82,z),(3.1,.1,1.5),dark,.05)
    for j in range(7):box('Louver',(x,-28.94,z-.6+j*.19),(2.95,.15,.07),gray)
for x,y,z,h in [(-65,-14.5,23,7),(-53,-16.8,33,9),(-32,-28.9,37,7)]:
    for dx in [-.35,.35]:rod('Vertical ladder rail',(x+dx,y,z),(x+dx,y,z+h),.045,light)
    for j in range(int(h/.35)):rod('Ladder rung',(x-.35,y,z+j*.35),(x+.35,y,z+j*.35),.035,light)
# Small awards / signal color plates.
for j,c in enumerate([redpaint,yellow,white,redpaint,glass,white]):box('Awards ribbon panel',(-56+j*1.2,-28.92,27.5),(1,.07,.65),c)
collection('05 | Masts · radars · satellite antennas')
# Forward tapered lattice mast and yardarms.
for x0,y0,x1,y1 in [(-38,-27,-40,-25),(-44,-27,-42,-25),(-38,-20,-40,-23),(-44,-20,-42,-23)]:
    rod('Main mast lattice leg',(x0,y0,46),(x1,y1,60),.16,gray)
for z in [48,51,54,57,60]:
    width=3.0-(z-46)*.12
    for yy in [-24-width,-24+width]:rod('Mast crossmember',(-41-width,yy,z),(-41+width,yy,z),.11,light)
    for xx in [-41-width,-41+width]:rod('Mast crossmember',(xx,-24-width,z),(xx,-24+width,z),.11,light)
    if z<60:
        rod('Mast diagonal brace',(-41-width,-24-width,z),(-41+width-.3,-24-width+.3,z+3),.085,light)
        rod('Mast diagonal brace',(-41-width,-24+width,z),(-41+width-.3,-24+width-.3,z+3),.085,light)
rod('Main mast top pole',(-41,-24,59),(-41,-24,64),.14,gray)
for z,span in [(51,20),(56,15),(60,8)]:
    rod('Main mast yardarm',(-41,-24-span/2,z),(-41,-24+span/2,z),.15,gray)
    rod('Yardarm support',(-41,-24, z-2),(-41,-24+span/2,z),.08,light)
    rod('Yardarm support',(-41,-24, z-2),(-41,-24-span/2,z),.08,light)
    for s in [-1,1]:rod('Yard aerial',(-41,-24+s*span/2,z),(-41,-24+s*span/2,z+2),.045,light)
# Aft radar mast.
rod('Aft radar mast',(-70,-24,23),(-70,-24,51),.52,gray)
for z in [31,40,48]:
    box('Aft mast service platform',(-70,-24,z),(5,6,.28),gray,.06)
    railing((-72.5,-27,z),(-67.5,-27,z));railing((-72.5,-21,z),(-67.5,-21,z))
rod('Aft mast crossarm',(-70,-32,44),(-70,-15,44),.16,gray)
def radar_panel(name,x,y,z,w,h,ang=0):
    o=box(name,(x,y,z),(.35,w,h),edge,.08);o.rotation_euler.z=ang
    # Fine rectangular lattice, open-looking face.
    grid=Batch(name+' | antenna grid',light)
    def pt(dx,dy,dz):return(x+dx*cos(ang)-dy*sin(ang),y+dx*sin(ang)+dy*cos(ang),z+dz)
    for j in range(int(w/.42)+1):
        yy=-w/2+j*.42;grid.beam(pt(.22,yy,-h/2),pt(.22,yy,h/2),.028)
    for j in range(int(h/.4)+1):
        zz=-h/2+j*.4;grid.beam(pt(.22,-w/2,zz),pt(.22,w/2,zz),.028)
    grid.finish()
radar_panel('SPS-48 style planar search radar',-46,-25,53,6,6,-.2)
radar_panel('SPS-49 style long-range antenna',-70,-24,53.1,8.8,3.2,.2)
cyl('Search antenna turntable',(-70,-24,50.5),1.1,1.2,gray)
radar_panel('Surface search antenna',-40,-24,62.4,4.2,.9,.5)
for x,y,z,r in [(-22,-26,38.5,2.2),(-77,-26,36,2.05),(-56,-27,47,1.6),(-28,-20,43,1.15),(-60,-19,45,1.05),(-80,-20,29,1.1),(-11,-31,24.4,1.6)]:
    cyl('SATCOM pedestal',(x,y,z-1.7),r*.65,2.4,gray)
    sphere('SATCOM radome',(x,y,z),(r,r,r),white)
    cyl('Radome base ring',(x,y,z-.65),r*.94,.16,edge)
for x,y,z in [(-29,-25,46),(-51,-20,46),(-53,-25,46),(-66,-24,43),(-32,-28,44),(-38,-18,43),(-61,-30,44)]:
    rod('Whip antenna',(x,y,z),(x,y,z+random.uniform(4,7)),.04,light)
    cyl('Antenna insulator',(x,y,z+.2),.14,.4,black)
# Signal halyards and stays.
for y in [-32,-29,-19,-16]:line('Signal halyard',[(-41,y,55.8),(-42,y,45)],.017,steel)
line('Mast wire stay',[(-41,-24,63),(-20,-24,39)],.022,steel)
line('Aft mast wire stay',[(-41,-24,60),(-70,-24,51)],.022,steel)
# US flag in cloth geometry on a small staff.
rod('Ensign staff',(-70,-24,54.8),(-70,-24,58),.05,light)
flagvs=[];flagfs=[]
for row in range(14):
    for col in range(13):
        t=col/12;flagvs.append((-70-3.5*t,-24+.18*sin(t*9+row*.15)*t,57.7-row/13*1.85))
for r in range(13):
    for c in range(12):flagfs.append((r*13+c,r*13+c+1,(r+1)*13+c+1,(r+1)*13+c))
fl=mesh('US ensign | striped cloth',flagvs,flagfs,white);fl.data.materials.append(redpaint);fl.data.materials.append(glass)
for p in fl.data.polygons:
    row=p.index//12;col=p.index%12;p.material_index=2 if row<7 and col<5 else row%2
print('BUILD: exterior fittings',flush=True)
collection('06 | Exterior fittings · boats · self-defense mounts')
vents=Batch('Hull ventilation louvers',edge)
for s in [-1,1]:
    # Narrow gallery openings and regular grilles.
    for x in range(-132,110,12):
        y=s*(23.0 if abs(x)<100 else 21.3)
        box('Gallery dark opening',(x,y,12.2),(7,.08,2.2),dark,.15)
        for j in range(9):vents.cube((x-3+j*.75,y+s*.1,12.2),(.12,.16,2.1))
        box('Hull service hatch',(x+4.2,y,8.6),(1.4,.11,2.2),edge,.06)
    for x in range(-125,69,8):
        yy=s*(42.5 if s>0 else 33.2)
        # Cylinder canisters in racks beneath the deck edge.
        box('Liferaft cradle',(x,yy,17.65),(5,1.7,.18),edge,.03)
        for dx in [-1.5,0,1.5]:
            cy=cyl('Inflatable liferaft canister',(x+dx,yy,18.45),.62,2.0,light,(pi/2,0,0),12)
            for dy in [-.62,.62]:cyl('Canister securing band',(x+dx,yy+dy,18.45),.64,.10,gray,(pi/2,0,0),12)
    # Hull side service walks below the flight deck, with proper handrails.
    for x,length,y in [(-90,58,23.5),(-14,56,23.5),(66,38,22.8)]:
        box('Hull service walkway',(x,s*y,8),(length,1.5,.25),gray,.08)
        railing((x-length/2,s*(y+.7),8.2),(x+length/2,s*(y+.7),8.2))
vents.finish()
# Bow anchors, hawse holes and mooring pockets.
for s in [-1,1]:
    sphere('Hawse pipe black recess',(144,s*11,10.5),(2,.22,1.6),dark)
    rod('Anchor shank',(143,s*11.3,11),(143,s*11.3,7.8),.24,steel)
    rod('Anchor crown',(141.8,s*11.3,7.8),(144.2,s*11.3,7.8),.21,steel)
    for dx in [-1,1]:rod('Anchor fluke',(143+dx*1.2,s*11.3,7.8),(143+dx*1.7,s*11.3,9),.19,steel)
    for x in [151,136,-150]:
        yy=s*(8 if x>145 else 15)
        box('Mooring pocket',(x,yy,15.9),(3,.15,1.5),dark,.28)
# Stern transom open galleries, name, and boat bay.
box('Stern gallery shadow',(-160.2,0,10.8),(.2,25,4),dark,.1)
for y in range(-12,13,3):box('Stern gallery vertical frame',(-160.5,y,10.8),(.7,.23,4.2),gray)
box('Stern gallery floor',(-161.1,0,8.6),(2,27,.35),gray,.1)
railing((-162,-13,8.8),(-162,13,8.8))
text('Transom name','ABRAHAM LINCOLN',(-161.1,0,14.6),1.8,white,(pi/2,0,-pi/2))
for s in [-1,1]:
    # Visible RHIBs with gunwales, console and davits.
    x=-92;y=s*26;z=10.3
    sphere('RHIB inflatable hull',(x,y,z),(4.7,1.6,.72),edge)
    box('RHIB seating well',(x,y,z+.6),(6.8,2,.25),dark,.3)
    box('RHIB console',(x+1,y,z+1.2),(1.5,1.3,1),light,.12)
    for xx in [x-4,x+4]:line('Boat davit',[(xx,s*22,9),(xx,s*22,14),(xx,s*27,14),(xx,s*27,12)],.16,gray)
# Approximate externally visible mounts; all are static display geometry.
def ciws(x,y,z):
    cyl('Phalanx base',(x,y,z+.6),1.45,1.2,gray)
    box('Phalanx lower mount',(x,y,z+1.8),(2.4,2,2),light,.25)
    cyl('Phalanx radar housing',(x,y,z+3.35),1.05,2.1,white)
    sphere('Phalanx radar cap',(x,y,z+4.4),(1.05,1.05,.55),white)
    for j in range(6):rod('Phalanx barrel',(x+.8,y+.19*cos(j*pi/3),z+1.7+.19*sin(j*pi/3)),(x+3.2,y+.19*cos(j*pi/3),z+1.7+.19*sin(j*pi/3)),.062,steel)
def launcher(x,y,z):
    cyl('Launcher pedestal',(x,y,z+.8),1.05,1.6,gray)
    o=box('Trainable missile launcher',(x,y,z+2.2),(3.8,3.2,2.1),light,.13);o.rotation_euler.y=-.22
    for yy in [-1,0,1]:
        for zz in [-.5,.5]:box('Launcher canister face',(x+1.91,y+yy,z+2.2+zz),(.08,.72,.72),dark,.03)
for i,(x,y,z,typ) in enumerate([(122,-24,14,'ciws'),(-147,32,16,'ciws'),(-145,-31,14,'launcher'),(54,44,16,'launcher')]):
    box('Weapons sponson platform',(x,y,z),(11,7,.65),gray,.25)
    railing((x-5,y-3,z+.4),(x-5,y+3,z+.4));railing((x-5,y+3,z+.4),(x+5,y+3,z+.4))
    (ciws if typ=='ciws' else launcher)(x,y,z+.3)
# Optical landing aid array at port deck edge.
box('Fresnel lens landing aid base',(-71,44.3,20.8),(4,1.5,1.3),edge,.1)
for i in range(7):box('Optical landing datum lamps',(-74+i,44.0,21.7),(.55,.23,.3),yellow if i==3 else white,.05)
# Exterior aerials folded outboard around the deck.
for x,y in [(-126,44),(-81,44),(-34,44),(21,44),(101,-26),(-122,-34)]:
    cyl('Deck-edge antenna pivot',(x,y,18.4),.45,.8,gray)
    s=1 if y>0 else -1
    rod('Outboard aerial',(x,y,18.6),(x-1,y+s*4,25),.075,light)
    rod('Aerial brace',(x+1,y,18),(x,y+s*2.5,22.5),.05,steel)
rails.finish()
print('BUILD: air wing',flush=True)
collection('07 | Air wing · editable static deck aircraft')
def aircraft(index,x,y,heading,kind='F18'):
    before=set(COL.objects)
    # All aircraft are made locally, then parented to a named placement root.
    # Forward along local +X; small geometry is deliberately less detailed than the ship.
    if kind=='F18':
        rings=[(-8.4,.7,.55),(-6,1.1,.7),(-2,1.15,.8),(2,.78,.7),(5,.52,.58),(8,.06,.08)]
        vs=[]
        for xx,w,h in rings:
            for j in range(16):vs.append((xx,w*cos(j*pi/8),1.9+h*sin(j*pi/8)))
        fs=[]
        for i in range(len(rings)-1):
            for j in range(16):fs.append((i*16+j,i*16+(j+1)%16,(i+1)*16+(j+1)%16,(i+1)*16+j))
        fs.extend([tuple(reversed(range(16))),tuple(range(80,96))])
        mesh('F/A-18 | shaped fuselage',vs,fs,jetmat,True)
        for s in [-1,1]:
            poly('F/A-18 | swept main wing',[(-5,s*.7),(-4.8,s*6.2),(-2.9,s*6.3),(1.8,s*1),(4,s*.6)],1.75,.15,jetmat,.06)
            poly('F/A-18 | horizontal stabilizer',[(-8.3,s*.6),(-8.5,s*3.2),(-6.9,s*3.5),(-4.9,s*.8)],1.95,.13,jetmat)
            vs=[(-7.9,s*.95,2.2),(-7.7,s*1.9,5),(-6.4,s*1.85,5.3),(-4.6,s*.95,2.2)]
            fin=mesh('F/A-18 | canted twin fin',vs,[(0,1,2,3)],jetmat);so=fin.modifiers.new('Fin thickness','SOLIDIFY');so.thickness=.1
            box('F/A-18 | air intake',(.4,s*.88,1.75),(2.3,.52,.67),edge,.16)
            cyl('F/A-18 | twin exhaust',(-8.4,s*.54,1.9),.42,.6,steel,(0,pi/2,0),16)
            cyl('F/A-18 | exhaust hollow',(-8.72,s*.54,1.9),.32,.02,dark,(0,pi/2,0),16)
            # Wing tip rail; no stores or weapons.
            rod('F/A-18 | wingtip rail',(-4.8,s*6.3,1.95),(-2.7,s*6.3,1.95),.085,light)
        sphere('F/A-18 | canopy',(3.1,0,2.65),(1.8,.56,.57),canopy)
        for xx,yy in [(4.8,0),(-2.6,-1.2),(-2.6,1.2)]:
            rod('Aircraft landing strut',(xx,yy,.45),(xx-.2,yy,1.6),.075,light)
            cyl('Aircraft tire',(xx,yy,.37),.36,.28,rubber,(pi/2,0,0),12)
        text('Aircraft modex',str(100+index),(2,-.45,2.69),.45,edge,(0,0,-pi/2))
    else:
        sphere('E-2 | fuselage',(0,0,2.3),(8.1,1.2,1.4),jetmat)
        poly('E-2 | main wing',[(-3,-11.5),(-1,-11.5),(1.9,-1),(1.9,1),(-1,11.5),(-3,11.5)],3.1,.24,jetmat,.08)
        poly('E-2 | tailplane',[(-8,-4),(-6.6,-4),(-5.6,4),(-8,4)],3,.17,jetmat)
        for sy in [-1,1]:
            sphere('E-2 | nacelle',(-.5,sy*3.3,2.5),(2.4,.65,.75),light)
            for j in range(4):
                a=j*pi/2;rod('E-2 | propeller blade',(2,sy*3.3-.15*cos(a),2.5-.15*sin(a)),(2,sy*3.3+2*cos(a),2.5+2*sin(a)),.105,black)
        for yy in [-3.5,-1.2,1.2,3.5]:box('E-2 | tail fin',(-7,yy,3.7),(1.8,.13,2.3),jetmat,.07)
        cyl('E-2 | rotodome pylon',(-2,0,4.35),.4,2,gray)
        sphere('E-2 | rotodome',(-2,0,5.45),(3.7,3.7,.42),light)
        sphere('E-2 | cockpit',(5.7,0,3),(1.1,1.04,.73),canopy)
        for xx,yy in [(5,0),(-1,-2.5),(-1,2.5)]:
            rod('Aircraft gear',(xx,yy,.4),(xx,yy,2),.09,light);cyl('Aircraft tire',(xx,yy,.4),.4,.32,rubber,(pi/2,0,0),12)
    objs=set(COL.objects)-before
    root=bpy.data.objects.new('%02d | %s | deck placement'%(index,kind),None);COL.objects.link(root)
    root.location=(x,y,20.88);root.rotation_euler.z=heading*pi/180
    for ob in objs:ob.parent=root
for i,(x,y,h) in enumerate([(118,-15,70),(98,-17,70),(78,-17,70),(39,-20,80),(18,-20,80),(-4,-23,85),(-84,-24,95),(-106,-25,95),(-128,-24,100),(-147,-17,65),(107,16,-75),(87,20,-75),(-99,35,-85),(-121,32,-70),(-74,34,-90)],1):aircraft(i,x,y,h)
aircraft(21,-141,13,-15,'E2')
collection('08 | Deck support equipment')
for i,(x,y) in enumerate([(-62,-12),(-55,-12),(-47,-12),(-36,-12),(69,-21),(-97,-18)]):
    m=yellow if i%2 else white
    box('Deck tractor',(x,y,21.5),(3.8,1.9,1.15),m,.16)
    box('Tractor operator station',(x-.7,y,22.1),(1.1,1.5,.4),dark,.07)
    for dx in [-1.3,1.3]:
        for dy in [-1,1]:cyl('Tractor tire',(x+dx,y+dy,21.25),.4,.3,rubber,(pi/2,0,0),12)
    rod('Tractor tow bar',(x+2,y,21.2),(x+4.4,y,21.0),.11,light)
box('Crash fire truck',(-67,-10,22),(5,2.4,2.2),yellow,.23)
box('Fire truck windshield',(-64.45,-10,22.4),(.07,1.9,.7),glass,.06)
for x in [-68.5,-65.5]:
    for y in [-11.3,-8.7]:cyl('Fire truck tire',(x,y,21.3),.53,.35,rubber,(pi/2,0,0),12)
collection('09 | Deck lights and beacons')
green=mat('Green navigation lens',(.03,.4,.18),.1,.3)
for material in [green,redpaint]:
    pass
lamps=Batch('Deck edge inset lamps',white)
for x in range(-157,156,8):
    for y in [-22,24]:
        if inside(x,y):lamps.cube((x,y,20.75),(.32,.21,.12))
lamps.finish()
sphere('Port navigation light',(-31, -13,36.6),(.18,.18,.18),redpaint)
sphere('Starboard navigation light',(-31,-31,36.6),(.18,.18,.18),green)
print('BUILD: studio and cameras',flush=True)
collection('90 | Presentation studio · hide for clean model')
floor=mat('Studio | midnight blue',(.025,.043,.060),.15,.55)
box('Studio ground',(0,0,-13.8),(20000,20000,.8),floor)
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
scene.world.color=(.2,.2,.2);scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.25,.32,.42,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.38
def area(name,loc,energy,size,color,target=(0,0,10)):
    data=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,data);COL.objects.link(o);o.location=loc
    data.energy=energy;data.shape='DISK';data.size=size;data.color=color;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Key | large warm softbox',(60,120,210),1900000,160,(1,.89,.75))
area('Fill | cool broad softbox',(-90,-140,130),1500000,150,(.70,.82,1))
area('Rim | bow edge',(180,-40,100),1050000,100,(.87,.94,1))
data=bpy.data.lights.new('Daylight','SUN');o=bpy.data.objects.new('Daylight',data);COL.objects.link(o);o.rotation_euler=(.4,-.6,-.3);data.energy=1.6;data.angle=.16
collection('91 | Cameras')
def camera(name,loc,target,scale):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);COL.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.lens=45;d.clip_end=3000
    return o
hero=camera('01 | Hero · port bow',(260,330,260),(0,0,12),390)
starboard=camera('02 | Starboard quarter',(-255,-355,208),(0,-1,15),385)
top=camera('03 | Flight deck plan',(0,0,480),(0,0,0),370)
detail=camera('04 | Island close-up',(-5, -130,95),(-44,-23,36),103)
scene.camera=hero
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.cycles.max_bounces=6;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=3
scene.render.resolution_x=2200;scene.render.resolution_y=1400;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
scene.render.image_settings.color_mode='RGB'
scene.render.filepath=os.path.join(OUT,'01_hero_port_bow.png')
scene['Model subject']='USS Abraham Lincoln (CVN-72), Nimitz-class aircraft carrier'
scene['Units']='1 Blender unit = 1 meter; +X bow, +Y port, Z=0 design waterline'
scene['Accuracy']='Public-reference exterior interpretation, mixed reference dates 2008 / 2024. Not survey-grade; no interior compartments.'
scene['Principal dimensions']='Flight deck length 333 m; deck width about 77 m; waterline beam 40.8 m; keel -11.3 m'
scene['Sources']='See ../references/SOURCES.md and packed text README_CVN72'
readme=bpy.data.texts.new('README_CVN72')
readme.write('USS ABRAHAM LINCOLN / CVN-72\nExterior study built in Blender 5.2\n\nMetric scale, +X bow, +Y port, waterline Z=0.\nCollections 01-09 are model; 90 is removable studio; 91 cameras.\nAll details are editable geometry and procedural materials; no external textures.\nExterior interpretation from US Navy public dimensions and DVIDS photos.\nDeck equipment, antennas, aircraft and underwater appendages are approximate.\nNo interior compartments. See references/SOURCES.md.\n')
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            ar.spaces.active.clip_end=3000;ar.spaces.active.region_3d.view_distance=390
            ar.spaces.active.region_3d.view_location=Vector((0,0,12))
            ar.spaces.active.region_3d.view_rotation=hero.rotation_euler.to_quaternion()
            ar.spaces.active.shading.type='MATERIAL'
# Start with the main hull selected, keeping the scene uncluttered in the Outliner.
bpy.ops.object.select_all(action='DESELECT');hull.select_set(True);bpy.context.view_layer.objects.active=hull
exec(compile(open(os.path.join(ROOT,'scripts','refine_model.py'),encoding='utf-8').read(),'refine_model.py','exec'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'USS_Abraham_Lincoln_CVN72.blend'))
stats={'objects':len(bpy.data.objects),'mesh_objects':sum(o.type=='MESH' for o in bpy.data.objects),'vertices':sum(len(m.vertices) for m in bpy.data.meshes),'faces':sum(len(m.polygons) for m in bpy.data.meshes),'blender':bpy.app.version_string}
with open(os.path.join(OUT,'model_stats.json'),'w') as f:json.dump(stats,f,indent=2)
print('SAVED',stats,flush=True)
if '--no-render' not in __import__('sys').argv:
    scene.render.resolution_percentage=65;scene.cycles.samples=20
    scene.render.filepath=os.path.join(OUT,'draft_hero.png');bpy.ops.render.render(write_still=True)
print('COMPLETE',flush=True)
