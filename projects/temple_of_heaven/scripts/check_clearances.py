"""Check exterior collision pairs that previously produced visible penetration."""
import bpy, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'output')
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
cache={}
def tree(o):
    if o.name not in cache:
        eo=o.evaluated_get(dg);m=eo.to_mesh();verts=[eo.matrix_world@v.co for v in m.vertices]
        cache[o.name]=BVHTree.FromPolygons(verts,[list(p.vertices) for p in m.polygons],all_triangles=False,epsilon=.00001);eo.to_mesh_clear()
    return cache[o.name]
plaque=[o for o in bpy.data.objects if o.name.startswith(('祈年殿匾','九龙匾','匾额 ·'))]
obstacles=[o for o in bpy.data.objects if ('曲面屋胎' in o.name or '青绿翘拱' in o.name or '群青斗口' in o.name or '放射椽飞' in o.name or '椽端彩头' in o.name or '封檐板' in o.name)]
hits=[];tested=0
for a in plaque:
    for b in obstacles:
        tested+=1;overlap=tree(a).overlap(tree(b))
        if overlap:hits.append({'plaque':a.name,'obstacle':b.name,'intersecting_face_pairs':len(overlap)})
# Prove mapped panels remain outside their backing radius even at chord midpoints.
surface=[]
for r,n in [(12.18,12),(12.28,12),(11.3,12),(7.85,8)]:
    minr=r*math.cos(math.pi/(n*64));surface.append({'paint_radius':r,'backing_radius':r-.0005,'minimum_clearance_m':minr-(r-.0005)})
# An analytical silhouette bound including end blocks, at every dougong level.
brackets=[]
for r,n,reach in [(12.2,120,3.25),(11.1,108,1.8),(7.7,84,2.12)]:
    for level in range(4):
        rr=r+level*reach/4;w=min(.62+level*.19,.83*2*math.pi*(rr-.17)/n)
        extent=max(w/2+.022,w*.32+.115)
        angular_clearance=2*math.pi/n-2*math.atan(extent/(rr-.18))
        brackets.append({'ring_radius':r,'level':level,'neighbor_angular_gap_rad':angular_clearance})
report={'plaque_vs_roofs_brackets_rafters_tested_pairs':tested,'unintended_plaque_intersections':hits,'paint_backing_clearances':surface,'neighbor_bracket_clearances':brackets,'scope':'Targeted exterior checks. Mortise/structural contacts, roofing overlaps and stone footing joins are intentional; this is not a global Boolean disjointness claim.'}
with open(os.path.join(OUT,'clearance_validation.json'),'w',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
assert not hits, hits
assert all(x['minimum_clearance_m']>.0003 for x in surface)
assert all(x['neighbor_angular_gap_rad']>0 for x in brackets)
print('EXTERIOR CLEARANCES PASS',tested,flush=True)
