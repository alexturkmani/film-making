"""Tetsu and Shion: original anime fighters, built and rigged in code."""
from engine import *
from actors import M, seg, ik, BASE, P, Ribbon

def ringloft(rows, n=28, k=4):
    """rows (z, half width, x front, x back), rounded into a closed surface"""
    a = np.array(rows, float); p = np.vstack([2*a[0]-a[1], a, 2*a[-1]-a[-2]]); o = []
    for i in range(1, len(p)-2):
        A, B_, C_, D = p[i-1:i+3]
        for j in range(k): t = j/k; o.append(.5*(2*B_+(C_-A)*t+(2*A-5*B_+4*C_-D)*t*t+(3*B_-A-3*C_+D)*t**3))
    o.append(p[-2]); o = np.array(o); o[:, 1] = np.maximum(o[:, 1], .003)
    v = [((f+b)/2+(f-b)/2*math.cos(2*PI*j/n), w*math.sin(2*PI*j/n), z) for z, w, f, b in o for j in range(n)]
    f = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j) for i in range(len(o)-1) for j in range(n)]
    return v, f, o
def limb(rows, n=16): return lathe(sm(rows, 3), n)
def spike(a, b, c, r, flat=.55, n=7):
    """curved lock of hair from a through b to a sharp tip c"""
    a, b, c = (np.array(q, float) for q in (a, b, c)); pts = [(1-t)**2*a+2*t*(1-t)*(2*b-(a+c)/2)+t*t*c for t in np.linspace(0, 1, 7)]
    return tube(pts, [r*q for q in (.85, 1., .95, .80, .57, .30, .02)], n)

