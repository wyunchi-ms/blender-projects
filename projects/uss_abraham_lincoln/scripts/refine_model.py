"""Non-destructive presentation refinement of the generated exterior model."""
import bpy, math, random, os
from mathutils import Vector
random.seed(7202)
s=bpy.context.scene
if not s.get('exterior_refinement_v1'):
    def tune(name,color):
        m=bpy.data.materials[name];m.diffuse_color=(*color,1)
        m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
        for n in m.node_tree.nodes:
            if n.type=='VALTORGB':
                n.color_ramp.elements[0].color=(*(c*.82 for c in color),1)
                n.color_ramp.elements[1].color=(*(c*1.1 for c in color),1)
        return m
    deck=tune('Nonskid | fine worn graphite',(.035,.043,.049))
    gray=tune('Haze gray | painted naval steel',(.235,.275,.3))
    light=tune('Upperworks | light gray',(.36,.4,.42))
    edge=tune('Deck edges | muted gray',(.17,.205,.225))
    white=tune('Weathered white deck paint',(.68,.68,.62))
    tune('Aircraft ghost gray',(.34,.37,.385))
    dark=bpy.data.materials['Recesses / shadow'];steel=bpy.data.materials['Cables / exposed steel']
    for name,mul in [('Key | large warm softbox',.37),('Fill | cool broad softbox',.40),('Rim | bow edge',.48)]:bpy.data.lights[name].energy*=mul
    s.world.node_tree.nodes.get('Background').inputs[1].default_value=.3
    # Sweep the submerged stem aft to obtain a finer naval bow, instead of a vertical knife edge.
    hull=bpy.data.objects['CVN-72 | continuous faired hull']
    for v in hull.data.vertices:
        x,y,z=v.co
        if z<1 and x>105:v.co.x-=((x-105)/60)**1.4*max(0,1-z)*1.55
    hull.data.update()
    # Keep small port-side raft racks attached to the tapering deck perimeter.
    for ob in bpy.data.objects:
        if ob.name.startswith(('Inflatable liferaft canister','Canister securing band','Liferaft cradle')) and ob.location.y>40:
            x=ob.location.x
            shift=0
            if x>50:shift=(x-50)*.7
            if x<-108:shift=(-108-x)*.18
            ob.location.y-=shift
    # Inset the forward landing-area markings inside the tapered port deck.
    for ob in bpy.data.objects:
        if ob.name.startswith(('Landing area |','Landing centerline |')) and ob.type=='MESH':
            for v in ob.data.vertices:
                if v.co.x>50:
                    dx=v.co.x-50;v.co.x-=dx*.75;v.co.y-=dx*.12
    c=bpy.data.collections.new('10 | Fine exterior finish');s.collection.children.link(c)
    def mesh(name,vs,fs,ma):
        me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();me.materials.append(ma)
        o=bpy.data.objects.new(name,me);c.objects.link(o);return o
    def box(name,loc,size,ma):
        x,y,z=loc;a,b,d=[k/2 for k in size]
        vs=[(x+i*a,y+j*b,z+k*d) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        return mesh(name,vs,[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],ma)
    def line(name,pts,r,ma):
        cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=1
        sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
        for p,v in zip(sp.points,pts):p.co=(*v,1)
        o=bpy.data.objects.new(name,cu);c.objects.link(o);cu.materials.append(ma);return o
    def stripe(name,a,b,w,ma,z=20.645):
        a,b=Vector(a),Vector(b);d=(b-a).normalized();n=Vector((-d.y,d.x))*w/2
        return mesh(name,[(p.x,p.y,z) for p in [a+n,b+n,b-n,a-n]],[(0,1,2,3)],ma)
    def material(name,color):
        m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.92;return m
    touchdown=material('Landing lane | rubber-weathered nonskid',(.028,.034,.038))
    a=Vector((-164,-4.6));b=Vector((53,28.2));d=(b-a).normalized();n=Vector((-d.y,d.x))
    stripe('Landing lane | subtle darker nonskid',a,b,18.8,touchdown,20.628)
    scuff=material('Deck tire wear | charcoal',(.019,.023,.026))
    for i in range(125):
        t=random.uniform(22,86);offset=random.choice([-2.2,2.2])+random.uniform(-1.2,1.2)
        p=a+d*t+n*offset;q=p+d*random.uniform(1,7)
        stripe('Touchdown rubber streak',p,q,random.uniform(.055,.17),scuff,20.638)
    # Discreet panel seams around the starboard deck edge.
    for x in range(-148,135,7):
        stripe('Nonskid resurfacing seam',(x,-15),(x,-22),.045,edge,20.631)
    # Keep the E-2 clear of the landing lane and adjacent aircraft.
    e=bpy.data.objects.get('21 | E2 | deck placement')
    if e:e.location.x=-136;e.location.y=28;e.rotation_euler.z=0
    e=bpy.data.objects.get('14 | F18 | deck placement')
    if e:e.location.x=-103;e.location.y=24;e.rotation_euler.z=math.radians(-88)
    # Keep the E-2 clear: move former aft-port fighter to the bow side parking row.
    if e:e.location.x=128;e.location.y=11;e.rotation_euler.z=math.radians(-70)
    # Bridge blast shields, conduit runs, utility boxes, external deck lights.
    for y,side in [(-14.82,1),(-28.98,-1)]:
        for x in [-64,-60,-54,-48,-42,-36,-30]:
            box('Island utility cabinet',(x,y,22.2),(.7,.28,1.1),light)
            box('Cabinet recessed latch',(x+.23,y+side*.16,22.2),(.06,.04,.2),dark)
        for z in [24.4,25,28.7]:
            line('Exposed island conduit',[(-65,y,z),(-58,y,z),(-58,y,z+.4),(-30,y,z+.4)],.046,gray)
        for x in [-64,-56,-48,-39,-30]:
            line('Conduit drop',[(x,y,24.7),(x,y,22.8)],.035,edge)
            box('Island floodlight hood',(x,y+side*.3,29.1),(.52,.45,.28),gray)
            box('Island floodlight lens',(x,y+side*.53,29.08),(.38,.025,.16),white)
    for x in [-61,-57,-53,-49]:
        box('Pri-Fly roof service box',(x,-23,43.1),(1.3,1.1,1.1),light)
    # Every satellite dome has an explicit supported platform, including those
    # cantilevered beyond the island and the aft mast.
    for x,y,z,r,anchorx,anchorz in [(-22,-26,38.5,2.2,-28,32),(-77,-26,36,2.05,-68,28),(-56,-27,47,1.6,-56,42.3),(-28,-20,43,1.15,-32,36.9),(-60,-19,45,1.05,-60,41.9),(-80,-20,29,1.1,-70,22),(-11,-31,24.4,1.6,-11,20.6)]:
        zz=z-2.95
        length=abs(anchorx-x)+r*2.3;cx=(anchorx+x)/2
        box('SATCOM cantilever platform',(cx,y,zz),(length,r*2.35,.25),gray)
        for sy in [-1,1]:
            line('SATCOM triangular mounting bracket',[(anchorx,y+sy*r*.65,anchorz),(x,y+sy*r*.65,zz-.12)],.13,gray)
            line('SATCOM platform safety rail',[(cx-length/2,y+sy*r*1.15,zz+.85),(cx+length/2,y+sy*r*1.15,zz+.85)],.038,light)
            for xx in [cx-length/2,cx,cx+length/2]:line('SATCOM railing stanchion',[(xx,y+sy*r*1.15,zz),(xx,y+sy*r*1.15,zz+.85)],.04,light)
    # Support the lower exterior walkways back to the hull plating.
    for sign in [-1,1]:
        for x in range(-115,86,6):
            line('Walkway cantilever bracket',[(x,sign*21,6.5),(x,sign*24,7.9),(x,sign*21.6,7.9)],.085,gray)
    # Additional distinct ventilation banks below the island number.
    for x in [-44,-39,-34]:
        box('Island square grille backing',(x,-16.94,32),(2.8,.07,1.1),dark)
        for j in range(6):box('Island grille blades',(x,-16.85,31.55+j*.17),(2.7,.17,.05),gray)
    # Underside transverse beams make the flight-deck overhang read structurally.
    for x in range(-110,45,6):
        box('Port gallery transverse beam',(x,32,18.7),(.34,19,1.1),edge)
        box('Port gallery outer girder',(x,42,18.3),(5.8,.3,1.6),gray)
    for x in range(-130,95,6):box('Starboard gallery transverse beam',(x,-27,18.7),(.32,10,1),edge)
    # Fine plating seams on the long, straight center hull.
    for sign in [-1,1]:
        for z,half in [(3.7,20.91),(6.8,21.25),(10.6,21.99)]:
            line('Hull longitudinal plate seam',[(-80,sign*half,z),(65,sign*half,z)],.024,edge)
        for x in range(-75,66,10):
            line('Hull vertical plate seam',[(x,sign*20.9,3.8),(x,sign*21.4,8),(x,sign*22.2,12)],.022,edge)
    # Rescale white island numerals to a slightly bolder, readable marking.
    for name in ['Island number | inboard','Island number | outboard']:
        ob=bpy.data.objects[name];ob.data.offset=.055
    # Mark current scene refinement and persist; this function is idempotent.
    s['exterior_refinement_v1']=True
    print('REFINED: bow, paint, deck wear, aircraft clearance, small exterior hardware',flush=True)
if __name__=='__main__' and '--save' in __import__('sys').argv:
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
