"""Build a 120 s high-intensity, 60 fps alternate cut from Nine_Skies_Cinema.blend."""
import bpy, random, math, numpy as np
from math import sin,cos,pi,tau
from mathutils import Matrix, Vector as V, Euler
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'output'/'cinema'
assert bpy.data.filepath.endswith('Nine_Skies_Cinema.blend')
s=bpy.context.scene
s.frame_set(1)
rig=s.camera.parent
rng=random.Random(802)
R=rng.uniform
def ease(t,a,b):
    v=min(1,max(0,(t-a)/(b-a)))
    return v*v*(3-2*v)
def pulse(t,a,b,c,d):return ease(t,a,b)-ease(t,c,d)
def rot(a,k):return Matrix.Rotation(a,3,k)
def lam(x):return V(x)
def layer(n):
    global col
    col=bpy.data.collections.new(n);s.collection.children.link(col)
def obj(name,mesh,p,size=1,rotation=None):
    o=bpy.data.objects.new(name,mesh);col.objects.link(o)
    o.location=p;o.scale=(size,)*3
    if rotation is not None:o.rotation_euler=rotation.to_euler()
    return o
def find(prefix):return next(o for o in s.objects if o.name.startswith(prefix))
def curves(o):
    a=o.animation_data
    return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
fc={(f.data_path,f.array_index):f for f in curves(rig)}
def sample(k,t):return [fc[k,i].evaluate(t*60+1) for i in range(3)]
# Preserve the character beats and compress long approaches to an immediate launch.
stops=np.array([(0,0),(.8,4.2),(3,11.7),(8,24),(13,38),(16,46),(22,61),
 (51,61.18),(55,68),(61.4,76.7),(64.7,80),(70,87),
 (96,87.18),(101,94.6),(106,102),(110,108.1),(114,112),(118,116),(120,120)])
clock=np.interp(np.arange(7200)/60,stops[:,0],stops[:,1])
filt=np.hanning(55);filt/=filt.sum()
clock=np.convolve(np.pad(clock,27,mode='edge'),filt,'valid')
def original(t,i):
    src=clock[i]
    p=V(sample('location',src))
    if t>119.15:src=min(src,119.16)
    pitch,bank,yaw=sample('rotation_euler',src)
    bank*=-3.45
    if t<22:
        bank+=tau*ease(t,11.65,14.55)
        bank+=.94*pulse(t,4.4,5.8,6.12,7.38)
        bank-=.93*pulse(t,7.52,8.76,9.1,10.54)
        # Drop close to the water. The blade still clears it when the rider rolls.
        p.z-=2.93*pulse(t,11,13.1,15.2,16.49)
    if 51<=t<70:
        bank-=tau*ease(t,54.7,57.87)
        bank+=1.17*pulse(t,65.34,66.93,67.28,69.39)
    if t>=96:
        bank+=tau*ease(t,98.1,100.87)
        bank-=tau*ease(t,105.45,108.75)
    return p,Euler((pitch,bank,yaw),'ZXY').to_matrix()
def cubic(t,a,b,p,q,v,w):
    h=b-a;u=(t-a)/h
    return V(p)*(1-u)**2*(1+2*u)+V(q)*u*u*(3-2*u)+V(v)*h*u*(1-u)**2-V(w)*h*u*u*(1-u)
def segment(t,knots):
    for (a,p,v),(b,q,w) in zip(knots,knots[1:]):
        if t<=b:return cubic(t,a,b,p,q,v,w)
    raise ValueError(t)
def tangent(fn,t,bank):
    p=fn(t);d=(fn(t+.002)-fn(t-.002)).normalized()
    u=d.cross(V((0,0,1))).normalized()
    return p,Matrix([u,d,u.cross(d)]).transposed()@rot(bank,'Y')
