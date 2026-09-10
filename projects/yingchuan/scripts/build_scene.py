import bpy, bmesh, math, random, os, sys, json
from mathutils import Vector
from pathlib import Path
random.seed(184)
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
FPS=12
DURATION=152
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for d in bpy.data.materials: bpy.data.materials.remove(d)
S=bpy.context.scene
S.render.engine='BLENDER_EEVEE'
S.render.resolution_x=1280; S.render.resolution_y=720; S.render.resolution_percentage=75
S.render.fps=FPS; S.frame_start=1; S.frame_end=FPS*DURATION
S.eevee.taa_render_samples=4
S.render.image_settings.file_format='PNG'
S.render.film_transparent=False
S.world.color=(.035,.05,.095)
S.world.use_nodes=True
S.world.node_tree.nodes['Background'].inputs[0].default_value=(.055,.095,.19,1)
S.world.node_tree.nodes['Background'].inputs[1].default_value=.5
S.view_settings.view_transform='AgX'
S.render.image_settings.color_mode='RGB'
font=bpy.data.fonts.load('C:/Windows/Fonts/simhei.ttf')

def mat(name,c,emission=0,metal=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=.83; p.inputs['Metallic'].default_value=metal
 if emission: p.inputs['Emission Color'].default_value=(*c,1); p.inputs['Emission Strength'].default_value=emission
 return m
ground=mat('冷蓝 · 荒野',(.065,.105,.16)); roadmat=mat('干燥官道',(.19,.22,.25)); rock=mat('岩石',(.105,.16,.23))
wood=mat('焦木',(.08,.065,.065)); bark=mat('树干',(.085,.115,.14)); leaves=mat('夜林',(.035,.085,.095))
skin=mat('肤色',(.65,.41,.24)); black=mat('黑发与胡须',(.025,.024,.03)); steel=mat('铁甲',(.22,.3,.38),metal=.5)
silver=mat('兵刃',(.55,.68,.73),metal=.65); gold=mat('铜饰',(.7,.44,.12),metal=.5)
liu=mat('刘备 · 靛蓝',(.13,.25,.53)); guan=mat('关羽 · 青绿',(.06,.32,.2)); zhang=mat('张飞 · 赭红',(.47,.11,.08))
han=mat('汉军 · 青灰',(.18,.27,.32)); yellow=mat('黄巾',(.75,.53,.08)); tentmat=mat('残破军帐',(.24,.24,.21))
horseM=[mat('战马'+str(i),c) for i,c in enumerate([(.25,.13,.075),(.42,.13,.055),(.065,.07,.08),(.27,.25,.23)])]
orange=mat('外焰',(.95,.15,.008),4); amber=mat('内焰',(1,.58,.025),5); smoke=mat('烟',(.10,.10,.13))
white=mat('字幕',(.92,.94,.94),1); ice=mat('冷色标记',(.35,.65,.8),1); parchment=mat('军用地图',(.54,.42,.24)); ink=mat('地图墨迹',(.055,.05,.035))

def empty(name,loc=(0,0,0),parent=None):
 o=bpy.data.objects.new(name,None); S.collection.objects.link(o); o.location=loc; o.parent=parent; return o
def mesh(name,verts,faces,ma,parent=None):
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.data.materials.append(ma); o.parent=parent; return o
cache={}
def inst(name,me,loc,scale,parent):
 o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.parent=parent; o.location=loc; o.scale=scale; return o
def cube(name,loc,scale,ma,parent=None):
 k=('cube',ma.name)
 if k not in cache:
  me=bpy.data.meshes.new(name); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bm.to_mesh(me); bm.free(); me.materials.append(ma); cache[k]=me
 return inst(name,cache[k],loc,scale,parent)
def ico(name,loc,scale,ma,parent=None,sub=1):
 k=('ico',sub,ma.name)
 if k not in cache:
  me=bpy.data.meshes.new(name); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); bm.to_mesh(me); bm.free(); me.materials.append(ma); cache[k]=me
 return inst(name,cache[k],loc,scale,parent)
def cone(name,loc,r1,r2,depth,ma,parent=None,n=7):
 k=('cone',n,round(r2/r1,5),ma.name)
 if k not in cache:
  me=bpy.data.meshes.new(name); v=[(math.cos(i*2*math.pi/n)*r,math.sin(i*2*math.pi/n)*r,z) for r,z in [(1,-.5),(r2/r1,.5)] for i in range(n)]
  f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; me.from_pydata(v,[],f); me.materials.append(ma); cache[k]=me
 return inst(name,cache[k],loc,(r1,r1,depth),parent)
