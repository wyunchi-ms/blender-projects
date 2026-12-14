"""Offscreen GPU review render. See MOVIE.md for use."""
from pathlib import Path
import sys,json,time,subprocess,os,math
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'.venv/preview'))
import moderngl as gl
import cv2
rush='--rush' in sys.argv
if rush:sys.argv.remove('--rush')
folder=root/'.venv'/('rush' if rush else 'ride')
out=root/'output/cinema'
meta=json.loads((folder/'scene.json').read_text(encoding='utf-8'))
models=meta['models']
fps=meta['fps']
ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'],flush=True)
W,H=1280,720
ss=int(os.getenv('AA','1'))
res=(W*ss,H*ss)
def shader(name):
    return Path(__file__).with_name(name+'.glsl').read_text(encoding='utf8')
main=ctx.program(vertex_shader=shader('scene'),fragment_shader=shader('surface'))
post=ctx.program(vertex_shader=shader('fullscreen'),fragment_shader=shader('atmosphere'))
quad=ctx.vertex_array(post,[])
colors=np.zeros((48,3),'f')
for j,(n,c) in enumerate(meta['materials']):colors[j]=c
for i,c in {4:(.018,.054,.062),7:(.24,.027,.009),10:(.009,.054,.061),11:(.41,.15,.035),12:(.42,.26,.112),13:(.65,.56,.33),15:(.017,.17,.186),16:(.283,.196,.083),17:(.009,.11,.13),25:(.009,.098,.107),33:(.633,.313,.068),37:(.38,.49,.481)}.items():
    colors[i]=c