SK = (.80,.50,.50)
class Fighter:
    HEAD = [(-.078,.018,.165,.12),(-.066,.052,.178,.05),(-.03,.094,.180,-.02),(.03,.130,.182,-.09),(.09,.152,.183,-.15),(.16,.163,.180,-.185),(.24,.166,.176,-.20),(.32,.152,.145,-.19),(.39,.105,.085,-.14),(.43,.012,-.015,-.04)]
    def __init__(s):
        s.parts = {}; s.rib = []; s.cl = {}
    def m(s, name, *a, **k): s.cl[name] = mat(s.nm+name, *a, **k); return s.cl[name]
    def part(s, name, bone, vf, mats, sm_=True):
        v, f, mi = join(vf) if isinstance(vf, list) else (*vf, None)
        d = Dyn(s.nm+name, mesh(s.nm+name, v, f, mats, sm_, mi)); d.o.pass_index = 1; s.parts[name] = (d, bone)
    def ribbon(s, name, mt, w0, w1, n, ln, bone, off, side, down, wind):
        r = Ribbon(s.nm+name, mt, w0, w1, n, ln); r.d.o.pass_index = 1; s.rib.append((r, bone, off, side, down, wind))
    def surf(s, y, z):
        o = s.hs; w, f, b = (np.interp(z, o[:, 0], o[:, i]) for i in (1, 2, 3)); return (f+b)/2+(f-b)/2*math.sqrt(max(.03, 1-min(1, (y/w)**2)))
    def decal(s, c, pts, off, mesh2=3):
        my = sum(p[0] for p in pts)/len(pts); mz = sum(p[1] for p in pts)/len(pts); n = len(pts); ks = [(j+1)/mesh2 for j in range(mesh2)]
        q = [(my, mz)]+[(my+(y-my)*k, mz+(z-mz)*k) for k in ks for y, z in pts]; v = [(s.surf(c[1]+y, c[2]+z)+off-c[0], y, z) for y, z in q]
        f = [(0, 1+i, 1+(i+1)%n) for i in range(n)]+[(1+a*n+i, 1+(a+1)*n+i, 1+(a+1)*n+(i+1)%n, 1+a*n+(i+1)%n) for a in range(mesh2-1) for i in range(n)]
        return v, f
    def head(s, iris, browm, hair, thick, lashlen=1.):
        """face drawn in flat shapes on a shaped head"""
        skin = s.cl['face']; v, f, s.hs = ringloft(s.HEAD, 36); ink = s.m('ink',(.045,.02,.05),fog=False); white = s.m('white',(1,1,1),fog=False,bias=.6,shade=(.80,.82,.95))
        dk = s.m('fshade',tuple(np.array(s.skin)*SK),fog=False,bias=2); blush = s.m('line',tuple(np.array(s.skin)*(.55,.30,.30)),fog=False,bias=2)
        shine = s.m('shine',(1,1,1),emit=.15,fog=False); O = (0,0,0)
        parts = [((v, f), 0)]
        for g in (1,-1): parts.append((ringloft([(.06,.004,.0,-.03),(.09,.014,.02,-.04),(.14,.018,.03,-.06),(.19,.012,.025,-.07),(.205,.003,.0,-.05)], 10, 2)[:2], 0)); parts[-1] = (([(x, y+g*.163, z) for x, y, z in parts[-1][0][0]], parts[-1][0][1]), 0)
        # nose: a low wedge so the profile reads, plus a drawn shadow
        nv = [(.176,0,.125),(.176,.020,.045),(.176,-.020,.045),(.222,0,.052),(.178,0,.034)]; parts.append(((nv, [(0,1,3),(0,3,2),(1,4,3),(2,3,4)]), 0))
        parts.append((s.decal(O, [(-.004,.043),(-.026,.046),(-.018,.030),(.0,.026),(.010,.030)], .006), 1))
        parts.append((s.decal(O, [(y, z) for y, z in [(-.135,.31),(-.09,.255),(-.055,.29),(-.02,.235),(.02,.285),(.06,.24),(.095,.285),(.135,.31),(.10,.345),(0,.36),(-.10,.345)]], .004), 1))   # shadow cast by the fringe
        s.part('head','head',parts,[skin, dk]); s.eyes = {}
        E = s.er; el = lambda cy, cz, a, b, n=16: [(cy+a*math.cos(2*PI*q/n), cz+b*math.sin(2*PI*q/n)) for q in range(n)]
        for sd, g in (('l',1),('r',-1)):
            c = V((0,g*.074,.142)); s.eyes[g] = c; W_ = E*1.02
            up = [(g*W_*x, E*z) for x, z in ((-1.0,-.12),(-.62,.34),(-.1,.58),(.45,.64),(.95,.42),(1.12,.20))]; lo = [(g*W_*x, E*z) for x, z in ((.90,-.18),(.45,-.48),(-.1,-.52),(-.62,-.36))]
            lash = [(y+g*.0, z+E*(.06+.08*(i/5))) for i, (y, z) in enumerate(up)]; lash[-1] = (g*W_*1.26*lashlen, E*.44); lash[0] = (up[0][0]*1.12, up[0][1]-.004); lash += [(y, z-E*.06) for y, z in up[::-1]]
            iy = -g*E*.02; I = E*.50
            low = [(g*W_*x, E*z) for x, z in ((.95,-.20),(.45,-.53),(.05,-.57),(.05,-.52),(.45,-.46))]
            clip = lambda pts: [(y, min(z, E*.60)) for y, z in pts]
            s.part('eye'+sd,'eye'+sd,[(s.decal(c, up+lo, .006),0),(s.decal(c, clip(el(iy,.03*E,I,I*1.12)), .010),1),(s.decal(c, clip(el(iy,.12*E,I*.96,I*.72)), .0115),4),(s.decal(c, el(iy,.05*E,I*.42,I*.52), .013),2),
                (s.decal(c, el(iy-E*.20,E*.30,E*.15,E*.17,10), .016),3),(s.decal(c, el(iy+E*.17,-E*.24,E*.07,E*.08,8), .016),3),(s.decal(c, lash, .018),2),(s.decal(c, low, .013),2)], [white, iris, ink, shine, s.cl['iris2']])
            b0 = thick; s.part('brow'+sd,'brow'+sd,s.decal((0,c[1],.215), [(-g*E*1.05,-b0*.9),(-g*E*1.0,b0*.75),(-g*E*.1,b0*1.05),(g*E*1.45,b0*.25),(g*E*.1,-b0*.45)], .012), [browm])
        mm = s.m('mouthin',(.42,.05,.08),fog=False,bias=2); tg = s.m('tongue',(.86,.32,.34),fog=False,bias=2); c = (0,0,-.006); s.mc = c
        out = [(-.058,.018),(-.03,.024),(.0,.021),(.03,.024),(.058,.018),(.050,-.022),(.028,-.046),(-.028,-.046),(-.050,-.022)]
        s.part('mouth','mouth',[(s.decal(c, [(y*1.10,z*1.12) for y, z in out], .008),2),(s.decal(c, out, .010),0),(s.decal(c, [(-.053,.017),(0,.020),(.053,.017),(.046,.004),(-.046,.004)], .012),1),(s.decal(c, [(-.030,-.030),(0,-.020),(.030,-.030),(.022,-.044),(-.022,-.044)], .012),3)],[mm, white, ink, tg])
        s.part('mline','mline',s.decal(c, [(-.040,-.004),(-.012,.003),(.020,.003),(.046,.010),(.020,-.001),(-.012,-.002)], .010),[ink])
        s.part('hair','head',hair[0],hair[1])
    def bones(s, p):
        g = lambda n: V([float(x) for x in p[n]]); h = s.hip
        root = Matrix.Translation(g('pos')) @ Matrix.Translation((0,0,h)) @ Euler((0,0,float(p['yaw']))).to_matrix().to_4x4() @ Euler((float(p['roll']), float(p['pitch']), 0)).to_matrix().to_4x4() @ Matrix.Translation((0,0,-h))
        hips = root @ M((0,0,h-float(p['crouch'])*s.cs), (0,0,float(p['twist'])*.35))
        chest = hips @ M((0,0,.04), (0,float(p['bend']),float(p['twist'])*.65))
        head = chest @ M((s.neckx,0,s.neck), (0,float(p['hp'])-float(p['bend'])*.6,float(p['hy'])-float(p['twist'])*.7))
        B = dict(root=root, hips=hips, chest=chest, head=head)
        for sd, sg in (('l',1),('r',-1)):
            a = chest @ V((0,sg*s.shw,s.sh)); b = a+(chest.to_3x3() @ (g('h'+sd)*s.asc)); e, b = ik(a, b, s.a1, s.a2, chest.to_3x3() @ V((-.5,sg*.8,-.7)))
            B['ua'+sd] = seg(a, e); B['fa'+sd] = seg(e, b); B['el'+sd] = Matrix.Translation(e); B['sh'+sd] = seg(a, e) @ Matrix.Diagonal((1,1,1/s.a1,1))
            q = seg(e, b).to_3x3().normalized().to_4x4(); q.translation = b; B['ha'+sd] = q
            a = hips @ V((0,sg*s.hw,0)); f = root @ (g('f'+sd)+V((0,0,s.ank))); k, f = ik(a, f, s.l1, s.l2, root.to_3x3() @ V((1,sg*.2,0)))
            B['ul'+sd] = seg(a, k); B['ll'+sd] = seg(k, f); B['kn'+sd] = Matrix.Translation(k); fm = root.to_3x3().to_4x4(); fm.translation = f; B['ft'+sd] = fm
        br = float(p['brow']); lid = clamp(float(p['lid'])); mo = float(p['mouth'])
        for sd, sg in (('l',1),('r',-1)):
            B['brow'+sd] = head @ M(V((0,s.eyes[sg].y,.200+.020*br))) @ M((0,0,0),(sg*(.36-.62*br),0,0)); B['eye'+sd] = head @ M(s.eyes[sg]) @ Matrix.Diagonal((1,1,max(.07,1.10-.95*lid),1))
        k = mo if mo > .14 else 0
        B['mouth'] = head @ M(s.mc) @ Matrix.Diagonal((1,.62+.42*min(k,1),.30+.95*k,1)) if k else None; B['mline'] = None if k else head @ M(s.mc)
        return B
    def pose(s, i, p):
        s.B = B = s.bones(p)
        for d, b in s.parts.values():
            if B[b] is not None: d.set(i, B[b].copy())
        return B
    def fist(s, k, g, m0, m1=None):
        """clenched hand with drawn finger blocks; k = size"""
        q = [(sph((.62*k,.86*k,.70*k),(0,0,.62*k),14,9,.72),0)]
        for j, y in enumerate((-.60,-.20,.20,.60)): q += [(sph((.36*k,.215*k,.34*k),(.34*k,y*k,1.02*k),10,7,.8),0),(sph((.26*k,.205*k,.30*k),(.58*k,y*k,.62*k),10,7,.8),0)]
        return q+[(tube([(.35*k,-g*.80*k,.25*k),(.66*k,-g*.62*k,.55*k),(.74*k,-g*.12*k,.62*k)],[.24*k,.23*k,.19*k],8),0)]

