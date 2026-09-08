"""Organize collections and shader editor layout without changing render data.

Called by the generator; can also run on an existing blend using -- --save.
No object parenting, transforms, mesh data or shader links are changed.
"""
import bpy, os, json, sys, hashlib, re

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def destination(o):
    n=o.name
    if o.type=='CAMERA':return ('90 | 摄影与照明','90.1 | 相机')
    if o.type=='LIGHT':return ('90 | 摄影与照明','90.2 | 灯光')
    if n=='广场基底':return ('08 | 室外石坪',)
    if n.startswith('结构 | '):
        if '匾额' in n:return ('05 | 匾额','05.4 | 固定件与承托')
        base=('09 | 简化承重骨架 · 非测绘结构',)
        if any(x in n for x in ['金柱柱础','龙井柱础']):return base+('09.1 | 柱网与柱础','09.13 | 柱础')
        if '金柱 ' in n:return base+('09.1 | 柱网与柱础','09.11 | 十二金柱')
        if '龙井柱 ' in n:return base+('09.1 | 柱网与柱础','09.12 | 四龙井柱')
        if '曲椽 ' in n:
            tier=int(n.split('曲椽 ')[1].split()[0]);return base+('09.3 | 曲椽','09.3%d | %s曲椽'%(tier,['下檐','中檐','上檐'][tier-1]))
        if any(x in n for x in ['顶柱','宝顶承托','上层短柱','顶层檐内']):return base+('09.4 | 上层短柱与宝顶承托',)
        if any(x in n for x in ['下檐','下屋面']):level='09.21 | 下檐承托'
        elif any(x in n for x in ['中檐','中屋面']):level='09.22 | 中檐梁与斜撑'
        else:level='09.23 | 上檐梁与斜撑'
        return base+('09.2 | 梁架与斜撑',level)
    if n.startswith('匾额 ·'):return ('05 | 匾额','05.2 | 金字')
    if n.startswith('祈年殿匾'):return ('05 | 匾额','05.1 | 蓝底板')
    if n.startswith('九龙匾'):return ('05 | 匾额','05.3 | 金框')
    if n=='匾额悬挂铜件':return ('05 | 匾额','05.4 | 固定件与承托')
    if '宝顶' in n:return ('06 | 宝顶',)
    for tier,(prefix,short) in enumerate(zip(['第一重檐','第二重檐','第三重檐'],['下檐','中檐','上檐']),1):
        base=('03 | 三重檐','03.%d | %s'%(tier,short))
        if n.startswith(prefix):
            part='瓦当滴水与檐口' if any(x in n for x in ['瓦当','滴水','檐板']) else '屋面与瓦垄'
            return base+('03.%d1 | %s'%(tier,part),) if part=='屋面与瓦垄' else base+('03.%d2 | %s'%(tier,part),)
        if n.startswith(short):
            return base+('03.%d3 | 斗拱与椽飞'%tier,) if '斗拱' in n else base+('03.%d4 | 梁枋与彩画'%tier,)
    if n.startswith(('檐柱 ','柱础 ')):return ('02 | 殿身','02.1 | 外檐柱与柱础')
    if n.startswith(('殿身石','室内地坪')):return ('02 | 殿身','02.3 | 殿基与地坪')
    if n.startswith('门内遮光'):return ('02 | 殿身','02.4 | 内饰预留遮光层')
    if n in ['门窗边框与槛墙','格扇描金边线','菱花格栅 · 实体细木条','门扇裙板','格眼阴影']:return ('02 | 殿身','02.2 | 门窗格扇')
    base=('01 | 三层台基与石阶',)
    m=re.match(r'第([123])层',n)
    if m:tier=int(m[1])
    elif n.startswith(('坛面铺装 ','环形压边石 ','台基分块石缝 ')):tier=int(n.rsplit(' ',1)[1])+1
    else:tier=None
    if tier:
        part='栏板望柱与石首' if any(x in n for x in ['栏板','望柱','石首']) else '台体铺装与线脚'
        return base+('01.%d | 第%d层台基'%(tier,tier),'01.%d%d | %s'%(tier,2 if part.startswith('栏') else 1,part))
    if n.startswith('阶侧承托石 '):return base+('01.4 | 四向台阶与御路','01.43 | 阶侧承托石')
    if n.startswith('御路'):return base+('01.4 | 四向台阶与御路','01.42 | 御路与浮雕')
    if n in ['九级石阶','斜栏板与扶手']:return base+('01.4 | 四向台阶与御路','01.41 | 石阶与斜栏')
    raise ValueError('Unclassified object: '+n)