main['palette'].write(colors.tobytes())
nr=np.random.default_rng(568)
def fbm(n):
    a=np.zeros((512,512),'f')
    for i in range(7):
        size=min(512,n*2**i)
        small=nr.standard_normal((size,size),dtype=np.float32)
        scale=512/size
        enlarged=cv2.resize(np.pad(small,2,mode='wrap'),None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
        border=round(2*scale)
        a+=enlarged[border:border+512,border:border+512]*(.64**i)
    return np.clip(a*.169+.5,0,1)
noise=ctx.texture((512,512),3,(np.stack([fbm(8),fbm(16),fbm(4)],axis=2)*255).astype('u1').tobytes())
noise.build_mipmaps()
noise.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
noise.use(1)
for prog in (main,post):prog['textureMap']=1
color=ctx.texture(res,4,dtype='f2')
color.repeat_x=color.repeat_y=False
target=ctx.framebuffer([color],ctx.depth_renderbuffer(res))
fb=ctx.framebuffer([ctx.renderbuffer(res,components=4)])
def load(n):return np.load(folder/(n+'.npy'))
cam=load('camera')
speed=np.linalg.norm(np.gradient(cam[:,:3,3],axis=0),axis=1)*fps
speed=np.clip(speed/92,0,1)
wave=load('wave') if (folder/'wave.npy').exists() else np.zeros(len(cam))
static=load('static')
dyn=load('dyn')
idx,ani,row=np.array(meta['objects']).T
trans=np.empty((len(idx),4,4),'f')
trans[ani==0]=static[row[ani==0]]
moving=np.where(ani==1)[0]
trans[moving]=dyn[0,row[moving]]
centers=np.asarray([m[1] for m in models],'f')[idx]
half=np.asarray([m[2] for m in models],'f')[idx]
def getbounds(which):
    v=trans[which]
    return (v[:,:3,:3]@centers[which,:,None])[:,:,0]+v[:,:3,3],(np.abs(v[:,:3,:3])@half[which,:,None])[:,:,0]
mid,rad=getbounds(slice(None))
types=np.array([m[0] for m in models])[idx]
trees=types=='崖松'
mount=types=='嶙峋'
pagoda=types=='琉璃阁'
maxdist=np.full(len(types),350,'f')
maxdist[mount]=602
maxdist[trees]=152
maxdist[types=='镜湖']=4000
maxdist[types=='浮石']=207
# Per-mesh instancing. Distant cliff meshes reuse every second or third edge.
draw={}
def grid(k,nz,step):
    a=np.arange(0,k,step)
    b=np.append(np.arange(0,nz,step),nz)
    rows=(b[:,None]*k+a).astype('i')
    x=rows[:-1];y=np.roll(x,-1,axis=1)
    z=rows[1:];q=np.roll(z,-1,axis=1)
    return np.stack([x,y,z,y,q,z],axis=-1).reshape(-1,3)
counts=np.bincount(idx)
for i,(kind,center,radius,n) in enumerate(models):
    arr=load(f'v{i}')
    faces=load(f'i{i}')
    mode=1 if kind in ('流萤','接引') else 2 if kind=='云龙' else 0
    variants=[faces]
    if kind=='嶙峋':
        k={77064:228,9272:76,1344:32}[n]
        nz=len(arr)//k-1
        variants=[grid(k,nz,d) for d in ({228:(2,4),76:(1,3),32:(1,2)}[k])]
    elif kind=='崖松':
        # Keep branch structure close up; sample needle clusters at distance.
        variants=[faces[::3],faces[::13]]
    buf=ctx.buffer(arr.tobytes())
    inst=ctx.buffer(reserve=int(counts[i])*64,dynamic=True)
    for k,t in enumerate(variants):
        vao=ctx.vertex_array(main,[(buf,'3f 3f 1f','p','n','index'),(inst,'16f /i','model')],ctx.buffer(t.astype('i').tobytes()))
        draw[i+len(models)*k]=(vao,inst,mode,len(t))
print('geometry loaded',flush=True)
width=18/meta['lens'];height=width*H/W
proj=np.array([[1/width,0,0,0],[0,1/height,0,0],[0,0,-1.00012,-.12],[0,0,-1,0]],'f')
proj[1,1]*=-1
post['img']=0
def ease(a,b,v):
    x=max(0.,min(1.,(v-a)/(b-a)));return x*x*(3-2*x)
def render(frame, *, output=None, include=None, state_override=None, flash_enabled=True):
    t=frame/fps
    state=cam[frame] if state_override is None else state_override
    eye=state[:3,3]
    mat=proj@np.linalg.inv(state)
    rays=state[:3,:3]@np.diag(np.array([width,-height,-1],'f'))
    main['screen'].write(mat.T.tobytes())
    post['rays'].write(rays.T.tobytes())
    if rush:
        flash=1-ease(.029,.294,min(abs(t-cut) for cut in (22,51,70,96)))
        realm=1 if 22<=t<51 else 2 if 70<=t<96 else 0
        thunder=ease(67,71,t)*.62+ease(95,99,t)*.38-ease(105,110,t)
        for k,vv in [('portal',flash if flash_enabled else 0.),('velocity',float(speed[frame])),('realm',realm)]:post[k].value=vv
    for prog in (main,post):
        for n,x in [('tm',t),('eye',tuple(eye)),('storm',thunder if rush else ease(81,92,t)*(1-ease(101,109,t))),('dusk',ease(103,111,t))]:
            if n in prog:prog[n].value=x
    main['wave'].value=float(2*wave[frame]-1)
    trans[moving]=dyn[frame,row[moving]]
    mid[moving],rad[moving]=getbounds(moving)
    planes=np.stack([mat[3]+mat[0],mat[3]-mat[0],mat[3]+mat[1],mat[3]-mat[1],mat[3]])
    # Test all bounding boxes against the eye frustum, including wide turns.
    test=mid@planes[:,:3].T+planes[:,3]+rad@np.abs(planes[:,:3]).T
    delta=mid-eye
    dist=np.sqrt(np.sum(delta**2,1))
    near=np.maximum(0,np.abs(delta)-rad)
    visible=np.all(test>=-1.,axis=1)&(np.sum(near**2,1)<maxdist**2)
    if include is not None:visible &= include
    far=(trees&(dist>39))|(mount&(dist>107))
    v=np.flatnonzero(visible)
    ids=idx[v]+far[v]*len(models)
    order=ids.argsort();v=v[order]
    unique,offset,counts=np.unique(ids[order],return_index=True,return_counts=True)
    xform=trans[v].transpose(0,2,1).copy()
    target.use();target.clear(0.,0.,0.,2048.)
    ctx.enable(gl.DEPTH_TEST)
    tris=0
    for j in dist[v[offset]].argsort():
        key=unique[j];a=offset[j];ct=int(counts[j])
        vao,ib,mode,n=draw[key]
        main['kind']=mode
        ib.write(xform[a:a+ct])
        vao.render(instances=ct)
        tris+=ct*n
    ctx.disable(gl.DEPTH_TEST)
    (fb if output is None else output).use()
    color.use(0)
    quad.render(vertices=3)
    if output is not None:return tris
    raw=fb.read(components=4,alignment=1)
    if ss>1:
        raw=cv2.resize(np.frombuffer(raw,np.uint8).reshape(H*ss,W*ss,4),(W,H),interpolation=cv2.INTER_AREA).tobytes()
    return raw,tris
def proof(seconds):
    for t in seconds:
        start=time.monotonic()
        raw,n=render(int(t*fps))
        cv2.imwrite(str(out/f'draft_rush{t}.png' if rush else out/f'draft_screen{t}.png'),cv2.cvtColor(np.frombuffer(raw,np.uint8).reshape(H,W,4),cv2.COLOR_RGBA2BGR))
        print(t,n,round(time.monotonic()-start,3),flush=True)
def movie(path=None, draw_frame=render):
    if path is None:path=out/('Rush_720p60_Silent.mp4' if rush else 'Nine_Skies_720p_Silent.mp4')
    args=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','rgba',
          '-s',f'{W}x{H}','-r',str(fps),'-i','pipe:0','-an','-vf',
          'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
          '-c:v','libx264','-crf','18' if rush else '16','-threads','5','-preset','veryfast','-movflags','+faststart',str(path)]
    pipe=subprocess.Popen(args,stdin=subprocess.PIPE,bufsize=4*W*H*2)
    start=time.monotonic()
    try:
        for i in range(len(cam)):
            raw,n=draw_frame(i)
            pipe.stdin.write(raw)
            if i%90==0:print('Frame',i,'of',len(cam),'elapsed',round(time.monotonic()-start,1),'s',flush=True)
    finally:
        pipe.stdin.close()
        if pipe.wait():raise RuntimeError('Video encoding failed')
    print('Finished',path,flush=True)
if __name__=='__main__':
    if sys.argv[1:] == ['movie']:movie()
    else:proof([float(t) for t in sys.argv[1:]])
