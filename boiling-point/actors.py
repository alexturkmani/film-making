"""Otto Kettle and Baron Crane: original characters, modelled and rigged in code."""
from engine import *

def M(p, r=(0,0,0)): return Matrix.Translation(V(p)) @ Euler(r).to_matrix().to_4x4()
def seg(a, b, ref=V((0,1,0))):
    """matrix with +Z from a to b, scaled to its length"""
    d = b-a; l = max(d.length, 1e-4); z = d/l; x = ref.cross(z)
    if x.length < 1e-3: x = V((1,0,0)).cross(z)
    x.normalize(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); return Matrix.Translation(a) @ m @ Matrix.Diagonal((1,1,l,1))
def ik(a, b, l1, l2, pole):
    d = b-a; L = d.length; mx = (l1+l2)*.999
    if L > mx: b = a+d*(mx/L); d = b-a; L = mx
    L = max(L, abs(l1-l2)+.02); u = d.normalized() if d.length > 1e-5 else V((0,0,-1))
    x = (l1*l1-l2*l2+L*L)/(2*L); h = math.sqrt(max(l1*l1-x*x, 0))
    p = pole-u*pole.dot(u); p = p.normalized() if p.length > 1e-4 else V((0,0,1))
    return a+u*x+p*h, b

BASE = dict(pos=(0,0,0), yaw=0, pitch=0, roll=0, crouch=0, bend=0, twist=0, hl=(.45,.1,-.35), hr=(.45,-.1,-.35),
            fl=(.12,.3,0), fr=(-.12,-.3,0), hy=0, hp=0, brow=.5, mouth=0., lid=.25)
def P(base=None, **k): d = dict(BASE); d.update(base or {}); d.update(k); return d

