"""Procedural film engine on Blender/Cycles: every frame is a pure function of time."""
import bpy, math, numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion
V = Vector
PI = math.pi
FPS = 24
S = bpy.context.scene

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def lerp(a, b, k): return a+(b-a)*k
def ramp(t, a, b): return clamp((t-a)/(b-a))

# ------------------------------------------------------------ materials
HAZE = (0.42, 0.66, 0.90)
SUN = V((-.30,-.74,.60)).normalized()
_cel = None
def cel_group():
    """Two-tone anime shading done in emission: key light, hard rim, stepped specular, one stepped FX light, haze."""
    global _cel
    if _cel: return _cel
    g = bpy.data.node_groups.new('Cel', 'ShaderNodeTree'); N, L = g.nodes, g.links; I = g.interface
    for n, t, d in (('Color','NodeSocketColor',(1,1,1,1)),('Shade','NodeSocketColor',(.46,.42,.68,1)),('Emit','NodeSocketFloat',0),('Metal','NodeSocketFloat',0),('Fog','NodeSocketFloat',1),('Bias','NodeSocketFloat',0)):
        k = I.new_socket(n, in_out='INPUT', socket_type=t); k.default_value = d
    I.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); geo = N.new('ShaderNodeNewGeometry')
    def vm(op, a, b=None, out=0):
        n = N.new('ShaderNodeVectorMath'); n.operation = op
        for i, q in enumerate((a, b)):
            if q is None: continue
            if isinstance(q, (tuple, Vector)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[1] if op in ('DOT_PRODUCT','LENGTH','DISTANCE') else n.outputs[0]
    def mt(op, a, b=0.):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((a, b)):
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, b, mode='MIX'):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_result = False
        for i, q in ((0, f), (6, a), (7, b)):
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            elif isinstance(q, tuple): n.inputs[i].default_value = (*q, 1)
            else: L.new(q, n.inputs[i])
        return n.outputs[2]
    nr = geo.outputs['Normal']; ndl = vm('DOT_PRODUCT', nr, SUN); lit = mt('GREATER_THAN', mt('ADD', ndl, gi.outputs['Bias']), .02)
    col = gi.outputs['Color']; c = mix(lit, mix(1., col, gi.outputs['Shade'], 'MULTIPLY'), col)
    ndv = vm('DOT_PRODUCT', nr, geo.outputs['Incoming'])
    hv = N.new('ShaderNodeVectorMath'); hv.operation = 'NORMALIZE'; L.new(vm('ADD', geo.outputs['Incoming'], SUN), hv.inputs[0])
    sp = vm('DOT_PRODUCT', nr, hv.outputs[0]); m = gi.outputs['Metal']
    c = mix(mt('MULTIPLY', m, mt('GREATER_THAN', sp, .90)), c, mix(.55, col, (1,.95,.8)))
    c = mix(mt('MULTIPLY', m, mt('GREATER_THAN', sp, .985)), c, (1,1,.95))
    band = mt('MULTIPLY', mt('MULTIPLY', m, mt('LESS_THAN', ndl, -.45)), .5); c = mix(band, c, (.35,.55,.8))
    # FX light, updated per frame
    lp = N.new('ShaderNodeCombineXYZ'); lp.name = 'fxpos'; lc = N.new('ShaderNodeRGB'); lc.name = 'fxcol'; lr = N.new('ShaderNodeValue'); lr.name = 'fxrad'
    dv = vm('SUBTRACT', lp.outputs[0], geo.outputs['Position']); dn = vm('NORMALIZE', dv); near = mt('LESS_THAN', vm('LENGTH', dv), lr.outputs[0])
    f = mt('MULTIPLY', near, mt('GREATER_THAN', vm('DOT_PRODUCT', nr, dn), .25)); c = mix(mt('MULTIPLY', f, .5), c, mix(1., mix(.5, col, (1,1,1)), lc.outputs[0], 'MULTIPLY'))
    cd = N.new('ShaderNodeCameraData'); mr = N.new('ShaderNodeMapRange'); mr.name = 'fog'; L.new(cd.outputs['View Distance'], mr.inputs[0])
    mr.inputs[1].default_value = 18; mr.inputs[2].default_value = 230; mr.inputs[4].default_value = .72
    e = gi.outputs['Emit']; c2 = mix(mt('MINIMUM', e, 1.), c, col); st = mt('ADD', 1., e)
    fg = mt('MULTIPLY', mr.outputs[0], gi.outputs['Fog']); em = N.new('ShaderNodeEmission'); L.new(mix(fg, c2, HAZE), em.inputs[0]); L.new(st, em.inputs[1])
    L.new(em.outputs[0], go.inputs[0]); _cel = g; return g