def bar(name,a,b,r,ma,parent=None):
 a,b=Vector(a),Vector(b); o=cone(name,(a+b)/2,r,r,(b-a).length,ma,parent,n=6); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o
def txt(name,body,loc,size,ma,parent=None):
 cu=bpy.data.curves.new(name,'FONT'); cu.body=body; cu.font=font; cu.align_x='CENTER'; cu.size=size; cu.extrude=0
 o=bpy.data.objects.new(name,cu); S.collection.objects.link(o); o.parent=parent; o.location=loc; o.data.materials.append(ma); return o
def key(o,t,loc=None,rot=None,scale=None):
 f=round(t*FPS)+1
 if loc is not None: o.location=loc; o.keyframe_insert('location',frame=f)
 if rot is not None: o.rotation_euler=rot; o.keyframe_insert('rotation_euler',frame=f)
 if scale is not None: o.scale=scale; o.keyframe_insert('scale',frame=f)
def linear(o):
 if o.animation_data and o.animation_data.action:
  for slot in o.animation_data.action.slots:
   for layer in o.animation_data.action.layers:
    for strip in layer.strips:
     bag=strip.channelbag(slot)
     if bag:
      for fc in bag.fcurves:
       for k in fc.keyframe_points: k.interpolation='LINEAR'
def show(o,a,b):
 base=o.scale.copy()
 for t,s in [(0,0),(max(0,a-1/FPS),0),(a,1),(b-1/FPS,1),(b,0)]: key(o,t,scale=base*s)
def h(y): return 3.4*math.exp(-((y+3)/15)**2)
def rx(y): return 2.5*math.sin(y*.035)
def pos(y,x=0): return (rx(y)+x,y,h(y))

# Terrain and a continuous dusty road, from mountain pass into the encampment.
print('Building terrain',flush=True)
vs=[]; fs=[]; nx=50; ny=70
for j in range(ny+1):
 y=-130+j*4
 for i in range(nx+1):
  x=-100+i*4; z=h(y)+.17*math.sin(x*.35)*math.cos(y*.22)
  vs.append((x,y,z-.12))
for j in range(ny):
 for i in range(nx):
  a=j*(nx+1)+i; fs.append((a,a+1,a+nx+2,a+nx+1))
mesh('起伏山地',vs,fs,ground)
vs=[]
for y in range(-130,141,2):
 for x in [-3.8,3.8]: vs.append((rx(y)+x,y,h(y)+.015))
mesh('蜿蜒官道',vs,[(i,i+1,i+3,i+2) for i in range(0,len(vs)-2,2)],roadmat)
for i in range(70):
 x=random.choice([-1,1])*random.uniform(34,120); y=random.uniform(-130,155)
 ico('远山', (x,y,-3), (random.uniform(12,28),random.uniform(14,32),random.uniform(10,27)),rock)
for i in range(200):
 x=random.uniform(-72,72); y=random.uniform(-112,115)
 if abs(x-rx(y))<6 or (-23<x<23 and 12<y<58): continue
 z=h(y); ht=random.uniform(3,7)
 cone('树干',(x,y,z+ht*.3),.22,.15,ht*.6,bark)
 for k in range(2): cone('树林冠层',(x,y,z+ht*(.57+k*.23)),ht*.31,0,ht*.64,leaves)
for i in range(90):
 y=random.uniform(-85,65); x=rx(y)+random.choice([-1,1])*random.uniform(4,12)
 ico('路边碎石',(x,y,h(y)),(.35,.45,.25),rock)
 for j in range(2): bar('枯草',(x,y,h(y)),(x+random.uniform(-.25,.25),y+.2,h(y)+.45),.018,leaves)

bpy.ops.object.camera_add(); cam=bpy.context.object; cam.name='主摄影机 · 18镜头剪辑'; cam.data.lens=42; cam.data.clip_end=600; cam.data.clip_start=.05; S.camera=cam
cam.data.sensor_width=36
def billboard(o):
 c=o.constraints.new('COPY_ROTATION'); c.target=cam

