"""City, destructible buildings, deformable street, effects."""
from engine import *
rng0 = np.random.RandomState(11)

def facade_mat(name, wall, frame, lit=.35):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; b = Cel(m).n
    uv = N.new('ShaderNodeUVMap'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sx.inputs[0])
    def math_(op, a, c=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((a, c)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    u = math_('DIVIDE', sx.outputs[0], 2.); v = math_('DIVIDE', sx.outputs[1], 3.2)
    fu = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', u), .5)); fv = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', v), .5))
    win = math_('MULTIPLY', math_('LESS_THAN', fu, .30), math_('LESS_THAN', fv, .33))
    fra = math_('MULTIPLY', math_('LESS_THAN', fu, .37), math_('LESS_THAN', fv, .385))
    mul = math_('MULTIPLY', win, math_('MAXIMUM', math_('GREATER_THAN', fu, .02), 0))
    cb = N.new('ShaderNodeCombineXYZ'); L.new(math_('FLOOR', u), cb.inputs[0]); L.new(math_('FLOOR', v), cb.inputs[1])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'; L.new(cb.outputs[0], wn.inputs['Vector'])
    on = math_('MULTIPLY', mul, math_('LESS_THAN', wn.outputs['Value'], lit))
    def mix(f, a, c):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; L.new(f, n.inputs[0])
        for i, q in ((6, a), (7, c)):
            if isinstance(q, tuple): n.inputs[i].default_value = (*q, 1)
            else: L.new(q, n.inputs[i])
        return n.outputs[2]
    L.new(mix(mul, mix(fra, wall, frame), mix(on, mix(math_('LESS_THAN', math_('FRACT', math_('DIVIDE', math_('ADD', sx.outputs[0], sx.outputs[1]), 3.1)), .3), (.07,.2,.36), (.3,.55,.75)), (.75,.88,.95))), b.inputs['Color'])
    return m

PAL = [((.72,.27,.18),(.9,.8,.66)),((.86,.66,.42),(.95,.88,.74)),((.36,.55,.62),(.85,.9,.88)),((.84,.80,.72),(.5,.42,.4)),((.66,.36,.38),(.92,.8,.7)),((.52,.54,.70),(.85,.85,.92))]

def grid_block(x0, x1, y0, y1, h, cell, seed, jit):
    """hex cells filling the box: verts (n,8,3); uv + outside flag per face"""
    r = np.random.RandomState(seed); w = (x1-x0, y1-y0, h)
    n = [max(1, int(round(a/cell))) for a in w]
    X, Y, Z = np.meshgrid(*[np.arange(k+1) for k in n], indexing='ij')
    G = np.stack([X/n[0]*w[0]+x0, Y/n[1]*w[1]+y0, Z/n[2]*h], -1).astype(float)
    J = (r.rand(*G.shape)-.5)*cell*jit
    J[0,:,:,0] = J[-1,:,:,0] = 0; J[:,0,:,1] = J[:,-1,:,1] = 0; J[:,:,0,2] = J[:,:,-1,2] = 0
    G += J; out = []; ext = []
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                if 0 < i < n[0]-1 and 0 < j < n[1]-1 and k < n[2]-1 and (i+j+k) % 2: continue
                out.append([G[i,j,k],G[i+1,j,k],G[i+1,j+1,k],G[i,j+1,k],G[i,j,k+1],G[i+1,j,k+1],G[i+1,j+1,k+1],G[i,j+1,k+1]])
                ext.append([False, False, j == 0, i == n[0]-1, j == n[1]-1, i == 0])
    return np.array(out), np.array(ext)
FACES = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