class Actor:
    def __init__(s): s.parts = {}; s.shine = mat(s.nm+'shine',(1,1,1),emit=.3,fog=False)
    def part(s, name, bone, vf, mats, sm=True):
        v, f, mi = join(vf) if isinstance(vf, list) else (*vf, None)
        s.parts[name] = (Dyn(s.nm+name, mesh(s.nm+name, v, f, mats, sm, mi)), bone)
    def bones(s, p):
        g = lambda n: V([float(x) for x in p[n]])
        sc = s.sc
        root = Matrix.Translation(g('pos')) @ Matrix.Translation((0,0,s.hip)) @ Euler((0,0,float(p['yaw']))).to_matrix().to_4x4() \
            @ Euler((float(p['roll']), float(p['pitch']), 0)).to_matrix().to_4x4() @ Matrix.Translation((0,0,-s.hip))
        hips = root @ M((0,0,s.hip-float(p['crouch'])), (0,0,float(p['twist'])*.35))
        chest = hips @ M((0,0,0), (0,float(p['bend']),float(p['twist'])*.65))
        head = chest @ M((s.neckx,0,s.neck), (0,float(p['hp'])-float(p['bend'])*.6,float(p['hy'])-float(p['twist'])*.7))
        B = dict(root=root, hips=hips, chest=chest, head=head)
        up = root.to_3x3() @ V((0,0,1))
        for sd, sg in (('l',1),('r',-1)):
            a = chest @ V((0,sg*s.shw,s.sh)); b = a+(chest.to_3x3() @ g('h'+sd))
            pole = chest.to_3x3() @ V((-.5,sg*.8,-.7))
            e, b = ik(a, b, s.a1, s.a2, pole)
            B['ua'+sd] = seg(a, e); B['fa'+sd] = seg(e, b); B['el'+sd] = Matrix.Translation(e)
            h = seg(e, b); q = h.to_3x3().normalized().to_4x4(); q.translation = b; B['ha'+sd] = q
            a = hips @ V((0,sg*s.hw,0)); f = root @ (g('f'+sd)+V((0,0,s.ank)))
            k, f = ik(a, f, s.l1, s.l2, root.to_3x3() @ V((1,sg*.25,0)))
            B['ul'+sd] = seg(a, k); B['ll'+sd] = seg(k, f); B['kn'+sd] = Matrix.Translation(k)
            fm = root.to_3x3().to_4x4(); fm.translation = f; B['ft'+sd] = fm
        br = float(p['brow']); lid = clamp(float(p['lid'])); mo = float(p['mouth'])
        for sd, sg in (('l',1),('r',-1)):
            B['brow'+sd] = head @ M(s.eye(sg)+V((.02,0,s.er*(1.5-.5*br))), (sg*(.12-.6*br),0,0))
            B['eye'+sd] = head @ M(s.eye(sg)) @ Matrix.Diagonal((1,1,max(.08,1.12-lid),1))
        B['mouth'] = head @ M(s.mo) @ Matrix.Diagonal((1,1,.1+mo,1))
        return B
    def pose(s, i, p):
        B = s.bones(p); s.B = B
        for d, b in s.parts.values(): d.set(i, B[b].copy())
        return B
    def decal(s, c, pts, off):
        """flat drawing wrapped onto the head ellipsoid; pts are (y,z) around centre c"""
        (rx, ry, rz), cz = s.hd
        def pr(y, z):
            Y = c.y+y; Z = c.z+z-cz; return (rx*math.sqrt(max(.04, 1-(Y/ry)**2-(Z/rz)**2))+off-c.x, y, z)
        my = sum(p[0] for p in pts)/len(pts); mz = sum(p[1] for p in pts)/len(pts); n = len(pts)
        v = [pr(my, mz)]+[pr(my+(y-my)*k, mz+(z-mz)*k) for k in (.33,.67,1) for y, z in pts]
        f = [(0, 1+i, 1+(i+1)%n) for i in range(n)]+[(1+a*n+i, 1+(a+1)*n+i, 1+(a+1)*n+(i+1)%n, 1+a*n+(i+1)%n) for a in (0,1) for i in range(n)]
        return v, f
    def face(s, white, iris, black, browm, er, slant):
        s.er = er; el = lambda cy, cz, a, b: [(cy+a*math.cos(q*PI/9), cz+b*math.sin(q*PI/9)) for q in range(18)]
        for sd, g in (('l',1),('r',-1)):
            c = s.eye(g); top = lambda y: er*(.72+.0*y)+g*y*slant-3.2*y*y/er*.55
            W = er*.95; xs = [W*(-1+2*k/8) for k in range(9)]
            up = [(x, er*.82*(1-(x/W)**2)**.6+g*x*slant) for x in xs]; lo = [(x, -er*.72*(1-(x/W)**2)**.6+g*x*slant) for x in xs]
            lash = [(x*1.12, z+er*(.10+.06*(g*x/W))) for x, z in up]+[(x, z-er*.10) for x, z in up[::-1]]
            iy = -g*er*.12
            s.part('eye'+sd, 'eye'+sd, [(s.decal(c, up+lo[::-1][1:-1], .014),0),(s.decal(c, el(iy,0,er*.46,er*.60),.020),1),(s.decal(c, el(iy,.0,er*.22,er*.34),.025),2),
                (s.decal(c, el(iy-er*.16,er*.27,er*.15,er*.17),.030),3),(s.decal(c, el(iy+er*.15,-er*.27,er*.08,er*.09),.030),3),(s.decal(c, lash, .034),2)], [white, iris, black, s.shine])
            w = er*1.25
            s.part('brow'+sd, 'brow'+sd, s.decal(c, [(-g*w,-.035),(-g*w*.9,.045),(0,.06),(g*w*1.15,.05),(0,-.01)][::g], .055), [browm])