def fire(x,y,size=1):
 root=empty('跳动火焰',(x,y,h(y)))
 for i in range(4):
  xx=random.uniform(-.6,.6)*size; yy=random.uniform(-.6,.6)*size
  o=cone('橙焰',(xx,yy,size*.8),size*.55,0,size*1.9,orange,root,5)
  p=cone('金色火芯',(xx,yy-.07,size*.5),size*.26,0,size*1.2,amber,root,5)
  oscale=o.scale.copy(); pscale=p.scale.copy()
  for j in range(9):
   t=j*.19; sc=Vector((random.uniform(.8,1.15),random.uniform(.8,1.15),random.uniform(.75,1.3))); key(o,t,scale=Vector((sc[k]*oscale[k] for k in range(3)))); key(p,t,scale=Vector((sc[k]*pscale[k] for k in range(3))))
  for ob in [o,p]:
   linear(ob)
   for fc in ob.animation_data.action.layers[0].strips[0].channelbag(ob.animation_data.action.slots[0]).fcurves: fc.modifiers.new('CYCLES')
 for k in range(3):
  o=ico('随风烟团',(x+k*.65,y,h(y)+size*(2.5+k*1.2)),(size*(.7+k*.3),size*.7,size*.8),smoke)
  key(o,0,loc=o.location.copy()); key(o,152,loc=o.location+Vector((4,0,2)))
 return root

# Burnt camp: intact remnants, charcoal frames, carts, stakes and scattered weapons.
print('Building camp',flush=True)
for i in range(25):
 x=random.choice([-1,1])*random.uniform(7,24); y=random.uniform(15,65); z=h(y)
 if abs(x)<10 and 31<y<44: continue
 for yy in [-1.7,1.7]:
  bar('烧毁军帐梁',(x-1.5,y+yy,z),(x,y+yy,z+2.4),.08,wood); bar('烧毁军帐梁',(x+1.5,y+yy,z),(x,y+yy,z+2.4),.08,wood)
 bar('帐篷脊梁',(x,y-1.7,z+2.4),(x,y+1.7,z+2.4),.08,wood)
 if i%3==0: mesh('残存帐布',[(x-1.5,y-1.7,z),(x,y-1.7,z+2.4),(x,y+1.7,z+2.4),(x-1.5,y+1.7,z)],[(0,1,2,3)],tentmat)
 if i%2==0: fire(x,y,random.uniform(.7,1.5))
for i in range(30):
 x=random.uniform(-21,21); y=random.uniform(14,62); z=h(y)
 bar('折断长矛',(x,y,z+.08),(x+1.5,y+.7,z+.12),.035,wood)
 if i%3==0: cube('散落辎重',(x,y,z+.3),(.65,.65,.6),wood)
for x,y in [(-5,24),(8,46),(-14,39)]:
 z=h(y); cube('烧黑粮车',(x,y,z+.8),(2,3,.4),wood)
 for xx in [-1.1,1.1]:
  for yy in [-.9,.9]:
   o=cone('车轮',(x+xx,y+yy,z+.65),.62,.62,.14,wood,n=10); o.rotation_euler[1]=math.pi/2
 for j in range(4): cube('车载焦木',(x,y-1+j*.65,z+1.2),(1.7,.4,.4),wood)
for i in range(15):
 x=-25+i*3.5; y=61; bar('营寨木桩',(x,y,0),(x+.5,y,2),.1,wood)

def flag(x,y,ma,label,fallen=False):
 r=empty('军旗', (x,y,h(y)))
 bar('旗杆',(0,0,0),(0,0,3.3),.045,wood,r)
 o=mesh('旗面',[(0,0,3.2),(1.4,.1,3.1),(1.35,.15,2.25),(0,0,2.35)],[(0,1,2,3)],ma,r)
 if label:
  q=txt('旗号',label,(.66,-.025,2.55),.5,white,r); q.rotation_euler=(math.pi/2,0,0)
 if fallen: r.rotation_euler=(0,math.pi/2,0)
 return r
flag(-6,19,yellow,'黄',True); flag(-7,36,han,'汉'); flag(7,41,han,'汉'); flag(-16,56,yellow,'',True)