class Building:
    """whole=True: a plain block. Destructible ones are always built from fitted fragments."""
    def __init__(s, id, x0, x1, y0, y1, h, pal, conc, cell=None):
        s.b = (x0, x1, y0, y1, h); s.c = np.array([(x0+x1)/2, (y0+y1)/2, 0]); s.des = cell is not None
        if s.des: v8, ext = grid_block(x0, x1, y0, y1, h, cell, id, .55)
        else: v8, ext = np.array([box((x0,y0,0),(x1,y1,h))[0]], float), np.array([[False,False,True,True,True,True]])
        n = len(v8); f = [tuple(q+i*8 for q in F) for i in range(n) for F in FACES]
        mi = np.where(ext.ravel(), 0, 1)
        me = mesh(f'bld{id}', v8.reshape(-1,3), f, [pal, conc], False, mi)
        uv = np.zeros((n, 6, 4, 2))
        for k, F in enumerate(FACES):
            p = v8[:, F]; uv[:, k, :, 0] = (p[..., 0]-x0 if k in (2, 4) else p[..., 1]-y0)+(id*13+k*3)*14; uv[:, k, :, 1] = p[..., 2]
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype('f').ravel())
        s.v = v8; s.cen = v8.mean(1); r = np.random.RandomState(id+500)
        s.r = r.rand(n, 8); s.n = n
        s.cap = None
        if s.des: s.d = Soft(f'bld{id}s', me); s.state = 'x'
        else: obj(f'bld{id}', me)
        w = .35
        cap = [(box((x0-w,y0-w,h-.5),(x1+w,y1+w,h+.35)),0),(box((x0-w*.6,y0-w*.6,4.1),(x1+w*.6,y1+w*.6,4.5)),0)]
        if h > 20: cap.append((box((x0-w*.6,y0-w*.6,h*.55),(x1+w*.6,y1+w*.6,h*.55+.35)),0))
        q = np.random.RandomState(id); cx, cy = x0+2+q.rand()*(x1-x0-5), y0+3+q.rand()*(y1-y0-6)
        if id % 3 == 0:
            cap += [(lathe([(.01,h+1.6),(1.5,h+1.6),(1.5,h+4),(.01,h+5.2)],12,c=(cx,cy,0)),1)]+[(box((cx+a-.1,cy+b-.1,h),(cx+a+.1,cy+b+.1,h+1.7)),1) for a in (-1,1) for b in (-1,1)]
        elif id % 3 == 1: cap += [(box((cx,cy,h),(cx+2.6,cy+2.2,h+1.8)),0),(box((cx+3,cy,h),(cx+3.1,cy+.1,h+6)),1)]
        else: cap += [(box((cx,cy,h),(cx+3.4,cy+3,h+2.8)),0)]
        vv, ff, mm = join(cap); s.cap = obj(f'cap{id}', mesh(f'cap{id}', vv, ff, [conc, bpy.data.materials['metal']], False, mm))
    def set(s, i, st):
        """st None: intact; else (mode, t, params)"""
        if not s.des: return
        s.cap.hide_render = st is not None
        if st is None: s.d.set(i, s.v.reshape(-1, 3)); return
        mode, t, p = st; c = s.cen; r = s.r; n = s.n; x0, x1, y0, y1, h = s.b
        if mode == 'burst':      # punched through at p['at'] along p['dir'], hole radius p['r']
            d = c-np.array(p['at']); ax = unit(np.array(p['dir'], float)); al = d@ax; pr = np.linalg.norm(d-al[:, None]*ax, axis=1)
            hit = pr < p['r']*(1+.5*r[:, 0]); t0 = np.maximum(al, 0)/p['sp']+pr*.02
            vel = ax*(6+16*r[:, 1:2])*p.get('f', 1)+unit(d-al[:, None]*ax)*(2+7*r[:, 2:3])+np.array([0,0,3])*r[:, 3:4]
            back = (al < 1.8)[:, None]; vel = np.where(back, vel*[1,1,1]-ax*(16*r[:, 4:5]+5), vel)
            t0 = np.where(hit, t0, 1e9)
            if 'fall' in p:       # the storeys above lose support and the whole block pancakes
                t0 = np.minimum(t0, p['fall']+(c[:, 2]/h)*.0+.5*r[:, 5]+np.abs(c[:, 2]-p['at'][2])/28)
                vel = np.where(hit[:, None], vel, (r[:, 5:8]-.5)*[7,7,2]+ax*p.get('lean', 0))
        elif mode == 'collapse': # pushed over from p['at']
            d = c-np.array(p['at']); D = np.linalg.norm(d[:, :2], axis=1); t0 = p.get('t0', 0)+D/p['sp']+c[:, 2]/60+.25*r[:, 0]
            out = unit(d*[1,1,0]); vel = out*(p.get('f', 8)*(.4+r[:, 1:2]))+(r[:, 2:5]-.5)*6+np.array([0,0,p.get('up', 6)])*r[:, 5:6]
        elif mode == 'topple':   # everything above p['z'] rotates off as one slab, then crumbles
            z = p['z']; ax = unit(np.array(p['dir'], float)); top = c[:, 2] > z+1.5*(r[:, 0]-.5)
            d = c-np.array(p['at']); near = np.linalg.norm(d, axis=1) < p['r']*(1+.4*r[:, 1])
            tt = max(t, 0); a = min(.5*tt*tt*.9, 1.7); piv = s.c+ax*(x1-x0)*.4+np.array([0,0,z])
            k = np.cross([0,0,1], ax); kk = np.tile(k, (n, 1)); drop = np.array([0,0,-1])*max(0, tt-.5)**2*5
            V2 = np.where(top[:, None, None], rotv(kk, np.full(n, a), s.v-piv)+piv+drop, s.v)
            crumble = np.maximum(tt-.5*r[:, 2]-.5, 0)*top
            V2 = V2+((r[:, 3:6]-.5)*[9,9,7])[:, None]*crumble[:, None, None]
            vel = unit(d)*(5+13*r[:, 6:7])+ax*9; tn = tt
            cc = c+vel*tn-np.array([0,0,5.5])*tn*tn
            V3 = rotv(unit(r[:, 0:3]-.5), tn*6*r[:, 7], s.v-c[:, None])*(.75)+cc[:, None]
            if t > 0: V2 = np.where(near[:, None, None], V3, V2)
            s.d.set(i, V2.reshape(-1, 3)); return
        tau = np.maximum(t-t0, 0); g = 13.; half = .7
        tl = (vel[:, 2]+np.sqrt(vel[:, 2]**2+2*g*np.maximum(c[:, 2]-half, 0)))/g
        pile = half+1.6*r[:, 6]*np.exp(-((c[:, 0]-s.c[0])**2+(c[:, 1]-s.c[1])**2)/60)
        air = np.minimum(tau, tl); sl = np.maximum(tau-tl, 0)
        pos = c+vel*air[:, None]-np.array([0,0,.5*g])*(air**2)[:, None]+vel*[1,1,0]*((1-np.exp(-4*sl))/4*.6)[:, None]
        pos[:, 2] = np.where(tau > tl, pile, np.maximum(pos[:, 2], np.minimum(c[:, 2], half)))
        ang = (air+.12*(1-np.exp(-5*sl)))*(1+5*r[:, 7])
        shr = 1-.22*smoothA(tau/.5)
        s.d.set(i, (rotv(unit(r[:, 1:4]-.5), ang, s.v-c[:, None])*shr[:, None, None]+pos[:, None]).reshape(-1, 3))