def set_fx_light(pos, rad, col):
    n = cel_group().nodes
    for i in range(3): n['fxpos'].inputs[i].default_value = pos[i]
    n['fxrad'].outputs[0].default_value = rad; n['fxcol'].outputs[0].default_value = (*col, 1)
class Cel:
    """mimics the few Principled sockets the scene code links into"""
    def __init__(s, m):
        nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); s.n = nt.nodes.new('ShaderNodeGroup'); s.n.node_tree = cel_group()
        nt.links.new(s.n.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
def mat(name, color=(.8,.8,.8), rough=.5, metal=0, emit=0, ecol=None, attr=False, fog=True, coat=0, shade=None, bias=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = Cel(m).n; n.name = 'cel'
    n.inputs['Color'].default_value = (*(ecol or color), 1); n.inputs['Emit'].default_value = emit; n.inputs['Metal'].default_value = metal
    n.inputs['Fog'].default_value = float(fog)
    n.inputs['Bias'].default_value = bias
    if shade: n.inputs['Shade'].default_value = (*shade, 1)
    if attr:
        a = m.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; m.node_tree.links.new(a.outputs['Color'], n.inputs['Color'])
    return m

def glow_mat(name, color, strength, edge=False, alpha=1.):
    """Emissive; edge=True gives a transparent fresnel shell."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links; N.remove(N['Principled BSDF'])
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = strength
    out = N['Material Output']
    if edge or alpha < 1:
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
        if edge:      # drawn aura: solid rim band, almost clear middle
            lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
            g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .72; L.new(lw.outputs['Facing'], g.inputs[0])
            mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = 1; mu.inputs[2].default_value = 0
            L.new(g.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], mx.inputs[0])
        L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    else: L.new(em.outputs[0], out.inputs[0])
    return m

# ------------------------------------------------------------ mesh helpers
def mesh(name, v, f, mats=(), smooth_=True, midx=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f]); me.update()
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [smooth_]*len(me.polygons))
    if midx is not None: me.polygons.foreach_set('material_index', np.asarray(midx, 'i'))
    return me
def obj(name, me, coll=None):
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o

def sph(r=(1,1,1), c=(0,0,0), n=20, m=12, pw=1.):
    v = []; f = []
    for i in range(m+1):
        a = PI*i/m
        for j in range(n):
            b = 2*PI*j/n
            p = np.array([math.sin(a)*math.cos(b), math.sin(a)*math.sin(b), math.cos(a)])
            p = np.sign(p)*np.abs(p)**pw
            v.append(p*np.array(r)+np.array(c))
    for i in range(m):
        for j in range(n):
            f.append((i*n+j, (i+1)*n+j, (i+1)*n+(j+1)%n, i*n+(j+1)%n))
    return v, f
def sm(prof, k=4):
    """round a lathe profile with a Catmull-Rom spline"""
    p = [np.array(q, float) for q in prof]; p = [2*p[0]-p[1]]+p+[2*p[-1]-p[-2]]; o = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for j in range(k): t = j/k; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o.append(p[-2]); return [(max(float(r), .004), float(z)) for r, z in o]
def lathe(prof, n=24, sx=1, sy=1, c=(0,0,0)):
    v = [(r*math.cos(2*PI*j/n)*sx+c[0], r*math.sin(2*PI*j/n)*sy+c[1], z+c[2]) for r, z in prof for j in range(n)]
    f = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]
    return v, f
def tube(pts, rad, n=10):
    pts = [np.array(p, float) for p in pts]; v = []; f = []
    for i, p in enumerate(pts):
        d = pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]; d = d/np.linalg.norm(d)
        a = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
        for j in range(n):
            q = 2*PI*j/n; v.append(p+rad[i]*(a*math.cos(q)+b*math.sin(q)))
    f = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(len(pts)-1) for j in range(n)]
    f += [tuple(range(n))[::-1], tuple(range((len(pts)-1)*n, len(pts)*n))]
    return v, f
def box(a, b):
    (x, y, z), (X, Y, Z) = a, b
    return [(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)], \
           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def join(parts):
    """parts: [((v,f),mat_index)]"""
    v = []; f = []; mi = []
    for (a, b), m in parts:
        o = len(v); v += [tuple(p) for p in a]; f += [tuple(i+o for i in q) for q in b]; mi += [m]*len(b)
    return v, f, mi

# ------------------------------------------------------------ motion-blurred rigid objects
class Dyn:
    all = []
    def __init__(s, name, me): s.o = obj(name, me); s.m = None; Dyn.all.append(s)
    def set(s, i, m): s.m = m
    def flush(s):
        s.o.hide_render = s.m is None
        if s.m is not None: s.o.matrix_world = s.m
        s.m = None

# ------------------------------------------------------------ vertex-animated meshes with velocity blur
class Soft:
    all = []
    def __init__(s, name, me): s.me = me; s.o = obj(name, me); s.n = len(me.vertices); s.p = None; s.last = None; Soft.all.append(s)
    def set(s, i, p): s.p = p
    def flush(s):
        s.o.hide_render = s.p is None
        if s.p is not None:
            a = np.asarray(s.p, 'f')
            if s.last is None or not np.array_equal(a, s.last): s.me.vertices.foreach_set('co', a.ravel()); s.me.update(); s.o.update_tag(); s.last = a.copy()
        s.p = None

def rotv(ax, ang, v):
    """Rodrigues, v:(n,k,3) ax:(n,3) ang:(n,)"""
    c = np.cos(ang)[:, None, None]; s = np.sin(ang)[:, None, None]; a = ax[:, None, :]
    return v*c+np.cross(np.broadcast_to(a, v.shape), v)*s+a*(v*a).sum(-1, keepdims=True)*(1-c)

class Batch(Soft):
    """N copies of a template in one mesh, with per-instance colour."""
    def __init__(s, name, tv, tf, N, mt, smooth_=True):
        s.N = N; s.tv = np.array(tv, float); k = len(tv); s.k = k
        v = np.tile(s.tv, (N, 1)); f = [tuple(i+j*k for i in q) for j in range(N) for q in tf]
        me = mesh(name, v, f, [mt], smooth_)
        me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); super().__init__(name, me)
        s.items = []
    def add(s, i, pos, scale, ax, ang, col): s.items.append((pos, scale, ax, ang, col))
    def flush(s):
        if s.items:
            P, C, A, G, K = (np.concatenate(q)[:s.N] for q in zip(*s.items))
            if getattr(s, 'cam', None) is not None:      # keep the lens clear of smoke and debris
                gap = np.linalg.norm(P-np.array(s.cam), axis=1)-1.4*C.max(1); C = C*np.clip((gap-s.clear)/1.2, 1e-4, 1)[:, None]
            v = rotv(A, G, s.tv[None]*C[:, None, :])+P[:, None, :]
            full = np.full((s.N, s.k, 3), -500.); full[:len(P)] = v; s.p = full.reshape(-1, 3)
            full = np.zeros((s.N, s.k, 4), 'f'); full[:len(K), :, :3] = K[:, None, :]; full[..., 3] = 1
            s.me.attributes['col'].data.foreach_set('color', full.ravel())
        s.items = []; super().flush()

def unit(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)

# ------------------------------------------------------------ easing tracks
def track(keys, t):
    """keys: [(time, dict, ease)] -> interpolated dict. ease: s smooth, i accelerate, o decelerate, l linear"""
    if t <= keys[0][0]: return {n: np.array(v, float) for n, v in keys[0][1].items()}
    for (a, A, _), (b, B, e) in zip(keys, keys[1:]):
        if t < b:
            k = (t-a)/(b-a)
            k = {'s': smooth(k), 'i': k**2.5, 'o': 1-(1-k)**2.5, 'l': k}[e]
            return {n: (np.array(A[n], float)*(1-k)+np.array(B[n], float)*k) for n in A}
    return {n: np.array(v, float) for n, v in keys[-1][1].items()}