def person(name,color,parent=None,mounted=False,weapon='spear',label=True):
 root=empty(name,(0,0,0),parent)
 cone(name+'衣裙',(0,0,.62),.37,.28,.64,color,root)
 cube(name+'躯干',(0,0,1.18),(.64,.4,.75),color,root)
 cube(name+'胸甲',(0,.23,1.22),(.48,.09,.5),steel,root)
 cube(name+'腰带',(0,0,.85),(.68,.45,.12),gold,root)
 for z in [1.07,1.22,1.36]:
  for x in [-.15,0,.15]: cube('甲片',(x,.285,z),(.105,.02,.095),silver,root)
 ico(name+'头',(0,0,1.86),(.28,.26,.32),skin,root,2)
 ico('发冠',(0,-.025,2.04),(.285,.265,.18),black,root)
 cone('束发',(0,-.03,2.24),.1,.07,.22,black,root)
 for x in [-.11,.11]: ico('眼',(x,.244,1.91),(.028,.015,.025),black,root)
 ico('鼻',(0,.26,1.84),(.055,.07,.065),skin,root)
 if name in ['关羽','张飞','皇甫嵩','朱儁']:
  dep=.57 if name=='关羽' else .28
  o=cone('胡须',(0,.18,1.64-dep*.22),.02,.21,dep,black,root); o.rotation_euler[0]=-.14
 if name in ['刘备','关羽','张飞','皇甫嵩','朱儁']:
  mesh('披风',[(-.33,-.22,1.48),(.33,-.22,1.48),(.47,-.56,.42),(-.47,-.56,.42)],[(0,1,2,3)],color,root)
 legs=[]; arms=[]
 for side in [-1,1]:
  leg=empty('腿关节',(side*.22,0,.72),root)
  if mounted:
   bar('大腿',(0,0,0),(side*.24,.25,-.30),.12,color,leg); bar('小腿',(side*.24,.25,-.30),(side*.24,.16,-.82),.095,steel,leg); cube('靴',(side*.24,.26,-.86),(.20,.38,.17),black,leg)
  else:
   bar('腿',(0,0,0),(0,0,-.58),.115,color,leg); cube('靴',(0,.09,-.64),(.23,.4,.18),black,leg)
  legs.append(leg)
  arm=empty('手臂关节',(side*.4,0,1.5),root)
  ico('肩甲',(0,0,0),(.20,.25,.17),steel,arm)
  bar('上臂',(0,0,-.05),(side*.08,.10,-.34),.10,color,arm)
  bar('前臂',(side*.08,.1,-.34),(side*.06,.36,-.37),.085,color,arm)
  ico('手',(side*.06,.36,-.37),(.10,.10,.10),skin,arm); arms.append(arm)
 if weapon:
  bar('武器柄',(.58,.23,.2),(.58,.23,2.9),.038,wood,root)
  if weapon=='blade':
   mesh('青龙偃月刀',[(.58,.23,2.5),(.58,.23,3.35),(.98,.23,3.04),(1.04,.23,2.72),(.78,.23,2.65)],[(0,1,2,3,4)],silver,root)
  else:
   cone('矛尖',(.58,.23,3.05),.105,0,.46,silver,root,n=4)
   if weapon=='snake': bar('蛇矛折锋',(.58,.23,2.85),(.7,.23,3.18),.045,silver,root)
 if label:
  t=txt('人物标签 · '+name,name,(0,0,2.48),.23,white,root); billboard(t)
 return {'root':root,'legs':legs,'arms':arms}

def rider(name,color,idx=0,label=True):
 r=empty(name+'骑兵组'); horse=empty('战马',(0,0,0),r)
 ma=horseM[idx%4]
 ico('马身',(0,0,1.4),(.48,1.0,.58),ma,horse,2)
 o=ico('马颈',(0,.76,1.92),(.33,.40,.73),ma,horse,1); o.rotation_euler[0]=-.32
 ico('马头',(0,1.05,2.35),(.28,.49,.31),ma,horse,2)
 ico('马鼻',(0,1.39,2.22),(.24,.29,.22),ma,horse)
 for side in [-1,1]:
  cone('马耳',(side*.17,.87,2.7),.11,.025,.32,ma,horse,5)
  ico('马眼',(side*.263,1.16,2.42),(.035,.045,.04),black,horse)
 bar('鬃毛',(0,.42,2.13),(0,.70,2.6),.15,black,horse)
 bar('马尾',(0,-.9,1.6),(0,-1.39,.95),.11,black,horse)
 cube('鞍毯',(0,-.14,1.85),(.88,.86,.15),color,horse)
 cube('马鞍',(0,-.12,1.97),(.62,.55,.15),wood,horse)
 for side in [-1,1]:
  bar('缰绳',(side*.26,1.3,2.3),(side*.24,-.04,2.44),.018,wood,horse)
 legs=[]
 for side in [-1,1]:
  for fore in [-1,1]:
   p=empty('马腿关节',(side*.32,fore*.66,1.30),horse)
   bar('马腿',(0,0,0),(0,.07,-1.05),.095,ma,p); cube('马蹄',(0,.12,-1.14),(.22,.32,.20),black,p); legs.append(p)
 p=person(name,color,horse,True,'blade' if name=='关羽' else 'snake' if name=='张飞' else 'spear',label)
 p['root'].location=(0,-.17,1.84)
 return {'root':r,'horse':horse,'legs':legs,'person':p}