def shader_trees():
    return [(x.name,x.node_tree) for datablocks in [bpy.data.materials,bpy.data.worlds,bpy.data.lights] for x in datablocks if x.node_tree]

def invariant():
    h=hashlib.sha256()
    for o in sorted(bpy.data.objects,key=lambda x:x.name):
        h.update(str((o.name,o.type,[list(row) for row in o.matrix_world],o.parent.name if o.parent else None,o.hide_render,o.hide_viewport,[s.material.name if s.material else None for s in o.material_slots])).encode())
    for m in sorted(bpy.data.meshes,key=lambda x:x.name):
        h.update(m.name.encode())
        for v in m.vertices:h.update(str(tuple(v.co)).encode())
        for p in m.polygons:h.update(str((tuple(p.vertices),p.material_index)).encode())
    for name,nt in shader_trees():
        h.update(name.encode())
        for n in nt.nodes:
            h.update(str((n.name,n.bl_idname,getattr(n,'operation',None),getattr(getattr(n,'image',None),'name',None))).encode())
            for s in n.inputs:
                if hasattr(s,'default_value'):
                    v=s.default_value
                    try:v=list(v)
                    except TypeError:pass
                    h.update(str((s.identifier,v)).encode())
        h.update(str(sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)).encode())
    return h.hexdigest()

def layout(nt):
    # Longest-path columns preserve the left-to-right direction of every link.
    nodes=list(nt.nodes);rank={n.name:0 for n in nodes}
    for _ in nodes:
        changed=False
        for l in nt.links:
            if rank[l.to_node.name]<=rank[l.from_node.name]:
                rank[l.to_node.name]=rank[l.from_node.name]+1;changed=True
        if not changed:break
    else:raise ValueError('Cyclic shader graph requires manual layout: '+nt.name)
    slots={}
    for n in sorted(nodes,key=lambda n:(rank[n.name],n.name)):
        col=rank[n.name];row=slots.get(col,0);slots[col]=row+1
        n.location=(col*380,-row*900);n.width=260;n.hide=False;n.select=False
    bsdf=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    image=next((n for n in nodes if n.type=='TEX_IMAGE'),None)
    if bsdf and image:
        positions={'TEX_IMAGE':(0,0),'SEPARATE_COLOR':(380,-550),'MATH':(760,-550),'MAP_RANGE':(1140,-550),'BSDF_PRINCIPLED':(1520,0),'OUTPUT_MATERIAL':(1900,0)}
        for n in nodes:n.location=positions.get(n.type,n.location)
    elif bsdf and any(n.type=='TEX_NOISE' for n in nodes):
        brick=any(n.type=='TEX_BRICK' for n in nodes)
        positions={'TEX_NOISE':(380,-800 if brick else 0),'TEX_BRICK':(380,0),'VALTORGB':(760,-1400 if brick else 0),'BUMP':(760,-800 if brick else -500),'BSDF_PRINCIPLED':(1140,0),'OUTPUT_MATERIAL':(1520,0)}
        for n in nodes:
            n.location=positions.get(n.type,n.location)
            if n.type=='TEX_COORD':
                target=next((l.to_node for l in nt.links if l.from_node==n),None)
                n.location=(0,-800 if brick and target and target.type=='TEX_NOISE' else 0)
    labels={'TEX_COORD':'坐标输入','TEX_NOISE':'表面纹理','TEX_IMAGE':'原创彩画贴图','VALTORGB':'颜色变化','BUMP':'细微凹凸','TEX_BRICK':'石坪砖缝','SEPARATE_COLOR':'提取色彩通道','MATH':'计算金色差值','MAP_RANGE':'金线金属度','BSDF_PRINCIPLED':'材质表面','OUTPUT_MATERIAL':'最终材质输出','BACKGROUND':'天空背景','OUTPUT_WORLD':'环境输出'}
    for n in nodes:n.label=labels.get(n.type,n.label)
    if bsdf:nt.nodes.active=bsdf
    return {'tree':nt.name,'nodes':len(nodes),'links':len(nt.links),'positions':{n.name:list(n.location) for n in nodes}}