def first(t):
    # Explicit loop: local forward completes one pitch revolution, with
    # lateral separation between entry and exit. No Euler pole discontinuity.
    if t<25:
        fn=lambda x:cubic(x,22,25,(0,0,58),(0,180,8),(0,50,2),(0,66,0))
        p,m=tangent(fn,t,-.45*sin(pi*(t-22)/3)**2)
    elif t<31:
        u=(t-25)/6;a=tau*u+.16*sin(tau*u)
        p=V((32*ease(t,25,31),180+54*sin(a),8+54*(1-cos(a))))
        m=rot(a,'X')@rot(-.13*sin(pi*u)**2,'Z')
    elif t<39:
        knots=[(30.9,(32,173.4,8),(0,66,0)),(31,(32,180,8),(0,66,0)),(33,(42,306,74),(0,60,29)),
               (34.6,(20,405,103),(-10,64,0)),(36.4,(12,521,97),(0,67,-11)),
               (38.15,(26,639,28),(5,72,-22)),(39.1,(28,707,19),(0,70,0))]
        p,m=tangent(lambda x:segment(x,knots),t,-pi*(ease(t,32.5,34.33)+ease(t,36.41,38.78)))
    elif t<44:
        # The sword brakes at a rune, gets dragged backwards and relaunches.
        y=segment(t,[(39,(28,700,19),(0,70,0)),(40.12,(28,743,19),(0,0,0)),
           (41.66,(28,702,19),(0,0,0)),(42.7,(28,767,19),(0,100,0)),(44,(28,870,19),(0,70,0))])
        p=y;m=rot(.12*sin(2*pi*(t-39)/5)**3,'X')
    else:
        def coil(x):
            u=(x-44)/7;theta=tau*2*ease(u,0,1)
            r=13*sin(pi*u)**2
            return V((28+r*sin(theta),870+490*u,19+63*ease(u,0,1)+r*cos(theta)))
        p,m=tangent(coil,t,2*tau*ease(t,44.25,50.75))
    return V((4000,0,0))+p,m
def second(t):
    # Vertical launch, stillness, then a nearly vertical chute through ring gates.
    if t<81:
        knots=[(69.9,(-22,-7,47),(3,70,-5)),(71,(0,68,54),(14,67,33)),
        (72.6,(18,154,165),(0,32,98)),(74.35,(15,197,318),(-9,28,48)),
        (75.62,(0,244,349),(0,7,0)),(76.5,(0,248,349),(0,2,0)),
        (77.62,(0,266,307),(0,13,-85)),(79.53,(0,293,102),(0,19,-93)),
        (80.99,(0,360,25),(0,76,0)),(81.1,(0,368.36,25),(0,76,0))]
        p,m=tangent(lambda x:segment(x,knots),t,pi*(ease(t,72.2,74.57)+ease(t,77.65,79.87)))
        # Suspend with a downward view before the plunge.
        if 74.18<t<78.21:
            strength=pulse(t,74.18,74.95,77.7,78.21)
            yaw=math.atan2(-m[0][1],m[1][1])*(1-strength)
            angle=math.asin(max(-1,min(1,m[2][1])))
            dive=1.11-2.14*ease(t,74.65,76.34)-.43*ease(t,76.85,77.65)
            bank=pi*(ease(t,72.2,74.57)+ease(t,77.65,79.87))
            m=rot(yaw,'Z')@rot(angle*(1-strength)+dive*strength,'X')@rot(bank,'Y')
    elif t<91:
        u=(t-81)/10;theta=u*2*tau
        p=V((60*(1-cos(theta)),360.76+60*sin(theta),25+185*ease(u,0,1)))
        pitch=math.atan2(111*u*(1-u),24*pi)
        bank=1.31*pulse(t,81,82,89.8,91)+.52*pulse(t,83.8,84.65,85.41,86.37)
        m=rot(-theta,'Z')@rot(pitch,'X')@rot(bank,'Y')
    else:
        fn=lambda x:cubic(x,91,96,(0,360.76,210),(-45,750,158),(0,75.4,0),(0,93,-11))
        p,m=tangent(fn,t,-tau*ease(t,91.55,94.68))
    return V((8000,0,0))+p,m
poses=[]
for i in range(7200):
    t=i/60
    poses.append(first(t) if 22<=t<51 else second(t) if 70<=t<96 else original(t,i))
# F-curve time remap for the dragon, lightning and lanterns in the original world.
rig.animation_data_clear()
for action in list(bpy.data.actions):
    if not action.users:continue
    for lyr in action.layers:
        for strip in lyr.strips:
            for ch in strip.channelbags:
                for f in ch.fcurves:
                    for k in f.keyframe_points:
                        x=(k.co.x-1)/60
                        k.co.x=1+60*float(np.interp(x,stops[:,1],stops[:,0]))
                    f.update()
rig.rotation_mode='ZXY'
prev=None
keys=[]
for p,m in poses:
    e=m.to_euler('ZXY',prev) if prev is not None else m.to_euler('ZXY')
    prev=e
    keys.append((*p,*e))
keys=np.array(keys,dtype='f')
rig.keyframe_insert(data_path='location',frame=1)
rig.keyframe_insert(data_path='rotation_euler',frame=1)
for f in curves(rig):
    j=f.array_index+(3 if f.data_path=='rotation_euler' else 0)
    f.keyframe_points.add(7199)
    f.keyframe_points.foreach_set('co',np.column_stack((np.arange(1,7201,dtype='f'),keys[:,j])).ravel())
    for k in f.keyframe_points:k.interpolation='LINEAR'
    f.update()