def smoothA(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)

CARS = [(-16,-7.4,0),(-6,7.4,1),(5,-7.6,2),(12,7.5,3),(24,7.4,0),(-28,7.4,2),(27,-7.4,1),(-37,-7.4,3),(40,7.4,2)]
class City:
    def __init__(s):
        metal = mat('metal',(.25,.27,.32),.45,.6); conc = mat('concrete',(.66,.60,.54),.9); s.conc = conc
        pals = [facade_mat(f'fac{i}', *p) for i, p in enumerate(PAL)]
        s.B = {}; k = 0; r = rng0
        # the four hero blocks come first; everything within reach of the finale is also destructible
        for row, (y0, y1, hs) in enumerate([(11,21,(13,24)),(-21,-11,(13,24)),(42,54,(24,44)),(-46,-34,(22,38)),(70,84,(40,70))]):
            step = 14 if row < 2 else 17 if row < 4 else 24
            for j in range(-6, 7):
                x0 = j*step-6.; x1 = x0+step-2; h = 3.2*round((hs[0]+r.rand()*(hs[1]-hs[0]))/3.2); cell = None; name = k
                if row == 0 and j == 0: name, h, cell = 'B1', 22.4, 2.0
                if row == 2 and j in (0, 1): h = 19.2
                if row == 2 and j == 2: name, h, cell = 'T', 48., 2.6
                if row < 2 and abs(j) <= 2 and name != 'B1': cell = 2.7
                s.B[name] = Building(k, x0, x1, y0, y1, h, pals[(k*5+j) % 6 if name != 'B1' else 1], conc, cell); k += 1
        # street: a fine grid near the fight, coarse beyond
        s.gx = np.linspace(-46, 46, 185); s.gy = np.linspace(-34, 42, 153); X, Y = np.meshgrid(s.gx, s.gy, indexing='ij')
        s.g = np.stack([X, Y, np.zeros_like(X)], -1).reshape(-1, 3); w = len(s.gy)
        f = [(a*w+b, (a+1)*w+b, (a+1)*w+b+1, a*w+b+1) for a in range(len(s.gx)-1) for b in range(w-1)]
        gm = s.ground_mat(); me = mesh('street', s.g, f, [gm]); at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', s.g.astype('f').ravel())
        s.street = Soft('street', me); s.gn = np.random.RandomState(3).rand(len(s.g))
        out = [(box((-400,-400,-1),(-46,400,0)),0),(box((46,-400,-1),(400,400,0)),0),(box((-46,42,-1),(46,400,0)),0),(box((-46,-400,-1),(46,-34,0)),0)]
        v, f, m = join(out); me = mesh('far', v, f, [gm], False); at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.array(v, 'f').ravel()); obj('far', me)
        # lamps & trees
        lamp = mat('lamp',(1,.7,.35),.4,emit=.6); leaf = mat('leaf',(.22,.50,.12),.8); bark = mat('bark',(.3,.17,.09),.9); s.props = []
        for x in range(-90, 120, 14):
            for g in (1, -1):
                y = g*9.3; q = [(tube([(x,y,0),(x,y,4.6),(x,y-g*.5,5.1),(x,y-g*1.3,5.1)],[.1,.07,.06,.05],8),0),(sph((.28,.28,.2),(x,y-g*1.3,5.),12,8),1)]
                xx = x+5; q += [(tube([(xx,y,0),(xx+.1,y,2.2)],[.16,.1],8),3)]+[(sph((1.05,1.05,.9),(xx+a,y+b,c),12,8),2) for a,b,c in ((0,0,3.1),(.6,.3,2.6),(-.6,-.2,2.7),(.1,-.5,3.6))]
                v, f, m = join(q); s.props.append((x, y, obj('prop', mesh('prop', v, f, [metal, lamp, leaf, bark], True, m))))
        # cars
        paints = [mat(f'paint{i}', c, .3, .2, coat=1) for i, c in enumerate([(.85,.12,.08),(.08,.42,.75),(.98,.72,.12),(.9,.9,.88)])]
        glass = mat('glass',(.10,.20,.32),.08,1); tyre = mat('tyre',(.05,.05,.07),.8); hl = mat('hl',(1,.85,.6),.3,emit=.5); s.cars = []
        for i, (x, y, c) in enumerate(CARS):
            body = [(sph((2.1,.92,.48),(0,0,.72),28,12,.55),0),(sph((1.15,.78,.5),(-.15,0,1.25),24,12,.6),1),(sph((1.0,.72,.14),(-.15,0,1.68),20,8,.6),0)]
            body += [(( [(a+X, b*.86+yy, .38+zz) for X,yy,zz in lathe_y(.38,.16)[0]], lathe_y(.38,.16)[1]),2) for a in (-1.25,1.25) for b in (1,-1)]
            body += [(sph((.08,.16,.1),(2.02,b*.55,.8),10,6),3) for b in (1,-1)]
            v, f, m = join(body); s.cars.append(Dyn(f'car{i}', mesh(f'car{i}', v, f, [paints[c], glass, tyre, hl], True, m)))
        # clouds
        cl = mat('cloud',(1,1,1),1,fog=False,shade=(.60,.74,.93)); q = []; r = np.random.RandomState(8)
        for _ in range(26):
            a = r.rand()*2*PI; R = 190+r.rand()*170; c = np.array([R*math.cos(a), R*math.sin(a), 62+r.rand()*60]); 
            for _ in range(7): q.append((sph(np.array([18,18,7])*(.5+r.rand()), c+(r.rand(3)-.5)*[60,60,8], 14, 8), 0))
        v, f, m = join(q); obj('clouds', mesh('clouds', v, f, [cl]))
        # cloud deck used by the sky shot
        q = []
        for _ in range(170):
            a = r.rand()*2*PI; R = 100*math.sqrt(r.rand())+4; q.append((sph(np.array([9,9,3.6])*(.5+r.rand()), (R*math.cos(a), R*math.sin(a)+26, 102+r.rand()*3), 16, 10), 0))
        v, f, m = join(q); s.deck = obj('deck', mesh('deck', v, f, [cl]))
    def ground_mat(s):
        m = mat('ground', (.1,.09,.1), .75); nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['cel']
        a = N.new('ShaderNodeAttribute'); a.attribute_name = 'rest'; sx = N.new('ShaderNodeSeparateXYZ'); L.new(a.outputs['Vector'], sx.inputs[0])
        def mt(op, a, c=0):
            n = N.new('ShaderNodeMath'); n.operation = op
            for i, q in enumerate((a, c)):
                if isinstance(q, (int, float)): n.inputs[i].default_value = q
                else: L.new(q, n.inputs[i])
            return n.outputs[0]
        ay = mt('ABSOLUTE', sx.outputs[1]); dash = mt('MULTIPLY', mt('LESS_THAN', ay, .1), mt('LESS_THAN', mt('FRACT', mt('DIVIDE', mt('ADD', sx.outputs[0], 500), 4.)), .5))
        edge = mt('LESS_THAN', mt('ABSOLUTE', mt('SUBTRACT', ay, 5.9)), .07); paint = mt('MAXIMUM', dash, edge)
        walk = mt('MULTIPLY', mt('GREATER_THAN', ay, 8.3), mt('LESS_THAN', ay, 23.))
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .9; no.inputs['Detail'].default_value = 6; L.new(a.outputs['Vector'], no.inputs['Vector'])
        geo = N.new('ShaderNodeNewGeometry'); pz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], pz.inputs[0]); soil = mt('LESS_THAN', pz.outputs[2], -.35)
        def mix(f, a, c):
            n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; L.new(f, n.inputs[0])
            for i, q in ((6, a), (7, c)):
                if isinstance(q, tuple): n.inputs[i].default_value = (*q, 1)
                else: L.new(q, n.inputs[i])
            return n.outputs[2]
        base = mix(mt('GREATER_THAN', no.outputs[0], .55), (.27,.29,.36), (.31,.33,.40)); c = mix(walk, base, mix(mt('GREATER_THAN', no.outputs[0], .55), (.66,.62,.58), (.74,.70,.64)))
        L.new(mix(soil, mix(paint, c, (.95,.93,.85)), (.32,.20,.15)), b.inputs['Color']); return m
    def ground(s, i, craters):
        """craters: (x, y, radius, depth, wave_t or None)"""
        p = s.g.copy(); z = np.where((np.abs(p[:, 1]) > 8.3), .16, 0.); 
        for x, y, R, dep, tw in craters:
            if R <= .01: continue
            d = np.hypot(p[:, 0]-x, p[:, 1]-y); q = d/R
            z += np.where(q < 1, -dep*(1-q**2)*(.85+.3*s.gn), dep*.35*np.exp(-((q-1.08)/.16)**2)*(.6+.8*s.gn))
            if tw is not None: z += .8*np.exp(-((d-tw*34)/1.6)**2)*math.exp(-tw*2.2)
        p[:, 2] = z; s.street.set(i, p)