class Otto(Actor):
    nm = 'otto_'; sc = 1; hip = .82; neck = .98; neckx = .1; shw = .58; sh = .72; hw = .25; ank = .16
    a1 = .5; a2 = .5; l1 = .38; l2 = .38; mo = V((.43,0,-.085)); hd = ((.34,.35,.38),.18)
    def eye(s, g): return V((.31,g*.14,.17))
    def __init__(s):
        super().__init__()
        skin = mat('oskin',(.93,.60,.40),.5,coat=.15); suit = mat('osuit',(.04,.42,.46),.7); apron = mat('oapron',(.98,.90,.72),.8)
        beard = mat('obeard',(.86,.20,.05),.75); brass = mat('obrass',(.98,.70,.18),.22,1); copper = mat('ocopper',(.93,.42,.18),.2,1)
        boot = mat('oboot',(.36,.17,.09),.45,coat=.4); s.hot = mat('ohot',(1,.35,.05),.5,emit=.6,ecol=(1,.42,.08))
        white = mat('owhite',(1,1,1),fog=False,shade=(.88,.88,1)); black = mat('oblack',(.01,.008,.008),.15,coat=1); dark = mat('omouth',(.40,.04,.05),.6)
        # torso: barrel with cream apron and brass buttons
        prof = [(.01,-.22),(.32,-.2),(.45,-.05),(.52,.15),(.58,.35),(.63,.58),(.56,.78),(.36,.92),(.18,.97),(.01,.99)]; prof = sm(prof, 3)
        ap, af = lathe([(r+.018,z) for r,z in prof[3:23]], 32); af = [q for q in af if np.mean([ap[a][0] for a in q]) > .3]
        parts = [(lathe(prof,32),0),((ap,af),1),(lathe([(.48,-.0),(.52,.0),(.55,.09),(.52,.1)],32),2)]
        parts += [(sph((.05,.05,.05),(.60*math.cos(.0)+.045,y,z)),3) for y in (-.09,.09) for z in (.3,.47)]
        s.part('torso','chest',parts,[suit,apron,boot,brass])
        # head, beard, moustache, nose, ears
        h = [(sph((.34,.35,.38),(0,0,.18),24,14),0),(sph((.075,.065,.06),(.37,0,.09)),0)]
        h += [(sph((.06,.08,.1),(-.02,g*.35,.14)),0) for g in (1,-1)]
        for r, (R0, z0, n, ln) in enumerate([(.24,-.10,9,.50),(.29,-.02,11,.36),(.31,.06,12,.24)]):   # layered spiky beard
            for a in np.linspace(-1.75,1.75,n):
                x, y = math.cos(a), math.sin(a); q = ln*(1-.25*abs(a)/1.75)*(1+.18*math.cos(7*a+r))
                h.append((tube([(R0*x-.02,R0*y,z0+.05*abs(a)),((R0+.07)*x,(R0+.08)*y,z0-q*.35),((R0+.10)*x+.02,(R0+.13)*y,z0-q*.7),((R0+.12)*x+.05,(R0+.2)*y,z0-q)],[.10,.095,.06,.003],7),1))
        for g in (1,-1): h.append((tube([(.39,g*.0,.035),(.42,g*.11,.03),(.38,g*.25,.0),(.33,g*.38,.06),(.28,g*.52,.2)],[.05,.07,.06,.035,.003],9),1))
        s.part('head','head',h,[skin,beard])
        # kettle hat: copper dome, brass rim, knob, spout and handle
        k = [(lathe([(.40,.30),(.43,.31),(.43,.36),(.39,.37)],40),1),(lathe(sm([(.39,.36),(.42,.44),(.38,.58),(.27,.68),(.13,.73),(.12,.75)]),40),0),
             (lathe([(.15,.73),(.15,.76),(.05,.78),(.04,.8)],24),1),(sph((.06,.06,.06),(0,0,.84)),1),
             (tube([(.30,0,.46),(.47,0,.5),(.54,0,.63),(.63,0,.70)],[.1,.075,.05,.045],14),0),(lathe([(.045,0),(.065,.0),(.065,.03),(.045,.03)],14,c=(.63,0,.68)),1),
             (tube([(-.30,0,.62),(-.5,0,.66),(-.58,0,.55),(-.5,0,.42),(-.37,0,.4)],[.035]*5,10),1)]
        s.part('hat','head',k,[copper,brass])
        s.part('mouth','mouth',sph((.09,.10,.10),(0,0,-.09)),[dark])
        iris = mat('oiris',(.10,.62,.66),fog=False,shade=(.85,.85,1)); s.face(white,iris,black,beard,.112,.28)
        for sd,g in (('l',1),('r',-1)):
            s.part('ua'+sd,'ua'+sd,[(lathe([(.02,-.2),(.17,-.12),(.2,.05),(.17,.5),(.15,1.0)],16),0)],[suit])
            s.part('el'+sd,'el'+sd,sph((.15,.15,.15)),[suit])
            s.part('fa'+sd,'fa'+sd,[(lathe([(.14,0),(.15,.3),(.15,.5)],16),0),(lathe([(.16,.38),(.2,.36),(.27,.85),(.29,.86),(.29,.98),(.2,1.0)],20),1),
                (lathe([(.235,.52),(.262,.53),(.274,.6),(.25,.61)],20),2)],[suit,brass,s.hot])
            fist=[(sph((.24,.25,.22),(0,0,.12),20,12,.85),0)]+[(sph((.09,.066,.1),(.05,y,.3)),0) for y in (-.17,-.057,.057,.17)]+[(sph((.13,.08,.08),(.2,g*-.12,.14)),0)]
            s.part('ha'+sd,'ha'+sd,fist,[brass])
            s.part('ul'+sd,'ul'+sd,lathe([(.24,-.2),(.25,.2),(.2,1)],16),[suit]); s.part('kn'+sd,'kn'+sd,sph((.2,.2,.2)),[suit])
            s.part('ll'+sd,'ll'+sd,[(lathe([(.19,0),(.2,.45)],16),0),(lathe([(.2,.4),(.24,.4),(.2,1)],16),1)],[suit,boot])
            s.part('ft'+sd,'ft'+sd,[(sph((.3,.19,.15),(.12,0,-.02),pw=.85),0),(box((-.16,-.17,-.17),(.4,.17,-.11)),1)],[boot,black])