class Tetsu(Fighter):
    nm = 'tetsu_'; skin = (.98,.76,.60); hip = 1.20; neck = .80; neckx = .025; shw = .315; sh = .60; hw = .115; ank = .09; a1 = .40; a2 = .38; l1 = .56; l2 = .54; asc = .80; cs = 1.; er = .052
    def __init__(s):
        super().__init__(); m = s.m
        sk = m('skin',s.skin,shade=SK); m('face',s.skin,shade=SK,bias=.42,fog=False); line = m('mus',tuple(np.array(s.skin)*(.74,.50,.47)),shade=(.85,.7,.7),bias=.5)
        vest = m('vest',(.02,.36,.40),shade=(.40,.45,.72)); trim = m('trim',(1,.72,.12)); pant = m('pant',(.13,.13,.24),shade=(.45,.42,.70)); cop = m('copper',(.93,.42,.16),metal=.8,shade=(.52,.34,.50))
        brass = m('brass',(1,.76,.22),metal=.8); shoe = m('shoe',(.80,.13,.10)); sole = m('sole',(.95,.94,.9)); band = m('band',(.98,.98,.96),shade=(.70,.74,.92)); hot = m('hot',(1,.45,.1),emit=.5); hr = m('hair',(.80,.07,.09),shade=(.50,.30,.55)); hr2 = m('hair2',(1,.30,.16),shade=(.72,.42,.55))
        s.iris = m('iris',(1,.55,.08),fog=False,bias=2); m('iris2',(.66,.20,.03),fog=False,bias=2)
        T = [(-.10,.13,.10,-.10),(-.02,.155,.105,-.11),(.10,.150,.105,-.10),(.24,.198,.132,-.125),(.38,.258,.165,-.155),(.50,.285,.175,-.168),(.60,.240,.130,-.145),(.67,.115,.075,-.095),(.73,.068,.065,-.070),(.86,.064,.070,-.060)]
        v, f, o = ringloft(T, 32); at = lambda y, z, d=.004: ((np.interp(z,o[:,0],o[:,2])+np.interp(z,o[:,0],o[:,3]))/2+(np.interp(z,o[:,0],o[:,2])-np.interp(z,o[:,0],o[:,3]))/2*math.sqrt(max(.02,1-(y/np.interp(z,o[:,0],o[:,1]))**2))+d, y, z)
        parts = [((v, f),0)]+[(sph((.060,.125,.088),(.120,g*.108,.475),18,12,.9),0) for g in (1,-1)]
        for z in (.33,.25,.17): parts += [(tube([at(g*y,z+.008*(y > .05)) for y in (.012,.045,.080)],[.002,.0055,.001],5),1) for g in (1,-1)]
        parts += [(tube([at(0,z,.002) for z in (.37,.27,.17,.08)],[.001,.0055,.005,.001],5),1)]+[(tube([at(g*.12,.33),at(g*.112,.22),at(g*.085,.10),at(g*.055,.02)],[.001,.005,.006,.002],5),1) for g in (1,-1)]
        V2 = [(z, w+.020, a+.022, b-.022) for z, w, a, b in T[1:7]]+[(.665,.15,.09,-.125)]; vv, vf, _ = ringloft(V2, 32); keep = [q for q in vf if not np.mean([vv[a][0] for a in q]) > .02+.55*max(0, np.mean([abs(vv[a][1]) for a in q])-.13)]
        parts += [((vv, keep),2),(([(x*.985,y*.985,z) for x, y, z in vv], [q[::-1] for q in keep]),3)]
        parts += [(tube([(at(g*.150,.04,.026)),(at(g*.185,.25,.030)),(at(g*.20,.45,.034)),(at(g*.13,.62,.034)),(-.05,g*.10,.70),(-.10,0,.72)],[.013]*6,7),4) for g in (1,-1)]
        s.part('torso','chest',parts,[sk,line,vest,trim,trim])
        s.part('sash','hips',[(ringloft([(-.10,.165,.130,-.130),(-.05,.172,.135,-.135),(.03,.168,.128,-.130),(.07,.158,.118,-.12)],28,3)[:2],0),(ringloft([(-.20,.12,.10,-.11),(-.14,.165,.130,-.135),(-.04,.165,.125,-.13)],24,3)[:2],1),(sph((.035,.05,.05),(.12,.09,-.02),10,8),0)],[trim,pant])
        # hair: crimson spikes swept up and back, hot tips, headband
        cap = [(z, w+.014, a+.010-.02*(z < .22), b-.018) for z, w, a, b in s.HEAD[4:]]; cv, cf, _ = ringloft(cap, 30, 3); cf = [q for q in cf if np.mean([cv[a][2] for a in q]) > .275 or np.mean([cv[a][0] for a in q]) < -.02+.0]
        H = [((cv, cf),0)]; rng = np.random.RandomState(12)
        for a0, a1, z, up, ln, r, n in ((-1.05,1.05,.335,.55,.20,.056,6),(-1.7,1.7,.36,1.2,.27,.070,7),(-2.4,2.4,.36,1.0,.31,.074,7),(-3.0,3.0,.27,.35,.29,.070,8),(-3.0,3.0,.15,-.15,.20,.058,7)):
            for j, a in enumerate(np.linspace(a0, a1, n)):
                if z < .3 and abs(a) < 1.5: continue      # keep the face clear
                x, y = math.cos(a), math.sin(a); R0 = .115; l = ln*(1+.40*(rng.rand()-.5)); a_ = (R0*x-.02, R0*1.05*y, z); d = unit(np.array([x*.75-.45, y*.95, up+.25*rng.rand()])); b = np.array(a_)+d*l*.55+[0,0,.02]; c = np.array(a_)+d*l+np.array([-.06,0,.05 if up > 0 else -.08])
                H.append((spike(a_, b, c, r),0)); 
                if ln > .26 and j % 2 == 0: H.append((spike(np.array(a_)+d*l*.52, np.array(a_)+d*l*.75+[0,0,.012], c+d*.01, r*.60),1))
        for y, dy, ln in ((-.105,-.05,.09),(-.055,.02,.115),(-.005,-.04,.075),(.045,.03,.115),(.10,.03,.09)): H.append((spike((.125,y,.36),(.215,y+dy*.4,.325),(.195,y+dy,.36-ln),.040),0))
        for g in (1,-1): H.append((spike((.04,g*.155,.27),(.07,g*.178,.18),(.085,g*.162,.06),.034),0))
        s.eyes = {}
        s.head(s.iris, m('brow',(.45,.03,.06),fog=False,bias=2), (H,[hr,hr2]), .0165)
        bv, bf, _ = ringloft([(z, np.interp(z,s.hs[:,0],s.hs[:,1])+.017, np.interp(z,s.hs[:,0],s.hs[:,2])+.013, np.interp(z,s.hs[:,0],s.hs[:,3])-.022) for z in (.262,.28,.30,.315)],36,2); s.part('band','head',[((bv,bf),0),(sph((.03,.04,.03),(-.225,0,.285),10,8),0)],[band])
        for j in (0,1): s.ribbon(f'bandtail{j}', band, .030, .042, 11, .62+.14*j, 'head', (-.225,.02-.04*j,.285), (0,.35,1), (0,0,-.35), 1.5)
        for j in (0,1): s.ribbon(f'sashtail{j}', trim, .045, .062, 10, .62+.1*j, 'hips', (.05,.165,-.03), (1,.3,0), (0,0,-1.1), .9)
        for sd, g in (('l',1),('r',-1)):
            s.part('sh'+sd,'sh'+sd,sph((.115,.115,.130),(0,0,.02),16,10),[sk]); s.part('ua'+sd,'ua'+sd,limb([(.02,-.12),(.098,-.02),(.100,.2),(.110,.45),(.084,.75),(.070,1.0)]),[sk]); s.part('el'+sd,'el'+sd,sph((.064,)*3),[sk])
            s.part('fa'+sd,'fa'+sd,[(limb([(.062,0),(.078,.2),(.066,.6),(.05,.95)]),0),(lathe(sm([(.074,.24),(.098,.26),(.104,.42),(.090,.80),(.096,.95),(.070,.98)],3),20),1),(lathe([(.098,.27),(.112,.28),(.112,.36),(.10,.37)],20),2),(lathe([(.094,.86),(.106,.87),(.106,.97),(.09,.98)],20),2),(lathe([(.100,.50),(.1045,.51),(.102,.58),(.098,.59)],20),3),(tube([(-.09,0,.45),(-.135,0,.42),(-.15,0,.25)],[.024,.022,.028],8),2)],[sk,cop,brass,hot])
            s.part('ha'+sd,'ha'+sd,s.fist(.098,g,0),[cop])
            s.part('ul'+sd,'ul'+sd,limb([(.03,-.2),(.125,-.08),(.140,.12),(.145,.45),(.130,.8),(.120,1.0)]),[pant]); s.part('kn'+sd,'kn'+sd,sph((.12,)*3),[pant])
            s.part('ll'+sd,'ll'+sd,[(limb([(.120,0),(.142,.25),(.150,.55),(.125,.78),(.07,.84)]),0),(limb([(.066,.78),(.07,.86),(.07,1.05)]),1)],[pant,band])
            s.part('ft'+sd,'ft'+sd,[(ringloft([(-.075,.066,.215,-.09),(-.04,.070,.21,-.095),(.0,.062,.13,-.09),(.05,.058,.075,-.085),(.09,.052,.055,-.07)],18,3)[:2],0),(ringloft([(-.092,.068,.222,-.095),(-.085,.073,.226,-.10),(-.060,.073,.224,-.10),(-.055,.066,.215,-.09)],18,2)[:2],1)],[shoe,sole])