def lathe_y(r, w):
    v, f = lathe([(.01,-w),(r,-w),(r,w),(.01,w)], 16); return [(x, z, y) for x, y, z in v], f

class FX:
    def __init__(s):
        v, f, _ = join([(sph((q,q,q), c, 13, 8), 0) for q, c in ((.72,(0,0,0)),(.5,(.55,.1,.1)),(.46,(-.5,.25,-.05)),(.45,(.0,-.55,.1)),(.42,(.05,.45,.38)),(.40,(-.25,-.25,.52)),(.36,(.4,-.4,-.3)))])
        s.puff = Batch('puffs', v, f, 420, mat('puff', attr=True, shade=(.70,.66,.80)))
        r = np.random.RandomState(5); bv, bf = box((-1,-1,-1),(1,1,1)); bv = np.array(bv, float)*(.55+.6*r.rand(8, 3))
        s.deb = Batch('debris', bv, bf, 700, mat('debris', attr=True, rough=.9), False)
        s.spark = Batch('sparks', *sph((1,1,1), n=5, m=4), 420, mat('spark', attr='emit', emit=1.2, fog=False))
        rv = []; n = 48
        rv, rf = tube_ring(n); wh = glow_mat('ringm',(1,.97,.9),1.3,alpha=.8)
        s.rings = [Dyn(f'ring{i}', mesh(f'ring{i}', rv, rf, [wh])) for i in range(5)]
        s.gl = {k: glow_mat('g'+k, c, e) for k, c, e in (('hot',(1,.74,.28),2.2),('mag',(1,.55,.95),2.),('white',(1,1,.92),2.6))}
        s.sh = {k: glow_mat('s'+k, c, 1.5, edge=True, alpha=.7) for k, c in (('hot',(1,.33,.06)),('mag',(.95,.05,.65)),('white',(1,.8,.6)))}
        sv, sf = sph((1,1,1), n=32, m=18); s.ball = {}; s.beam = {}
        cv, cf = lathe([(.55,0),(1,.04),(1,.96),(.55,1)], 20)
        for k in s.gl:
            s.ball[k] = [Dyn(f'ball{k}{j}', mesh('b', sv, sf, [s.gl[k]])) for j in range(3)]; s.ball['s'+k] = [Dyn(f'shell{k}{j}', mesh('b', sv, sf, [s.sh[k]])) for j in range(3)]
            s.beam[k] = [Dyn(f'beam{k}{j}', mesh('b', cv, cf, [s.gl[k]])) for j in range(2)]; s.beam['s'+k] = [Dyn(f'beams{k}{j}', mesh('b', cv, cf, [s.sh[k]])) for j in range(2)]
        s.reset(0)
    def reset(s, i): s.u = {}; s.best = 0; s.i = i
    def take(s, pool, key):
        n = s.u.get(key, 0); s.u[key] = n+1; return pool[n] if n < len(pool) else None
    def light(s, pos, power, col):
        if power > s.best: s.best = power; set_fx_light(pos, 1.2*power**.4, col)
    def end(s):
        if s.best <= 0: set_fx_light((0,0,-900), .01, (1,1,1))
    COL = dict(hot=(1,.45,.15), mag=(1,.12,.65), white=(1,.85,.65))
    def glow(s, k, pos, r, shell=1.7, power=0):
        """energy ball: hot core plus transparent shell plus light"""
        if r <= .004: return
        o = s.take(s.ball[k], k)
        if o: o.set(s.i, Matrix.Translation(V(pos)) @ Matrix.Scale(r, 4))
        if shell: s.shell(k, pos, (r*shell,)*3)
        if power: s.light(pos, power, s.COL[k])
    def shell(s, k, pos, r, rot=None):
        o = s.take(s.ball['s'+k], 's'+k)
        if o: o.set(s.i, Matrix.Translation(V(pos)) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*[max(x,.004) for x in r], 1)))
    def ray(s, k, a, b, r, shell=2.):
        from actors import seg
        for kk, q in ((k, r), ('s'+k, r*shell)):
            o = s.take(s.beam[kk], 'b'+kk)
            if o and (V(b)-V(a)).length > .05: o.set(s.i, seg(V(a), V(b)) @ Matrix.Diagonal((q, q, 1, 1)))
    def ring(s, pos, nrm, t, R=8, dur=.5, th=.5):
        if not 0 <= t < dur: return
        k = t/dur; o = s.take(s.rings, 'ring')
        if o: r = R*(1-(1-k)**3)+.05; o.set(s.i, Matrix.Translation(V(pos)) @ V(nrm).to_track_quat('Z','Y').to_matrix().to_4x4() @ Matrix.Diagonal((r, r, max(th*(1-k), .004)*2, 1)))
    def dust(s, t, pos, n=20, sp=6, size=1., life=1.4, col=(.93,.86,.76), seed=0, up=.4, dirn=None, spread=1., box_=(0,0,0), stag=0., drag=3., rise=.5, ring=False):
        r = np.random.RandomState(seed+77); q = r.rand(n, 10)
        d = unit(q[:, :3]-.5); d[:, 2] = np.abs(d[:, 2])*up if dirn is None else d[:, 2]
        if ring: d[:, 2] *= .3; d = unit(d)
        if dirn is not None: d = unit(np.array(dirn, float)+d*spread)
        L = life*(.55+.6*q[:, 3]); tt = t-q[:, 4]*stag; k = tt/L; ok = (k > 0) & (k < 1)
        if not ok.any(): ok[0] = True
        k = np.clip(k, 0.001, .999); tt = np.maximum(tt, 0)
        p = np.array(pos)+(q[:, 5:8]-.5)*np.array(box_)+d*(sp*(.35+.9*q[:, 8]))[:, None]*((1-np.exp(-drag*tt))/drag)[:, None]+np.array([0,0,rise])*tt[:, None]
        sz = size*(.5+.8*q[:, 9])*np.minimum(1, (k*7)**.6)*np.sqrt(1-k**2.5)*(.6+.6*k); sz = np.where(ok, sz, 1e-4)
        c = np.array(col)*(.8+.35*q[:, 0:1])
        s.puff.add(s.i, p, np.repeat(sz[:, None], 3, 1)*[1,1,.88], unit(q[:, 5:8]-.5), q[:, 1]*6+k*1.5, np.broadcast_to(c, (n, 3)))
    def rubble(s, t, pos, n=30, sp=9, size=.3, seed=0, up=1.2, dirn=None, spread=1., col=(.62,.56,.50), g=14., life=99, floor=0.):
        r = np.random.RandomState(seed+177); q = r.rand(n, 11)
        d = q[:, :3]-.5; d[:, 2] = np.abs(d[:, 2])*up; d = unit(d)
        if dirn is not None: d = unit(np.array(dirn, float)+unit(q[:, :3]-.5)*spread)
        v = d*(sp*(.3+q[:, 3]))[:, None]; sz = size*(.35+1.2*q[:, 4]**2)*(1. if 0 < t < life else 1e-4); t = max(t, 0)
        z0 = pos[2]; tl = (v[:, 2]+np.sqrt(np.maximum(v[:, 2]**2+2*g*np.maximum(z0-floor-sz, 0), 0)))/g; a = np.minimum(t, tl); sl = np.maximum(t-tl, 0)
        p = np.array(pos)+v*a[:, None]-np.array([0,0,.5*g])*(a*a)[:, None]+v*[1,1,0]*((1-np.exp(-5*sl))/9)[:, None]
        p[:, 2] = np.where(t > tl, floor+sz*.6, p[:, 2])
        s.deb.add(s.i, p, sz[:, None]*(.6+.7*q[:, 5:8]), unit(q[:, 8:11]-.5), a*(3+12*q[:, 5])+q[:, 6]*6, np.array(col)*(.65+.7*q[:, 7:8])*np.ones(3))
    def sparks(s, t, pos, n=40, sp=16, ln=.5, w=.035, seed=0, dirn=None, spread=1., k='hot', life=.5, g=9.):
        if not 0 <= t < life: return
        r = np.random.RandomState(seed+277); q = r.rand(n, 6); d = unit(q[:, :3]-.5)
        if dirn is not None: d = unit(np.array(dirn, float)+d*spread)
        sp_ = sp*(.3+q[:, 3]); K = 3.; f = (1-math.exp(-K*t))/K
        p = np.array(pos)+d*(sp_*f)[:, None]-np.array([0,0,.5*g*t*t]); vv = d*(sp_*math.exp(-K*t))[:, None]-np.array([0,0,g*t]); u = unit(vv)
        sc = (1-t/life)**.7*(.5+q[:, 4]); ax = np.cross([0,0,1], u); an = np.arccos(np.clip(u[:, 2], -1, 1))
        s.spark.add(s.i, p, np.stack([w*sc, w*sc, ln*sc], 1), unit(ax+1e-6), an, np.tile(np.array(s.COL[k]), (n, 1)))
def tube_ring(n):
    v = []; f = []
    for i in range(n):
        a = 2*PI*i/n
        for r, z in ((1,0),(.965,.5),(.93,0),(.965,-.5)): v.append((r*math.cos(a), r*math.sin(a), z*.12))
    for i in range(n):
        for j in range(4): f.append((i*4+j, ((i+1)%n)*4+j, ((i+1)%n)*4+(j+1)%4, i*4+(j+1)%4))
    return v, f