for camera in [o for o in s.objects if o.type=='CAMERA']:
    camera.rotation_euler.x=pi/2-.047
s.camera.data.lens=18.0
s.timeline_markers.clear()
for t,n in [(0,'御风'),(11.65,'贴湖滚转'),(22,'镜界'),(25,'立环'),(34.33,'倒挂'),(40.12,'时逆'),(44,'双螺旋'),(51,'出阵'),(63.45,'苍龙'),(70,'九霄'),(76,'悬停'),(77,'坠天'),(81,'绕塔'),(96,'劫雷'),(110,'飞升')]:
    s.timeline_markers.new(n,frame=1+round(t*60))
print('Motion complete',flush=True)
# Leave V2 intact on disk. Rebuild both ribbons in the transported rider frame.
for o in list(s.objects):
    if o.name.startswith(('流萤','接引')):bpy.data.objects.remove(o,do_unlink=True)
layer('14 | 飞星 · Sword trails')
class Ribbon:
    def __init__(self):self.v=[];self.f=[];self.ids=[]
    def tube(self,rows,slot):
        start=len(self.v);k=len(rows[0])
        for j,row in enumerate(rows):
            self.v.extend(row)
            if j:
                for i in range(k):
                    a=start+i;b=start+(i+1)%k
                    self.f.append((a-k,b-k,b,a));self.ids.append(slot)
            start+=k
    def save(self,name):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f)
        for n in ('金丝','阳炎','灵脉','鎏金'):me.materials.append(bpy.data.materials[n])
        me.polygons.foreach_set('material_index',np.asarray(self.ids,'i'));me.update()
        return obj(name,me,V())
def where(t):return poses[min(7199,round(60*t))]
for a,b in [(0,12),(12,22),(22,31),(31,40.12),(42.5,51),(51,60),(60,70),(70,76),(76,81),(81,91),(91,96),(96,106),(109,120)]:
    rail=Ribbon();sparks=Ribbon()
    first_i=round(a*60);last_i=round(b*60)
    inds=list(range(first_i,last_i,2))
    if b not in (22,51,70,96,120):inds.append(last_i)
    else:inds.append(last_i-1)
    trail=[poses[i] for i in inds]
    if b==120:
        p,m=trail[-1];trail+=[(p+m@V((0,i,0)),m) for i in range(1,83)]
    phase=0.;running=[]
    for j,(p,m) in enumerate(trail):
        if j:phase+=(p-trail[j-1][0]).length
        running.append(phase)
    for side in (-1,1):
        for h in range(2):
            rows=[];r=[.016,.006][h]
            for j,(p,m) in enumerate(trail):
                angle=running[j]*.45
                x=side*(1.53+h*.128*sin(angle));z=-1.13+h*.096*cos(angle)
                rows.append([p+m@V((x+r*cos(i*tau/5),0,z+r*sin(i*tau/5))) for i in range(5)])
            rail.tube(rows,h)
    # Actual nearby geometry for parallax instead of a fixed image-space speed effect.
    for j,(p,m) in enumerate(trail[:-1]):
        if R(0,1)>.82:continue
        for side in [-1,1]:
            theta=R(-1.15,1.26);r=R(2.9,9.1);w=R(.007,.028);size=R(.21,1.27)
            x=r*side*cos(theta);z=r*sin(theta)
            sparks.tube([[p+m@V((x+d*cos(i*tau/3),y,z+d*sin(i*tau/3))) for i in range(3)] for y,d in [(-size,.001),(0,w),(size*.27,.001)]],rng.choice([0,1,2]))
    rail.save('流萤 | %03d'%a);sparks.save('剑气 | %03d'%a)
layer('15 | 镜天 · Reversed heavens')
lake=find('镜湖').data
temples=sorted({o.data for o in s.objects if o.name.startswith('琉璃阁')},key=lambda m:len(m.vertices))
rocks=[o.data for o in s.objects if o.name.startswith('浮石') and len(o.data.vertices)<50]
isles=[o.data for o in s.objects if o.name.startswith('嶙峋') and 80<o.data.vertices[-1].co.y<282 and o.data.vertices[0].co.z>5]
peaks=[o.data for o in s.objects if o.name.startswith('嶙峋') and len(o.data.vertices)<6000 and o.data.vertices[0].co.z<0]
door=find('乾坤轮').data
def peak(x,y,z,scale,invert=False,temple=False):
    src=rng.choice(isles if temple else peaks)
    q=rot(R(0,tau),'Z')@rot(pi if invert else 0,'Y')
    if not temple:
        v=src.vertices[-1].co
        extent=max(math.hypot(p[0]-v.x,p[1]-v.y) for p in [tuple(w.co) for w in src.vertices])
        factor=min(1,(abs(x-4000)-63 if x<6000 else abs(x-8060)-126)/(scale*extent))
        # Keep height when narrowing very broad mountain instances.
        o=obj('浮峰',src,V(),scale,q)
        o.scale=(scale*factor,scale*factor,scale)
        o.location=V((x,y,z))-q@V((v.x*o.scale.x,v.y*o.scale.y,v.z*scale))
        return
    top=V((x,y,z))
    obj('浮峰',src,top-q@src.vertices[-1].co*scale,scale,q)
    if temple:
        obj('云宫',rng.choice(temples),top,scale*.83,q)