class Crane(Actor):
    nm = 'crane_'; sc = 1; hip = 1.6; neck = 1.28; neckx = .05; shw = .43; sh = 1.02; hw = .16; ank = .1
    a1 = .72; a2 = .72; l1 = .76; l2 = .76; mo = V((.235,0,-.055)); hd = ((.25,.215,.32),.17)
    def eye(s, g): return V((.22,g*.095,.16))
    def __init__(s):
        super().__init__()
        skin = mat('cskin',(.80,.72,.93),.45,coat=.2); coat_ = mat('ccoat',(.16,.10,.38),.5,coat=.2); trim = mat('ctrim',(.86,.07,.38),.35,coat=.5)
        hair = mat('chair',(.93,.95,1),.4); shirt = mat('cshirt',(.24,.24,.34),.6); boot = mat('cboot',(.09,.07,.16),.2,coat=1)
        white = mat('cwhite',(1,1,1),fog=False,shade=(.88,.88,1)); pup = mat('cpup',(1,.05,.5),.3,emit=.5,ecol=(1,.12,.5)); dark = mat('cmouth',(.42,.03,.12),.6); silver = mat('csilver',(.75,.78,.88),.2,1)
        t = [(lathe(sm([(.01,-.15),(.24,-.12),(.25,.0),(.21,.25),(.27,.6),(.36,.9),(.3,1.08),(.1,1.2),(.09,1.35)],3),28,.8,1.05),0)]
        t += [(box((.17,-.05,-.05),(.23,.05,.55)),1)]+[(sph((.03,.03,.03),(.245,y,z)),2) for y in (-.09,.09) for z in (.1,.25,.4)]
        for g in (1,-1): t += [(sph((.2,.17,.1),(0,g*.43,1.05)),1),(tube([(.02,g*.43,1.12),(-.02,g*.58,1.2),(-.05,g*.7,1.32)],[.09,.06,.005]),2)]
        cv, cf = lathe([(.2,1.08),(.3,1.3),(.42,1.62)],28); cf = [q for q in cf if np.mean([cv[a][0] for a in q]) < .12]
        cv2 = [(x*.97,y*.97,z) for x,y,z in cv]
        t += [((cv,cf),0),((cv2,[q[::-1] for q in cf]),1)]
        s.part('torso','chest',t,[coat_,trim,silver])
        h = [(sph((.24,.215,.32),(0,0,.17),24,14),0),(lathe([(.205,.1),(.17,-.06),(.09,-.2),(.02,-.27)],18,1,.95,c=(.03,0,0)),0),(tube([(.21,0,.13),(.30,0,.06),(.36,0,.03)],[.03,.035,.008],10),0),
             (tube([(.08,0,-.22),(.10,0,-.3),(.12,0,-.42)],[.04,.03,.003]),1)]
        for g in (1,-1):
            h.append((tube([(0,g*.2,.14),(-.05,g*.27,.22),(-.12,g*.33,.36)],[.06,.045,.005]),0))
        rng = np.random.RandomState(2)
        for a in np.linspace(-1.2,1.2,9):                                   # wind-swept spikes
            for r in (0,1):
                y = .2*math.sin(a); q = .75+.35*rng.rand()+.2*r
                h.append((tube([(.10-.12*r,y,.38-.07*abs(a)),(-.06-.12*r,y*1.5,.55-.10*abs(a)),(-.12-.45*q,y*2.2+.05*a,.62+.12*r-.28*abs(a)+.1*rng.rand()),(-.2-.85*q,y*2.9+.1*a,.74+.18*r-.42*abs(a))],[.09,.12,.08,.003],8),1))
        s.part('head','head',h,[skin,hair])
        s.part('mouth','mouth',s.decal(s.mo,[(-.085,.03),(-.04,.0),(.04,.0),(.085,.03),(.05,-.09),(-.05,-.09)],.02),[dark])
        black = mat('cblack',(.03,.01,.05)); s.face(white,pup,black,hair,.088,.42)
        for sd,g in (('l',1),('r',-1)):
            s.part('ua'+sd,'ua'+sd,lathe([(.02,-.12),(.13,-.06),(.13,.1),(.095,1)],16),[coat_]); s.part('el'+sd,'el'+sd,sph((.1,.1,.1)),[coat_])
            s.part('fa'+sd,'fa'+sd,[(lathe([(.09,0),(.1,.5),(.17,.93),(.15,.94),(.05,.9)],16),0),(lathe([(.155,.8),(.18,.92),(.165,.94)],16),1)],[coat_,trim])
            ha=[(sph((.05,.09,.1),(0,0,.09)),0),(tube([(0,g*-.07,.06),(.06,g*-.13,.12),(.09,g*-.14,.18)],[.03,.027,.018]),0)]
            for y in (-.066,-.022,.022,.066): ha.append((tube([(0,y,.15),(.01,y*1.5,.26),(.06,y*1.7,.34)],[.028,.025,.015]),0))
            s.part('ha'+sd,'ha'+sd,ha,[skin])
            s.part('ul'+sd,'ul'+sd,lathe([(.16,-.1),(.15,.2),(.105,1)],16),[shirt]); s.part('kn'+sd,'kn'+sd,sph((.108,.108,.108)),[shirt])
            s.part('ll'+sd,'ll'+sd,[(lathe([(.1,0),(.1,.35)],16),0),(lathe([(.11,.3),(.14,.3),(.09,1)],16),1)],[shirt,boot])
            s.part('ft'+sd,'ft'+sd,[(sph((.24,.09,.08),(.13,0,-.02)),0),(box((-.12,-.06,-.1),(-.03,.06,0)),0)],[boot])