heroes=[rider('刘备',liu,0),rider('关羽',guan,1),rider('张飞',zhang,2)]
print('Building and animating riders',flush=True)
troops=[rider('汉军骑兵',han,i%4,False) for i in range(15)]
allr=heroes+troops
path=[(0,-98),(12,-76),(19,-54),(25,-39),(32,-24),(39,-10),(46,-1),(47,0),(75,0),(83,24),(88,29),(140,29),(143,34),(152,77)]
for i,r in enumerate(allr):
 dx=[0,1.9,-1.9][i] if i<3 else ((i-3)%3-1)*1.8
 lag=0 if i==0 else 2 if i<3 else 5+((i-3)//3)*3.0
 for t,y in path: key(r['root'],t,loc=pos(y-lag,dx))
 # Pause naturally for the high-ground reveal and briefing, gallop in transit.
 for f in range(1,S.frame_end+1,3):
  t=(f-1)/FPS; moving=t<46 or 75<t<88 or t>140
  amp=.62 if moving else .025; phase=t*13+i*.85
  for j,l in enumerate(r['legs']):
   l.rotation_euler[0]=amp*math.sin(phase+(0 if j in [0,3] else math.pi)); l.keyframe_insert('rotation_euler',frame=f)
  r['horse'].location.z=.07+.065*math.sin(phase*2) if moving else 0; r['horse'].keyframe_insert('location',frame=f)
 for ob in [r['root'],r['horse']]+r['legs']: linear(ob)
 # Dismount visible riders while retaining the horses.
 if i<3:
  show(r['person']['root'],0,87)
  key(r['person']['root'],139,scale=(0,0,0)); key(r['person']['root'],141,scale=(1,1,1))

# Hand torches attached to the rear riders.
for i in [3,6,9,12,15]:
 r=allr[i]['root']; bar('行军火把',(-.6,0,2),(-.6,0,3.2),.045,wood,r)
 cone('火把焰',(-.6,0,3.48),.15,0,.62,orange,r)

dustmat=mat('马蹄扬尘',(.18,.18,.19))
for i,r in enumerate(allr[:6]):
 dr=empty('扬尘组',parent=r['root'])
 for t,sc in [(0,1),(46,1),(47,0),(74.9,0),(75,1),(87,1),(88,0),(140,0),(141,1),(152,1)]: key(dr,t,scale=(sc,sc,sc))
 for j in range(3):
  d=ico('飞散尘土',(random.uniform(-.45,.45),-1.5-j*.6,.22),(.28,.48,.16),dustmat,dr)
  base=d.scale.copy()
  for k in range(5): key(d,k*.25,scale=base*(.65+.5*math.sin(k*2+j+i)**2))
  linear(d)
  for fc in d.animation_data.action.layers[0].strips[0].channelbag(d.animation_data.action.slots[0]).fcurves: fc.modifiers.new('CYCLES')

feet=[]
for i,(name,col) in enumerate([('刘备',liu),('关羽',guan),('张飞',zhang)]):
 p=person(name,col,weapon='blade' if i==1 else 'snake' if i==2 else None); feet.append(p)
 dx=[0,1.6,-1.6][i]
 show(p['root'],86.5,141)
 for t,loc in [(86.5,(rx(29)+dx,29,1.45)),(88,(dx,30,.05)),(93,(dx,34,.05)),(137,(dx,34,.05)),(140,(rx(29)+dx,29,.05)),(141,(rx(29)+dx,29,1.8))]: key(p['root'],t,loc=loc)
 for t in [88,89,90,91,92,93,138,139,140]:
  for j,l in enumerate(p['legs']): key(l,t,rot=((.32 if int(t+j)%2 else -.32),0,0))
 for arm,sign in zip(p['arms'],[-1,1]):
  for t,rot in [(90,(0,0,0)),(94,(-.65,sign*.55,0)),(100,(-.65,sign*.55,0)),(102,(0,0,0)),(130,(0,0,0)),(132,(-.65,sign*.55,0)),(134,(0,0,0))]: key(arm,t,rot=rot)
 linear(p['root'])
# Zhang Fei's pointing arm while riding.
for t,rot in [(19,(0,0,0)),(21,(-1.15,-.35,0)),(24,(-1.15,-.35,0)),(25,(0,0,0))]: key(heroes[2]['person']['arms'][0],t,rot=rot)
generals=[]
for name,x,col in [('皇甫嵩',-1.4,zhang),('朱儁',1.5,liu)]:
 p=person(name,col,weapon=None); p['root'].location=(x,38,.03); p['root'].rotation_euler[2]=math.pi; generals.append(p)
for t,rot in [(101,(0,0,0)),(108,(-.95,0,0)),(119,(-1.15,0,0)),(121,(0,0,0)),(126,(-.6,-.4,0)),(131,(0,0,0))]: key(generals[0]['arms'][1],t,rot=rot)

# War table, readable north-south map and a moving pointer.
cube('军情桌',(0,36.45,.97),(3.5,2.2,.15),wood)
for x in [-1.5,1.5]:
 for y in [35.55,37.35]: bar('桌脚',(x,y,0),(x,y,.95),.08,wood)
cube('铺开的地图',(0,36.45,1.061),(3.2,1.9,.018),parchment)
for body,loc,size in [('颍川',(-.7,35.97,1.075),.25),('广宗',(.62,36.99,1.075),.25),('北 ↑',(1.1,36.35,1.075),.15)]: txt('地图 '+body,body,loc,size,ink)
bar('地图路线',(-.65,36.25,1.09),(.62,36.85,1.09),.018,ink)
pointer=bar('皇甫嵩指图木签',(-.5,35.65,1.17),(-.65,36.21,1.13),.04,skin)
show(pointer,109,120)
key(pointer,113,loc=pointer.location.copy()); key(pointer,119,loc=pointer.location+Vector((1.2,.6,0)))
fire(-4.5,37,1)

# Background soldiers: pursuit, fire fighting, messengers and wounded pair.
for i in range(12):
 p=person('黄巾溃兵' if i<3 else '汉军',yellow if i<3 else han,weapon='spear',label=False)
 x=-13+i*2.4; y=48+(i%3)*4
 for t in [0,58,68,152]: key(p['root'],t,loc=(x+(t-58)*.13,y+(t-58)*.21,0))
 for t in range(0,153):
  for j,l in enumerate(p['legs']): key(l,t,rot=(.38*math.sin(t*4+j*math.pi+i),0,0))
 linear(p['root'])
for i in range(2):
 p=person('伤兵' if i==0 else '搀扶伤兵的汉军',han,weapon=None,label=False)
 p['root'].rotation_euler[0]=.25 if i==0 else 0
 key(p['root'],75,loc=(5+i*.7,26,0)); key(p['root'],88,loc=(5+i*.7,19,0))

# A startled bird crosses the long-lens shot.
bird=empty('惊鸟')
ico('鸟身',(0,0,0),(.12,.32,.13),black,bird)
for side in [-1,1]:
 w=mesh('鸟翼',[(0,0,0),(side*.8,-.05,0),(side*.35,-.25,0)],[(0,1,2)],black,bird)
 for t in [7,8,9,10,11,12]: key(w,t,rot=(0,side*.8*math.sin(t*5),0))
key(bird,7,loc=(-11,12,9)); key(bird,12,loc=(14,17,12))

# Moon and fire lighting.
ld=bpy.data.lights.new('冷月光','SUN'); lo=bpy.data.objects.new('冷月光',ld); S.collection.objects.link(lo); lo.rotation_euler=(.5,-.6,-.5); ld.energy=2.0; ld.color=(.40,.58,1)
ld=bpy.data.lights.new('月色柔光','AREA'); lo=bpy.data.objects.new('月色柔光',ld); S.collection.objects.link(lo); lo.location=(0,-10,40); ld.energy=2600; ld.shape='DISK'; ld.size=50; ld.color=(.48,.64,1)
for x,y,power in [(-5,37,1700),(10,29,2200),(-15,50,2500),(12,58,2200)]:
 ld=bpy.data.lights.new('战火照明','POINT'); lo=bpy.data.objects.new('战火照明',ld); S.collection.objects.link(lo); lo.location=(x,y,4); ld.energy=power; ld.color=(1,.22,.045); ld.shadow_soft_size=4
ico('月亮',(-43,110,65),(3,3,3),mat('月白',(.5,.7,1),2),sub=2)
cloudmat=mat('被战火染红的低云',(.19,.055,.032),.3)
for i in range(4):
 o=ico('远方暗红云层',(-20+i*14,87+i*3,14+i%2*3),(15,5,1.5),cloudmat,sub=2)
 key(o,0,loc=o.location.copy()); key(o,152,loc=o.location+Vector((4,0,0)))

# Continuous camera animation with held last frames at each edit.
print('Building cameras and captions',flush=True)
shots=[]
def shot(n,title,a,b,c1,c2,t1,t2=None):
 if t2 is None: t2=t1
 prev=None
 for t,cp,tp in [(a,c1,t1),(b-1/FPS,c2,t2)]:
  rot=(Vector(tp)-Vector(cp)).to_track_quat('-Z','Y').to_euler()
  if prev is not None: rot.make_compatible(prev)
  prev=rot.copy(); key(cam,t,loc=cp,rot=rot)
 S.timeline_markers.new(f'{n:02} | {title}',frame=round(a*FPS)+1)
 shots.append(dict(number=n,title=title,start=a,end=b))
shot(1,'夜色中的颍川',0,7,(38,-125,58),(29,-99,49),(0,25,3),(0,34,3))
shot(2,'火光映亮天空',7,12,(0,-23,6),(0,-17,6),(0,48,8),(0,48,8))
shot(3,'刘关张赶路',12,19,(10,-68,2.6),(10,-46,2.6),(0,-75,1.8),(0,-53,1.8))
shot(4,'张飞发现异常',19,25,(-6,-49,4.3),(-6,-34,4.6),(-4,-56,3.1),(-4,-41,3.3))
shot(5,'刘备判断方向',25,32,(0,-32,4.5),(3,-17,5.3),(-2,-39,3.7),(-1.8,-24,4.6))
shot(6,'三人加速',32,39,(0,-17,5.6),(0,5,10),(-1,-24,4.5),(0,-10,5))
shot(7,'越过山坡',39,47,(-7,-2,4.1),(-7,-2,4.1),(-.4,-5,4.8))
shot(8,'第一次看到战场',47,58,(0,-9,7),(0,-13,19),(0,12,5),(0,35,1))
shot(9,'溃兵逃散',58,61.5,(-8,42,2.5),(-6,44,2.6),(-12,49,1),(-11,50,1))
shot(9,'黄旗落地',61.5,64,(0,15,2.8),(-1,16,2.2),(-4.5,19,.6))
shot(9,'扑灭余火',64,68,(13,37,3.2),(12,39,3.2),(8,48,1.5))
shot(10,'三人的反应',68,75,(-5,8.5,7.4),(4,8.5,7.4),(0,-1,6.3),(0,0,6.3))
shot(11,'进入汉军营地',75,83,(14,16,19),(7,30,5),(0,0,4),(0,22,2))
shot(12,'认出两位将军',83,90,(1,27,4),(1,31,2.8),(0,38,1.6))
shot(13,'刘备上前见礼',90,100,(-5.5,30,3.6),(-5.5,32,3.1),(0,36,1.4))
shot(14,'皇甫嵩说明局势',100,113,(-4.3,32.8,3.1),(-3.7,33.7,2.9),(-1.4,38,1.7),(-.8,37.4,1.65))
shot(15,'地图特写',113,120,(0,36.45,5.9),(0,36.45,5.2),(0,36.45,1))
shot(16,'命令连夜返回',120,133,(6.3,35.7,3.3),(6.7,34.6,3.1),(0,36,1.7),(0,35.1,1.7))
shot(17,'刘备立即领命',133,140,(0,39,2.8),(-2.6,38.5,2.8),(0,34,1.75),(-.2,34,1.75))
shot(18,'离开颍川',140,152,(8,23,5),(23,25,36),(0,31,2),(0,64,2))
linear(cam)

# Name tags appear only in the shots where they help identify the subject.
tag_roles={3:['刘备','关羽','张飞'],4:['张飞'],5:['刘备'],6:['刘备','关羽','张飞'],10:['刘备','关羽','张飞'],12:['皇甫嵩','朱儁'],13:['刘备','皇甫嵩','朱儁'],14:['皇甫嵩'],16:['刘备','皇甫嵩'],17:['刘备','关羽','张飞']}
for ob in bpy.data.objects:
 if ob.name.startswith('人物标签'):
  for sh in shots:
   ob.hide_render=ob.data.body not in tag_roles.get(sh['number'],[]); ob.keyframe_insert('hide_render',frame=round(sh['start']*FPS)+1)

# Camera-space overlays live in the .blend as editable Chinese text.
# At a fixed 42 mm lens, camera-space horizontal field is 0.857 units at z=-1.
def overlay(body,a,b,y,size=.024,ma=white):
 root=empty('字幕片段 '+body[:12],parent=cam)
 o=txt('字幕正文',body,(0,y,-1),size,ma,root)
 show(root,a,b)
 return root
overlay('颍 川 · 战 后',0,7,.13,.056)
overlay('东汉中平元年  /  初秋深夜',0,7,.085,.019,ice)
overlay('场景一  ·  颍川战场外围',7,152,.217,.014,ice)
subs=[(0,7,'【夜风掠过树林 · 远处战鼓低鸣】'),(7,10,'【远处喊杀声骤然响起】'),(10,12,'张飞：大哥！'),(12,19,'【密集马蹄声 · 兵器与铠甲碰撞】'),(19,25,'张飞：大哥！前面好像还在打！'),(25,29,'【喊杀声越来越清楚】'),(29,30.5,'刘备：就在前面。'),(30.5,32,'刘备：加快速度！'),(32,35,'张飞：驾！'),(35,39,'【马蹄声骤然加快 · 鼓点加速】'),(39,47,'【战马掠过 · 尘土扑面】'),(47,58,'【鼓点渐弱 · 余火噼啪 · 远处零星厮杀】'),(58,64,'【逃兵踉跄 · 追兵脚步声】'),(64,66,'汉军士兵：这里已经清了！'),(66,68,'汉军士兵：别追太远！'),(68,72,'张飞：我们还是来晚了一步。'),(72,75,'刘备：先下去。'),(75,83,'【缓慢马蹄声 · 伤兵低吟 · 木炭爆裂】'),(83,87,'【传令兵往来 · 军营嘈杂声】'),(87,90,'汉军士兵：来者何人？'),(90,94,'刘备：涿郡刘备，见过两位将军。'),(94,97,'刘备：奉卢植将军之命，前来协助颍川作战。'),(97,100,'刘备：看来黄巾军，已被两位将军击败了。'),(100,106,'皇甫嵩：这里虽然赢了，但事情还没有结束。'),(106,113,'皇甫嵩：张梁、张宝这一败，已没有多少退路了。'),(113,120,'皇甫嵩：他们最可能去广宗，投靠张角。'),(120,124,'皇甫嵩：玄德，你不要在这里停留。'),(124,130,'皇甫嵩：现在就带人连夜返回广宗，协助卢植。'),(130,133,'刘备：是。'),(133,135,'刘备：云长，翼德。'),(135,137,'刘备：让大家准备一下，马上出发。'),(137,138.5,'张飞：又走？'),(138.5,140,'张飞：行！走！'),(140,144,'刘备等人赶到颍川时，战斗已经结束。'),(144,148,'得到皇甫嵩提醒，三人连夜返回广宗。'),(148,152,'【马蹄声延续】  下一场 · 清晨官道，卢植囚车')]
for a,b,body in subs: overlay(body,a,b,-.204,.021,ice if body.startswith('【') else white)

# Batch static parts sharing a parent and material to keep animation evaluation fast.
# Moving joints, cameras, label objects and all keyed objects remain individually editable.
print('Batching static geometry',flush=True)
groups={}
for ob in list(bpy.data.objects):
 if ob.type=='MESH' and not ob.animation_data and not ob.constraints and not ob.children and len(ob.data.materials)==1:
  groups.setdefault((ob.parent,ob.data.materials[0]),[]).append(ob)
for (parent,ma),obs in groups.items():
 if len(obs)<2: continue
 verts=[]; faces=[]
 for ob in obs:
  offset=len(verts); transform=ob.matrix_basis
  verts.extend([transform@v.co for v in ob.data.vertices]); faces.extend([tuple(offset+i for i in p.vertices) for p in ob.data.polygons])
 merged=mesh((parent.name if parent else '环境')+' · '+ma.name,verts,faces,ma,parent)
 for ob in obs: bpy.data.objects.remove(ob,do_unlink=True)

# Emissive flames and local orange lighting; no audio, all cues are captions.
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA'; area.spaces.active.overlay.show_overlays=False
S.frame_set(1)
S.render.filepath=str(OUT/'frames'/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Yingchuan_Night.blend'))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Yingchuan_Night.blend'))
(OUT/'shot_manifest.json').write_text(json.dumps({'fps':FPS,'duration':DURATION,'shots':shots,'subtitles':subs},ensure_ascii=False,indent=2),encoding='utf8')
print('BUILD_COMPLETE',len(bpy.data.objects),'objects',flush=True)
if '--preview' in sys.argv:
 for t in [3,9,16,22,28,35,43,49,54,59,62,65,71,79,86,92,104,116,126,136,148]:
  S.frame_set(round(t*FPS)+1); S.render.filepath=str(OUT/'previews'/f'{t:03}.png'); bpy.ops.render.render(write_still=True)
if '--render' in sys.argv:
 S.render.filepath=str(OUT/'frames'/'frame_'); bpy.ops.render.render(animation=True)