def portal(t,scale,turn=0):
    p,m=where(t)
    obj('星门',door,p,scale,m@rot(turn,'Y'))
def stone(p,r):
    obj('星屑',rng.choice(rocks),p,r,rot(R(0,tau),'Y')@rot(R(0,tau),'Z'))
for x in [4000,8000]:obj('镜湖',lake,(x,0,0))
for i in range(65):
    y=R(-130,1550);x=rng.choice([-1,1])*R(174,337)
    peak(4000+x,y,R(88,297),R(.68,1.94))
for j in range(24):
    for side in (-1,1):
        y=-20+j*63+R(-7,7)
        x=4000+side*R(44,83)+min(1,max(0,(y-180)/150))*26
        if 119<y<256:x=4000+16+side*R(70,89)
        peak(x,y,R(18,95),R(.77,1.52),False,True)
        if j%2==0 or 310<y<570:
            peak(x,y,R(144,179),R(.86,1.41),True,True)
# Overhead mountains become the ground during the inverted glide.
for j in range(7):peak(4016+(-1)**j*21,315+j*42,176+R(-9,9),1.45,True,True)
for j in range(53):
    q=j*tau/53
    stone((4016+R(-6,6),180+R(10,24)*cos(q),62+R(10,24)*sin(q)),R(.38,1.28))
for t,r in [(22,14),(24.3,9),(26.5,10),(28,12),(29.5,10),(32,9),(35.25,11),(38.2,10),(42.66,9),(44.4,13),(47.42,12),(50.94,13),(69.92,15),(70,15)]:
    portal(t,r,t)
# Displaced twin ridges flanking the high-speed launch and the inverted drop.
layer('16 | 九霄 · Vortex')
for j in range(62):
    y=R(-60,892);side=rng.choice([-1,1])
    x=8000+(R(222,332) if side==1 else -R(151,273))
    peak(x,y,R(120,425),R(1.05,1.94))
for k in range(20):
    h=k*17+12;side=(-1)**k
    peak(8000+side*R(54,81),R(135,224),h,1.2,k%3==1,True)
    peak(8000+side*R(65,121),R(509,737),h,1.28,k%2==0,True)
# Tower is at the centre of the actual two-turn helix.
for j in range(5):
    obj('九霄塔',temples[-1],(8060,360.76,j*48),2.37,rot(j*.19,'Z'))
for j in range(8):
    a=j*tau/8
    p=V((8060,360.76,18+j*28))
    obj('法轮',door,p,21,rot(pi/2,'X')@rot(a,'Y'))
    for k in range(28):
        b=k*tau/28+a
        stone(p+V((34*cos(b),34*sin(b),R(-3,3))),R(.15,1.05))
for j in range(244):
    angle=R(0,tau)
    p=V((8000,272,251))+V((cos(angle),sin(angle),0))*R(39,81)+V((0,0,R(-137,159)))
    if p.y<231 and abs(p.x-8000)<36:continue
    stone(p,R(.36,1.41))
for t,r in [(72.51,13),(74,11),(77.63,16),(78.25,15),(78.95,14),(79.58,11),(82.32,11),(84.9,10),(87.6,10),(90.3,11),(92.6,14),(95.93,15),(96,15)]:portal(t,r,t)
for i in range(10):
    angle=i*tau/10
    peak(8060+138*cos(angle),360+138*sin(angle),R(110,260),1.29,False,True)
# Add close pairs of floating talismans along the route to convey the launch.
for k in range(8,1180,3):
    t=k*.1
    if min(abs(t-a) for a in (22,51,70,96))<.73 or 39<t<44 or 74<t<77:continue
    p,m=where(t);side=rng.choice([-1,1])
    stone(p+m@V((side*R(7,13),0,R(-4,6))),R(.1,.36))
print('Geometry complete',flush=True)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Nine_Skies_Rush.blend'),compress=True)