class Ribbon:
    """Cloth strip whose tail samples where its anchor was in the past, so it lags naturally."""
    def __init__(s, name, mt, w0, w1, n=14, ln=1.6):
        s.n = n; s.w = (w0, w1); s.ln = ln
        f = [(i*4+j, i*4+(j+1)%4, (i+1)*4+(j+1)%4, (i+1)*4+j) for i in range(n-1) for j in range(4)]
        s.d = Soft(name, mesh(name, np.zeros((n*4,3)), f, [mt]))
    def set(s, i, t, anchor, side, down, wind, ph):
        """anchor(t)->Vector world, side(t)->Vector width axis"""
        pts = [np.array(anchor(t))]; L = s.ln/(s.n-1)
        for k in range(1, s.n):
            q = np.array(anchor(t-k*.018)); dr = pts[0]-q
            d = -dr/max(L*k, .01)*2.2*0 + (q-np.array(anchor(t-(k-1)*.018)))/.018*.10
            sp = np.linalg.norm(d); d = d/max(1, sp/3) + np.array(down) + np.array(wind)*(1+.5*math.sin(t*9+k*.6+ph))
            d = d + np.array(side(t))*.35*math.sin(t*11-k*.75+ph)
            pts.append(pts[-1]+L*unit(d))
        sd = np.array(side(t)); out = []
        for k, p in enumerate(pts):
            w = lerp(*s.w, k/(s.n-1)); d = pts[min(k+1, s.n-1)]-pts[max(k-1, 0)]; nn = unit(np.cross(d, sd))*.018
            out += [p-sd*w+nn, p+sd*w+nn, p+sd*w-nn, p-sd*w-nn]
        s.d.set(i, np.array(out))