def organize():
    bpy.context.view_layer.update();before=invariant()
    objects=list(bpy.data.objects);routes={o.name:destination(o) for o in objects}
    old=list(bpy.data.collections);root=bpy.data.collections.new('祈年殿 | 建筑模型');bpy.context.scene.collection.children.link(root)
    paths={};counts={}
    for o in objects:
        route=routes[o.name];parent=root
        # Photography and outdoor ground are siblings of the building root.
        if route[0].startswith(('90 |','08 |')):parent=bpy.context.scene.collection
        for depth,label in enumerate(route):
            key=route[:depth+1]
            if key not in paths:
                c=bpy.data.collections.new(label);parent.children.link(c);paths[key]=c
                c.color_tag='COLOR_04' if route[0].startswith('09 |') else 'COLOR_05' if route[0].startswith('03 |') else 'COLOR_03'
            parent=paths[key]
        parent.objects.link(o)
        for c in list(o.users_collection):
            if c!=parent:c.objects.unlink(o)
        counts[' / '.join(route)]=counts.get(' / '.join(route),0)+1
    # Old organizational containers only; objects have already been relinked.
    for c in old:bpy.data.collections.remove(c)
    # Remove suffixes caused by transient collisions with the previous layout.
    for path,c in paths.items():c.name=path[-1]
    root.name='祈年殿 | 建筑模型'
    shaders=[{'owner':name,**layout(nt)} for name,nt in shader_trees()]
    bpy.context.view_layer.update();after=invariant()
    assert before==after,'Render-affecting data unexpectedly changed'
    assert all(len(o.users_collection)==1 for o in objects)
    report={'object_count':len(objects),'collection_count':len(bpy.data.collections),'object_routes':routes,'leaf_counts':counts,'shaders':shaders,'invariant_before':before,'invariant_after':after,'render_data_unchanged':before==after,'single_collection_per_object':True}
    out=os.path.join(ROOT,'output','audit');os.makedirs(out,exist_ok=True)
    with open(os.path.join(out,'scene_organization.json'),'w',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    guide=bpy.data.texts.get('READ ME | 对象树与材质节点') or bpy.data.texts.new('READ ME | 对象树与材质节点')
    guide.clear();guide.write('对象树按台基、殿身、三重檐、匾额、宝顶、简化骨架分组，石坪与摄影照明在根级。每个对象仅归属一个叶集合。集合09可隐藏简化骨架，匾额固定件统一放在匾额集合内。材质节点从左到右排版，连线及材质参数保持原样。在Shader Editor按Home查看全部节点。集合组织不代表真实榫卯或结构受力关系。')
    original=bpy.data.texts.get('READ ME | 模型范围与精度')
    if original:
        content=original.as_string().replace('集合01—08是外观，09为可隐藏的简化承重骨架，90为灯光相机。','对象树按建筑部位分组，09为可隐藏的简化承重骨架，90为灯光相机；详见“READ ME | 对象树与材质节点”。')
        original.clear();original.write(content)
    print('ORGANIZATION PASS',len(objects),'objects',len(paths)+1,'collections',len(shaders),'shader trees',flush=True)
    return report

organize()
if '--save' in sys.argv:bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