class Shion(Fighter):
    nm = 'shion_'; skin = (.98,.88,.84); hip = 1.34; neck = .86; neckx = .02; shw = .270; sh = .655; hw = .10; ank = .09; a1 = .46; a2 = .44; l1 = .63; l2 = .61; asc = .66; cs = .85; er = .050
    HEAD = [(-.092,.014,.160,.12),(-.076,.044,.176,.05),(-.035,.084,.179,-.02),(.03,.120,.180,-.09),(.09,.145,.181,-.15),(.16,.157,.178,-.185),(.24,.161,.174,-.20),(.32,.148,.143,-.19),(.39,.103,.083,-.14),(.43,.012,-.015,-.04)]
    def __init__(s):
        super().__init__(); m = s.m; SS = (.74,.60,.76)
        sk = m('skin',s.skin,shade=SS); m('face',s.skin,shade=SS,bias=.42,fog=False); coat = m('coat',(.95,.95,.98),shade=(.60,.62,.88)); blk = m('black',(.10,.08,.16),shade=(.5,.45,.75)); mag = m('mag',(.90,.06,.42),shade=(.55,.35,.7)); sil = m('silver',(.80,.83,.92),metal=.8)
        hr = m('hair',(.11,.08,.24),shade=(.45,.42,.75)); hr2 = m('hair2',(.86,.12,.55),shade=(.6,.4,.7)); hi = m('hairhi',(.42,.36,.72),shade=(.6,.5,.8)); s.iris = m('iris',(1,.20,.62),fog=False,bias=2,emit=.1); m('iris2',(.52,.03,.36),fog=False,bias=2)
        T = [(-.10,.125,.10,-.10),(.0,.135,.10,-.10),(.12,.130,.095,-.095),(.28,.170,.115,-.115),(.44,.215,.135,-.135),(.56,.235,.135,-.14),(.655,.205,.105,-.125),(.72,.105,.07,-.09),(.78,.062,.06,-.066),(.92,.058,.066,-.055)]
        S = lambda rows, e, a=0, b=99: [(z, w+e, f+e, q-e) for z, w, f, q in rows[a:b]]
        v, f, _ = ringloft(S(T, .0), 30); cv, cf, co = ringloft(S(T, .022, 0, 8), 32)
        opening = lambda q, k: np.mean([cv[a][0] for a in q]) > .05 and np.mean([abs(cv[a][1]) for a in q]) < k(np.mean([cv[a][2] for a in q]))
        cf2 = [q for q in cf if not opening(q, lambda z: .012+.16*max(0, z-.30))]
        parts = [((v, f),1),((cv, cf2),0)]
        fr = lambda y, z, d: (np.interp(z,co[:,0],(co[:,2]+co[:,3])/2)+np.interp(z,co[:,0],(co[:,2]-co[:,3])/2)*math.sqrt(max(.03,1-(y/np.interp(z,co[:,0],co[:,1]))**2))+d, y, z)
        for g in (1,-1):
            parts.append((tube([fr(g*.016,-.08,.004),fr(g*.016,.28,.006),fr(g*.055,.50,.008),fr(g*.085,.64,.010)],[.011]*4,7),2)); parts += [(sph((.012,.017,.017),fr(g*.062,z,.006),10,7),3) for z in (.04,.16,.28)]
            parts.append((ringloft([(.60,.05,.07,-.08),(.68,.105,.095,-.105),(.72,.10,.08,-.09),(.735,.02,.02,-.03)],14,3)[:2],2)); parts[-1] = (([(x, y+g*.235, z) for x, y, z in parts[-1][0][0]], parts[-1][0][1]),2)
            parts.append((tube([(-.02,g*.27,.72),(-.03,g*.36,.755),(-.06,g*.45,.82)],[.045,.030,.002],8),3))
        nv, nf, _ = ringloft([(.68,.125,.08,-.115),(.76,.115,.10,-.13),(.86,.150,.13,-.17),(.94,.185,.15,-.21)],30,3); nf = [q for q in nf if np.mean([nv[a][0] for a in q]) < .055]
        parts += [((nv, nf),0),(([(x*.95-.004,y*.95,z) for x, y, z in nv], [q[::-1] for q in nf]),2)]
        s.part('torso','chest',parts,[coat,blk,mag,sil])
        s.part('belt','hips',[(ringloft([(-.09,.150,.122,-.122),(-.02,.158,.128,-.128),(.03,.156,.125,-.125)],28,3)[:2],0),(ringloft([(-.22,.11,.10,-.11),(-.14,.155,.125,-.13),(-.04,.15,.12,-.12)],24,3)[:2],0),(box((.12,-.03,-.055),(.142,.03,.005)),1)],[blk,sil])
        cap = [(z, w+.013, a+.008-.02*(z < .22), b-.016) for z, w, a, b in s.HEAD[4:]]; v, f, _ = ringloft(cap, 30, 3); f = [q for q in f if np.mean([v[a][2] for a in q]) > .285 or np.mean([v[a][0] for a in q]) < -.02]
        H = [((v, f),0)]
        for y, a, b, r, c in ((-.03,(.215,-.06,.31),(.200,-.100,.115),.036,0),(-.06,(.19,-.115,.29),(.165,-.150,.03),.042,0),(-.08,(.12,-.165,.27),(.105,-.180,-.10),.044,0),(.02,(.215,.045,.33),(.212,.045,.17),.030,1),(.04,(.205,.085,.31),(.190,.115,.10),.036,0),(.06,(.18,.13,.29),(.150,.158,.02),.040,0),(.08,(.12,.168,.27),(.100,.178,-.12),.044,0),(-.005,(.222,.0,.32),(.212,-.028,.155),.030,0)): H.append((spike((.10,y,.405), a, b, r),c))
        for a in np.linspace(-1.5,1.5,7): H.append((spike((.09-.03*abs(a),math.sin(a)*.13,.36),(-.05,math.sin(a)*.150,.435-.05*abs(a)),(-.21,math.sin(a)*.04,.385),.045),0))
        H.append((tube([(.115,-.065,.408),(.035,-.10,.428),(-.06,-.11,.420)],[.001,.010,.001],6),3)); H.append((tube([(.115,.055,.412),(.035,.085,.432),(-.05,.10,.424)],[.001,.009,.001],6),3))
        for j, (y, z) in enumerate(((.05,.10),(-.05,.10),(.0,.17))): H.append((spike((-.21,y*.3,.37),(-.31,y,.42),(-.36-.03*j,y*2.6,.36+z),.045),0))
        H.append((lathe([(.034,-.02),(.046,-.015),(.046,.02),(.034,.025)],14,c=(-.215,0,.385)),2))
        s.head(s.iris, m('brow',(.10,.06,.20),fog=False,bias=2), (H,[hr,hr2,sil,hi]), .0085, 1.08)
        for j, (y, w, l) in enumerate(((0,.085,1.15),(.035,.055,.95),(-.035,.055,1.02))): s.ribbon(f'pony{j}', hr if j < 2 else hr2, w, .008, 13, l, 'head', (-.235,y,.375), (0,1,.25) if j % 2 == 0 else (0,.5,1), (0,0,-.75), 1.2)
        for j, y in enumerate((-.135,-.05,.05,.135)): s.ribbon(f'tail{j}', coat if j in (0,3) else (coat if j == 1 else mag), .072, .125, 12, 1.02, 'hips', (-.10 if abs(y) < .1 else -.045, y, .0), (0,1,0) if abs(y) < .1 else (.6,1 if y > 0 else -1,0), (0,0,-1.5), .8)
        for sd, g in (('l',1),('r',-1)):
            s.part('ua'+sd,'ua'+sd,limb([(.03,-.12),(.080,-.02),(.076,.25),(.072,.6),(.064,1.0)]),[coat]); s.part('el'+sd,'el'+sd,sph((.066,)*3),[coat])
            s.part('fa'+sd,'fa'+sd,[(limb([(.064,0),(.072,.3),(.082,.7),(.105,.9),(.085,.91),(.04,.9)]),0),(lathe([(.094,.78),(.110,.90),(.103,.915)],18),1),(limb([(.045,.85),(.042,1.02)]),2)],[coat,mag,blk])
            ha = [(sph((.026,.050,.058),(.0,0,.055),12,8,.85),0),(tube([(0,-g*.036,.03),(.032,-g*.072,.062),(.048,-g*.078,.10)],[.019,.017,.010],7),0)]+[(tube([(0,y,.09),(.006,y*1.35,.145),(.034,y*1.55,.190)],[.0165,.015,.008],7),0) for y in (-.038,-.013,.013,.038)]
            s.part('ha'+sd,'ha'+sd,ha,[blk])
            s.part('ul'+sd,'ul'+sd,limb([(.03,-.18),(.105,-.06),(.108,.2),(.090,.7),(.074,1.0)]),[blk]); s.part('kn'+sd,'kn'+sd,sph((.075,)*3),[blk])
            s.part('ll'+sd,'ll'+sd,[(limb([(.074,0),(.082,.2),(.066,.7),(.055,1.0)]),0),(lathe(sm([(.080,.16),(.100,.17),(.094,.35),(.078,.75),(.072,1.02)],3),18),1),(lathe([(.098,.165),(.108,.17),(.106,.23),(.094,.235)],18),2)],[blk,coat,mag])
            s.part('ft'+sd,'ft'+sd,[(ringloft([(-.088,.052,.235,-.075),(-.05,.056,.225,-.08),(.0,.052,.12,-.08),(.05,.052,.07,-.075),(.09,.054,.06,-.07)],18,3)[:2],0)],[coat])
