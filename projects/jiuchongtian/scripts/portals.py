"""Two live camera passes plus a perspective tunnel for the Rush review."""
import sys
sys.argv.insert(1, '--rush')
import movie as m
from movie import np, cv2, ctx, fps, W, H, out

cuts = (22, 51, 70, 96)
lead, tail = 1.6, 1.3
program = ctx.program(vertex_shader=m.shader('fullscreen'), fragment_shader=m.shader('portals'))
quad = ctx.vertex_array(program, [])
def layer():
    tex = ctx.texture(m.res, 4)
    tex.repeat_x = tex.repeat_y = False
    return tex, ctx.framebuffer([tex])

src, near_scene = layer()
dst, far_scene = layer()
blade = m.types == '青霜'
gates = np.flatnonzero(np.isin(m.types, ['星门','乾坤轮']))
# A dedicated object matte keeps the camera-mounted sword, down to the gold inlay.
stable, blade_scene = layer()
m.render(0, output=blade_scene, include=blade)
depth = np.frombuffer(m.color.read(), dtype=np.float16).reshape(*m.res[::-1],4)[:,:,3]
mask = ctx.texture(m.res, 1, ((depth < 100)*255).astype('u1').tobytes())
for unit, (name, tex) in enumerate([('depthRGB',m.color), ('noiseMap',m.noise),
                                     ('before',src), ('beyond',dst), ('sword',mask), ('stableBlade',stable)]):
    program[name] = unit
    tex.use(unit)
def gate_matrix(j, frame):
    return m.dyn[frame,m.row[j]] if m.ani[j] else m.static[m.row[j]]

def nearest(frame):
    return min(gates, key=lambda j: np.linalg.norm(gate_matrix(j, frame)[:3,3]-m.cam[frame,:3,3]))

entrances = [nearest(t*fps-1) for t in cuts]
def portal_frame(f):
    k = min(range(len(cuts)), key=lambda i: abs(f-cuts[i]*fps))
    cut = cuts[k]*fps
    dt = (f-cut)/fps
    if not -lead < dt < tail:
        return m.render(f)
    # Intersect the actual animated gate plane in local coordinates.
    a = min(f,cut-round(.22*fps))
    view = m.cam[a]
    world = gate_matrix(entrances[k], a)
    gate = np.linalg.inv(world)@view
    rays = gate[:3,:3]@np.diag([m.width,-m.height,-1])
    q = view[:3,:3].T@(world[:3,3]-view[:3,3])
    program['basis'].write(rays.T.astype('f').tobytes())
    program['origin'].value = tuple(gate[:3,3])
    program['center'].value = (.5-.5*q[0]/q[2]/m.width, .5+.5*q[1]/q[2]/m.height)
    program['dt'].value = dt
    program['realm'].value = k
    # Interpolate subframes before arrival. Hermite timing matches the original
    # camera, both position and first derivative, at the end of the exit.
    match = 1.02
    u = (dt+lead)/(lead+match)
    offset = match*u*u*(3-2*u) + (lead+match)*u*u*(u-1) if dt < match else dt
    x = cut + offset*fps
    i = int(x)
    state = m.cam[i] + (m.cam[i+1]-m.cam[i])*(x-i)
    n = m.render(round(x),output=far_scene,include=~blade,state_override=state,flash_enabled=False)
    n += m.render(f,output=near_scene,flash_enabled=False)
    m.fb.use()
    m.color.use(0)
    quad.render(vertices=3)
    raw = m.fb.read(components=4,alignment=1)
    if m.ss>1:
        raw = cv2.resize(np.frombuffer(raw,np.uint8).reshape(*m.res[::-1],4),(W,H),
                         interpolation=cv2.INTER_AREA).tobytes()
    return raw,n

def proof():
    rows=[]
    for t in cuts:
        row=[]
        for d in [-1.12,-.63,-.3,0,.48,.85,1.2]:
            raw,_=portal_frame(round((t+d)*fps))
            img=cv2.cvtColor(np.frombuffer(raw,np.uint8).reshape(H,W,4),cv2.COLOR_RGBA2BGR)
            if d==0 or (t==22 and d in (-.63,.85)):
                cv2.imwrite(str(out/f'draft_portal{t}_{d}.png'),img)
            row.append(cv2.resize(img,(256,144),interpolation=cv2.INTER_AREA))
        rows.append(np.hstack(row))
    cv2.imwrite(str(out/'draft_portals.png'),np.vstack(rows))

if __name__=='__main__':
    if sys.argv[1:]==['movie']:
        m.movie(out/'Rush_Portal_720p60_Silent.mp4',portal_frame)
    else:
        proof()
