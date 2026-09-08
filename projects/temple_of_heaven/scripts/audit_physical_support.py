"""Read-only geometric support audit of the saved model; not an FEM solver.

Run with Blender --background MODEL.blend --python audit_physical_support.py.
The production model is never saved or changed. Small contact gaps are measured
in metres; disconnected mesh islands are not assumed to be one rigid assembly.
"""
import bpy, math, json, os, hashlib, collections, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'output','audit');os.makedirs(OUT,exist_ok=True)
bpy.context.view_layer.update();DG=bpy.context.evaluated_depsgraph_get()
TOL=.001

class Geometry:
    def __init__(self,name,verts,faces):
        self.name=name;self.v=verts;self.f=faces
        self.lo=Vector(tuple(min(v[k] for v in verts) for k in range(3)))
        self.hi=Vector(tuple(max(v[k] for v in verts) for k in range(3)))
        self.center=(self.lo+self.hi)/2
        self.tree=BVHTree.FromPolygons(verts,faces,epsilon=1e-6)
    def bounds(self):return {'min':list(self.lo),'max':list(self.hi)}

CACHE={}
def geometry(o):
    if o.name not in CACHE:
        eo=o.evaluated_get(DG);me=eo.to_mesh()
        CACHE[o.name]=Geometry(o.name,[eo.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);eo.to_mesh_clear()
    return CACHE[o.name]

def sample_gap(a,b,limit=4000):
    """Upper bound from vertex/face-centre samples, not exact edge-to-edge distance."""
    d=float('inf');where=None
    for source,target in [(a,b),(b,a)]:
        step=max(1,math.ceil(len(source.v)/limit))
        points=list(source.v[::step])
        fstep=max(1,math.ceil(len(source.f)/limit))
        points.extend(sum((source.v[k] for k in face),Vector())/len(face) for face in source.f[::fstep])
        for v in points:
            p,n,idx,dist=target.tree.find_nearest(v)
            if p is not None and dist<d:d=dist;where=[list(v),list(p)]
    return d,where

def contact(a,b):
    lower=math.sqrt(sum(max(a.lo[k]-b.hi[k],b.lo[k]-a.hi[k],0)**2 for k in range(3)))
    if lower>TOL:return False,'separated_bounds',lower
    if a.tree.overlap(b.tree):return True,'surface_intersection',0.0
    d,_=sample_gap(a,b,limit=500)
    return d<=TOL+1e-6,'surface_sample',d

def relation(a,b):
    a=geometry(a) if not isinstance(a,Geometry) else a
    b=geometry(b) if not isinstance(b,Geometry) else b
    hit,method,bound=contact(a,b)
    d,where=sample_gap(a,b)
    return {'first':a.name,'second':b.name,'contact_within_tolerance':hit,'contact_method':method,'sampled_surface_gap_m':d,'closest_sample_segment':where}

def islands(g):
    parent=list(range(len(g.v)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(i,j):
        i,j=find(i),find(j)
        if i!=j:parent[j]=i
    for face in g.f:
        for vi in face[1:]:union(face[0],vi)
    groups=collections.defaultdict(list)
    for face in g.f:groups[find(face[0])].append(face)
    for idx,faces in enumerate(groups.values()):
        ids=sorted(set(v for f in faces for v in f));mapping={v:k for k,v in enumerate(ids)}
        yield idx,[g.v[v] for v in ids],[[mapping[v] for v in face] for face in faces]

def enclosed(point,g):
    """Ray parity for the closed footing primitives only, never for open decals."""
    p=Vector(point)
    if any(p[k]<g.lo[k]-1e-5 or p[k]>g.hi[k]+1e-5 for k in range(3)):return False
    direction=Vector((.327,.419,.847)).normalized();hits=0
    for _ in range(40):
        q,n,idx,d=g.tree.ray_cast(p,direction,3000)
        if q is None:return bool(hits%2)
        hits+=1;p=q+direction*.0001
    return False

STEP_SOLIDS=[]
def below(point,candidates):
    # A post base embedded in a foundation is supported. Starting a downward
    # ray inside it would otherwise incorrectly measure the foundation depth.
    p=Vector(point)
    for lo,hi in STEP_SOLIDS:
        if all(lo[k]-.0001<=p[k]<=hi[k]+.0001 for k in range(3)):
            return {'object':'九级石阶','gap_m':0.0,'hit':list(p),'method':'inside_step_solid'}
    for g in candidates:
        if any(key in g.name for key in ['层台基','坛面铺装','广场基底','阶侧承托石']) and enclosed(p,g):
            return {'object':g.name,'gap_m':0.0,'hit':list(p),'method':'inside_foundation_solid'}
    best=None
    for g in candidates:
        p,n,idx,d=g.tree.ray_cast(Vector(point),Vector((0,0,-1)),100)
        if p is not None and (best is None or d<best['gap_m']):best={'object':g.name,'gap_m':d,'hit':list(p)}
    return best

objects=bpy.data.objects
roof=[o for o in objects if '曲面屋胎' in o.name]
timber=[o for o in objects if any(s in o.name for s in ['青绿翘拱','群青斗口','放射椽飞','椽端彩头','木基层'])]
hanger=objects['匾额悬挂铜件'];board=objects['祈年殿匾 · 蓝地'];frame=objects['九龙匾 · 透雕金框']
plaque_contacts=[relation(hanger,o) for o in [board,frame,*roof,*timber] if max(geometry(o).lo.z,geometry(hanger).lo.z)<=min(geometry(o).hi.z,geometry(hanger).hi.z)+.5]
plaque_panel_to_frame=relation(board,frame)
letter_contacts=[relation(o,board) for o in objects if o.name.startswith('匾额 ·')]

beam_names=['下檐额枋 木基层','下檐大额枋 木基层','中檐环枋 木基层','上檐环枋 木基层']
beams=[objects[name] for name in beam_names]
columns=[o for o in objects if o.name.startswith('檐柱 ')]
column_contacts=[relation(o,beams[0]) for o in columns]
beam_pair=relation(beams[0],beams[1]);beam_pair['vertical_clear_gap_m']=geometry(beams[1]).lo.z-geometry(beams[0]).hi.z
connector=objects.get('结构 | 下檐环枋承托')
beam_pair['connector_contacts']=[relation(b,connector) for b in beams[:2]] if connector else []
beam_pair['connected_via_bearing']=bool(connector) and all(r['contact_within_tolerance'] for r in beam_pair['connector_contacts'])

bracket_audits=[]
for label,n,beam in [('下檐斗拱',120,beams[1]),('中檐斗拱',108,beams[2]),('上檐斗拱',84,beams[3])]:
    nodes=[geometry(beam)]
    for o in objects:
        if o.name.startswith(label) and any(s in o.name for s in ['青绿翘拱','群青斗口','放射椽飞','椽端彩头']):
            for i,vs,fs in islands(geometry(o)):
                center=sum(vs,Vector())/len(vs)
                if abs(math.atan2(center.x,-center.y))<.49*2*math.pi/n:
                    nodes.append(Geometry(o.name+' / island '+str(i),vs,fs))
    edges=[];adj=[[] for _ in nodes]
    for i in range(len(nodes)):
        for j in range(i):
            hit,method,d=contact(nodes[i],nodes[j])
            if hit:adj[i].append(j);adj[j].append(i);edges.append([i,j,method])
    reached={0};queue=[0]
    for i in queue:
        for j in adj[i]:
            if j not in reached:reached.add(j);queue.append(j)
    detached=[{'id':i,'name':g.name,'bounds':g.bounds()} for i,g in enumerate(nodes) if i not in reached]
    gap_candidates=[]
    for i in range(len(nodes)):
        if i in reached:continue
        for j in reached:
            d,where=sample_gap(nodes[i],nodes[j],limit=1000)
            gap_candidates.append({'first_id':i,'second_id':j,'sampled_gap_m':d,'segment':where})
    closest_bridge=min(gap_candidates,key=lambda x:x['sampled_gap_m']) if gap_candidates else None
    bracket_audits.append({'ring':label,'repetitions_in_model':n,'sample':'one south-facing radial assembly; rotational repetitions assumed from generator','nodes':[{'id':i,'name':g.name,'bounds':g.bounds()} for i,g in enumerate(nodes)],'contact_edges':edges,'not_connected_to_ring_beam':detached,'connected_node_count':len(reached),'node_count':len(nodes),'closest_sample_to_connected_group':closest_bridge})

ground=[geometry(o) for o in objects if o.type=='MESH' and (any(c.name.startswith(('01 |','03 |','08 |')) for c in o.users_collection)) and not any(s in o.name for s in ['浮雕','石缝','斜栏板','御路石'])]
for _,vs,fs in islands(geometry(objects['九级石阶'])):
    if len(vs)==8:
        STEP_SOLIDS.append((Vector(tuple(min(v[k] for v in vs) for k in range(3))),Vector(tuple(max(v[k] for v in vs) for k in range(3)))))
ramps=[]
for o in objects:
    if o.name.startswith('御路石 '):
        g=geometry(o);center=sum(g.v[:4],Vector())/4
        edges=collections.Counter(tuple(sorted((face[j],face[(j+1)%len(face)]))) for face in g.f for j in range(len(face)))
        closed=bool(edges) and all(count==2 for count in edges.values())
        base=sum(g.v[4:],Vector())/len(g.v[4:]) if closed else center
        ramps.append({'object':o.name,'vertex_count':len(g.v),'face_count':len(g.f),'closed_solid':closed,'top_center':list(center),'center_thickness_m':center.z-base.z,'base_center':list(base),'vertical_support_below_base':below(base-Vector((0,0,.0001)),ground)})

stairs=geometry(objects['九级石阶']);rail=geometry(objects['斜栏板与扶手']);unsupported_posts=[];post_count=0;post_sample_count=0
for i,vs,fs in islands(rail):
    lo=Vector(tuple(min(v[k] for v in vs) for k in range(3)));hi=Vector(tuple(max(v[k] for v in vs) for k in range(3)))
    if len(vs)==8 and abs((hi.z-lo.z)-1.45)<.002:
        post_count+=1;p=(lo+hi)/2;p.z=lo.z-.0001
        samples=[p]+[v-Vector((0,0,.0001)) for v in vs if abs(v.z-lo.z)<1e-5]
        post_sample_count+=len(samples)
        results=[{'point':list(pt),'support':below(pt,ground)} for pt in samples]
        failed=[r for r in results if r['support'] is None or r['support']['gap_m']>TOL]
        if failed:unsupported_posts.append({'island':i,'base_center':list(p),'unsupported_footprint_samples':failed})

# A geometric contact graph of the simplified load-bearing frame. Contact is
# bidirectional and does NOT establish force direction, stiffness or capacity.
# Batched bracket pieces are checked above by island, never joined by mesh name.
frame_objects=[o for o in objects if o.type=='MESH' and o.name.startswith('结构 | ') and '螺栓' not in o.name]
foundation_objects=[o for o in objects if o.type=='MESH' and any(s in o.name for s in ['层台基','坛面铺装','广场基底','殿身石须弥座','室内地坪'])]
finials=[objects[name] for name in ['宝顶蓝釉须弥座','鎏金宝顶 · 莲座束腰与珠体']]
graph_objects=foundation_objects+columns+beams+roof+finials+frame_objects
nodes=[geometry(o) for o in graph_objects];adj=[[] for _ in nodes];edges=[]
for i in range(len(nodes)):
    for j in range(i):
        hit,method,d=contact(nodes[i],nodes[j])
        if hit:adj[i].append(j);adj[j].append(i);edges.append([i,j,method])
roots=[i for i,g in enumerate(nodes) if '广场基底' in g.name]
reached=set(roots);queue=list(roots)
for i in queue:
    for j in adj[i]:
        if j not in reached:reached.add(j);queue.append(j)
support_graph={'nodes':[{'id':i,'name':g.name,'connected_to_ground':i in reached} for i,g in enumerate(nodes)],'edges':edges,'root_ids':roots,'connected_count':len(reached),'node_count':len(nodes),'unconnected':[g.name for i,g in enumerate(nodes) if i not in reached],'scope':'Foundation, columns, ring cores, roof substrate, finial and new simplified frame. Excludes tile/decorative batches and existing bracket batches; the latter have separate island audits.'}
hanger_checks=[]
backplates=[o for o in frame_objects if '匾额背部固定片' in o.name]
for idx,vs,fs in islands(geometry(hanger)):
    g=Geometry('hanger island '+str(idx),vs,fs)
    connected_plates=[o.name for o in backplates if contact(g,geometry(o))[0]]
    hanger_checks.append({'island':idx,'contact_with_frame':contact(g,geometry(frame))[0],'connected_backplates':connected_plates,'backplate_has_ground_path':any(nodes[j].name in connected_plates for j in reached)})

plaque_geometry=geometry(board);dim=plaque_geometry.hi-plaque_geometry.lo
with open(bpy.data.filepath,'rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
report={'model':os.path.basename(bpy.data.filepath),'sha256':sha,'blender_version':bpy.app.version_string,'contact_tolerance_m':TOL,'scope':'Geometric support plausibility only. No mass/material/connection stiffness/wind/seismic/FEM model. A touching surface is not a rated joint; disconnected shader surfaces and decorative overlays are not structural members.','simulation_metadata':{'rigid_body_objects':sum(o.rigid_body is not None for o in objects),'rigid_body_constraints':sum(o.rigid_body_constraint is not None for o in objects),'gravity':list(bpy.context.scene.gravity)},'plaque':{'board_dimensions_m':list(dim),'board_solid_box_volume_m3':dim.x*dim.y*dim.z,'hanger_bounds':geometry(hanger).bounds(),'contacts':plaque_contacts,'panel_to_frame':plaque_panel_to_frame,'letters_to_panel':letter_contacts},'column_count':len(columns),'column_top_z_m':max(geometry(o).hi.z for o in columns),'column_to_lower_ring_contacts':column_contacts,'lower_ring_to_upper_ring':beam_pair,'beam_bounds':{o.name:geometry(o).bounds() for o in beams},'radial_bracket_samples':bracket_audits,'ramps':ramps,'stair_rail_posts_checked':post_count,'stair_rail_posts_without_direct_bearing':unsupported_posts}
report['stair_rail_footprint_sample_count']=post_sample_count
report['simplified_frame_contact_graph']=support_graph
report['plaque']['individual_hanger_checks']=hanger_checks
report['finding_counts']={'floating_plaque_letters':sum(not x['contact_within_tolerance'] for x in letter_contacts),'separated_lower_beam_pair':int(not (beam_pair['contact_within_tolerance'] or beam_pair['connected_via_bearing'])),'disconnected_radial_samples':sum(x['connected_node_count']<x['node_count'] for x in bracket_audits),'zero_thickness_ramps':sum(x['closed_solid'] is False for x in ramps),'unsupported_ramp_bases':sum(x['vertical_support_below_base'] is None or x['vertical_support_below_base']['gap_m']>TOL for x in ramps),'rail_base_samples_without_direct_bearing':len(unsupported_posts),'frame_nodes_without_ground_contact_path':len(support_graph['unconnected'])}
report['finding_counts']['unconnected_plaque_hangers']=sum(not (h['contact_with_frame'] and h['backplate_has_ground_path']) for h in hanger_checks)
report['status']='requires_structural_completion' if any(report['finding_counts'].values()) else 'no_targeted_geometric_gaps_found'
with open(os.path.join(OUT,'physical_support_audit.json'),'w',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
print(json.dumps({'plaque_contacts':[{k:v for k,v in r.items() if k not in ['closest_sample_segment']} for r in plaque_contacts],'lower_ring_gap':beam_pair['vertical_clear_gap_m'],'bracket_samples':[{'ring':a['ring'],'connected':a['connected_node_count'],'nodes':a['node_count']} for a in bracket_audits],'ramp_centers':ramps,'unsupported_posts':len(unsupported_posts),'checked_posts':post_count},ensure_ascii=False,indent=2),flush=True)
if '--strict' in sys.argv and report['status']=='requires_structural_completion':
    raise RuntimeError('Physical support audit found gaps; see output/audit/physical_support_audit.json')
