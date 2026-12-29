"""BOILING POINT - 30 s anime short.  python film.py OUT [--frames a:b:step] [--res WxH] [--spp n] [--list f,f,f]"""
import sys, os, json, argparse, time
from fighters import *; from city import *; import setup
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--frames', default='0:9999:1'); ap.add_argument('--list'); ap.add_argument('--res', default='1920x1080'); ap.add_argument('--spp', type=int, default=6)
A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
setup.world(); setup.render_settings(*map(int, A.res.split('x')), A.spp); cam = setup.camera()
city = City(); fx = FX(); otto = Tetsu(); crane = Shion()
for b in (fx.puff, fx.deb, fx.spark): b.o.pass_index = 2
for c_ in city.cars: c_.o.pass_index = 3
LIPS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice/lips.json')))
sh_me = mesh('shadow', *lathe([(.001,0),(1,0)], 24), [glow_mat('shadowm',(.05,.04,.14),1,alpha=.5)]); shadows = [Dyn(f'shadow{i}', sh_me) for i in range(2)]
cupm = [mat('cup',(.98,.97,.93),metal=.6), mat('tea',(.75,.36,.10)), mat('cupb',(.10,.45,.70))]
cup = Dyn('cup', mesh('cup', *(lambda q: (q[0], q[1]))(join([(lathe(sm([(.03,0),(.12,.02),(.17,.12),(.19,.24)]),24),0),(lathe([(.001,.2),(.175,.2)],24),1),(lathe([(.183,.17),(.196,.17),(.2,.21),(.186,.21)],24),2),
      (tube([(0,.17,.2),(0,.27,.2),(0,.28,.11),(0,.13,.06)],[.022]*4,8),0),(lathe(sm([(.02,-.02),(.2,-.01),(.29,.03)]),24),0)])), cupm, True, join([(lathe(sm([(.03,0),(.12,.02),(.17,.12),(.19,.24)]),24),0),(lathe([(.001,.2),(.175,.2)],24),1),(lathe([(.183,.17),(.196,.17),(.2,.21),(.186,.21)],24),2),(tube([(0,.17,.2),(0,.27,.2),(0,.28,.11),(0,.13,.06)],[.022]*4,8),0),(lathe(sm([(.02,-.02),(.2,-.01),(.29,.03)]),24),0)])[2]))
HOT, MAG, W = (1,.55,.15), (1,.2,.75), (1,1,1)

# ---------------------------------------------------------------- pose library
OG = P(hl=(.62,.0,.05), hr=(.45,.05,-.02), fl=(.34,.32,0), fr=(-.32,-.32,0), crouch=.13, bend=.16, brow=.2)
OPR = P(OG, hr=(1.02,.42,.05), hl=(.22,.05,-.15), twist=.75, bend=.3, fl=(.5,.3,0), fr=(-.55,-.3,.05), crouch=.2, mouth=.8)
OPL = P(OG, hl=(1.02,-.42,.05), hr=(.22,-.05,-.15), twist=-.75, bend=.3, fl=(-.3,.3,0), fr=(.45,-.3,0), crouch=.2, mouth=.8)
OW = P(OG, hr=(-.55,-.35,-.1), hl=(.7,.0,.1), twist=-.7, crouch=.25)
OFLY = P(OG, pitch=1.15, hl=(.15,.2,.9), hr=(-.2,-.3,-.75), fl=(-.2,.22,.0), fr=(-.1,-.2,.35), crouch=0, bend=0, hp=-.9, mouth=.7)
OHURT = P(OG, pitch=-1.1, hl=(.7,.4,.35), hr=(.7,-.4,.3), fl=(.6,.35,.35), fr=(.5,-.3,.5), crouch=0, bend=.5, lid=.8, mouth=.9, brow=.9)
CI = P(hl=(-.18,.28,-1.2), hr=(-.18,-.28,-1.2), fl=(.05,.2,0), fr=(-.05,-.2,0), brow=.3)
CF = P(CI, hl=(.2,.75,-.7), hr=(.2,-.75,-.7), fl=(.1,.14,.1), fr=(-.35,-.14,.42), crouch=0)
CG = P(hl=(.75,-.1,.12), hr=(.5,.05,.0), fl=(.45,.2,0), fr=(-.45,-.2,0), crouch=.15, brow=.15)
CPR = P(CG, hr=(1.4,.35,-.25), hl=(-.2,.4,-.5), twist=.7, bend=.25, mouth=.7)
CHURT = P(CG, pitch=-.9, hl=(.9,.6,.5), hr=(.9,-.6,.4), fl=(.7,.2,.4), fr=(.5,-.2,.6), crouch=0, bend=.6, hp=-.4, lid=.6, mouth=1, brow=1)
CKICK = P(CG, roll=-.75, fl=(.1,.15,0), fr=(1.25,-.5,1.25), hl=(-.4,.6,.1), hr=(-.5,-.4,.2), twist=.3, mouth=.6)

class C: pass   # per-frame context
def lip(who):
    """mouth opening from the recorded voice, held on twos like limited animation"""
    t = C.start+C.u
    for n, l in LIPS.items():
        if l['who'] == who and l['t0']-.02 <= t < l['t0']+len(l['env'])/24+.05: e = l['env']; q = e[min(len(e)-1, max(0, int((t-l['t0'])*24)))]; return (0, .30, .62, 1.0)[q]
def act(o=None, c=None, tm=0.):
    """o, c: functions time -> pose"""
    for who, f, rib in ((otto, o, 'o'), (crane, c, 'c')):
        if f is None: continue
        p = f(tm); m = lip(rib)
        if m is not None: p = dict(p); p['mouth'] = m; p['brow'] = min(float(p['brow']), .1); p['lid'] = min(float(p['lid']), .15)
        C.B[rib] = who.pose(0, p)
        for i, (r, b, off, sd, dn, wd) in enumerate(who.rib):
            r.set(0, tm, lambda t, b=b, off=off: who.bones(f(t))[b] @ V(off), lambda t, b=b, sd=sd: (who.bones(f(t))[b].to_3x3() @ V(sd)).normalized(), dn, np.array(C.wind)*wd, i*1.3)
        x, y, z = [float(a) for a in p['pos']]
        if z < 4 and C.shadow: k = 1/(1+.35*max(z, 0)); shadows[rib == 'c'].set(0, Matrix.Translation((x, y, .03)) @ Matrix.Diagonal((.62*k, .46*k, 1, 1)))
def tk(*keys): return lambda t: track(keys, t)
def hand(w, s): return np.array((C.B[w]['ha'+s] @ V((0,0,.10 if w == 'o' else .16))))
def steam(t, n=16, size=.13, sp=2.5, col=(1,1,1), seed=0):
    """vents from both gauntlets"""
    for k in 'lr':
        m = C.B['o']['fa'+k]; q = np.array(m @ V((-.14,0,.25))); d = m.to_3x3() @ V((-.10,0,-.12)); fx.dust(t % .7+.7, q, max(4, n//2), sp, size*.75, .7, col, seed+ord(k), dirn=tuple(np.array(d.normalized())+[0,0,.5]), spread=.4, stag=1.4, rise=.6, drag=2)
def shake(t, t0, amp, dec=6.):
    if t < t0: return V((0,0,0))
    e = amp*math.exp(-dec*(t-t0)); f = int(t*24); r = np.random.RandomState(f+7).rand(3)-.5; return V(r*2*e)
def cars(sk=()):
    for i, (x, y, c) in enumerate(CARS):
        if i not in sk and not (C.n >= 13): city.cars[i].set(0, M((x, y, .0), (0,0,PI*(y > 0))))
def orbs(t, c, n=14, R=1.6, seed=3, s=.12):
    r = np.random.RandomState(seed).rand(n, 5); a = r[:, 0]*6.28+t*(2+2*r[:, 1]); q = R*(.6+.6*r[:, 2])
    p = np.array(c)+np.stack([q*np.cos(a), q*np.sin(a)*.8, (r[:, 3]-.5)*R*1.5+.2*np.sin(a*2)], 1)
    fx.deb.add(0, p, np.repeat(s*(.5+r[:, 4:5]*1.3), 3, 1), unit(r[:, :3]-.5), a*2, np.tile((.62,.45,.72), (n, 1)))

def facecam(w, dist, az, el, lens, roll=0., off=(0,0,0), s=V((0,0,0))):
    """camera placed around the drawn face; az measured from where the fighter looks"""
    h = C.B[w]['head'] @ V((.05,0,.15)); d = C.B[w]['root'].to_3x3() @ V((1,0,0)); a = math.atan2(d.y, d.x)+az
    return (h+V((dist*math.cos(a), dist*math.sin(a), el))+s, h+V(off)+s*.6, lens, roll)
# ---------------------------------------------------------------- shots: f(u action time, v camera time) -> (cam pos, target, lens, roll), post
def s1(u, v):
    act(lambda t: P(OG, pos=(-7,0,0), hl=(.45,.15,-.45), hr=(.45,-.15,-.45), crouch=.03+.015*math.sin(t*4), bend=.05), lambda t: P(CI, pos=(3.5,0,0), yaw=PI, crouch=.02*math.sin(t*3)), u); steam(u, 10, .1, 1.2)
    k = smooth(v/3.0); return (V((-10.6,-2.3,.45)).lerp(V((-9.8,-2.9,1.5)), k), (0,1.1,2.4), 24, .03*(1-k)), dict(title=u)
def s2(u, v):
    k = tk((0,P(OG,pos=(-7,0,0),hl=(.45,.5,-.5),hr=(.45,-.5,-.5),lid=.75,brow=.5,crouch=.05),'s'),(.45,P(OG,pos=(-7,0,0),hl=(.45,.5,-.5),hr=(.45,-.5,-.5),lid=.75,crouch=.05),'s'),(.62,P(OG,pos=(-7,0,0),hl=(.62,-.36,-.28),hr=(.62,.36,-.28),brow=.0,lid=.12,crouch=.05),'i'),(2.4,P(OG,pos=(-7,0,0),hl=(.62,-.36,-.28),hr=(.62,.36,-.28),brow=.0,lid=.12,crouch=.05),'s'))
    act(k, None, u); steam(u, 26, .16, 4 if u > .6 else 1.5)
    if u > .6: fx.sparks(u-.62, (-6.45,-.05,1.55), 36, 7, .16, .012, 1, life=.35)
    s = shake(v, .62, .03); return facecam('o', 1.72-.12*v, -.52+.05*v, -.12, 46, -.07, (0,0,-.035), s), dict(focus=((-6.9,0,2.15), .6 if u > .6 else .2), bgfx=((255,150,40),(175,25,30)) if u > 1.0 else None)
def s3(u, v):
    k = tk((0,P(CI,pos=(3.5,0,0),yaw=PI,brow=.4,lid=.4),'s'),(.25,P(CI,pos=(3.5,0,0),yaw=PI,brow=.4,lid=.4),'s'),(.65,P(CI,pos=(3.5,0,0),yaw=PI,hr=(.95,-.12,.02),hl=(.0,.5,-.9),brow=.0,lid=.15,mouth=.35,hp=.12),'o'),(1.8,P(CI,pos=(3.5,0,.1),yaw=PI,hr=(.95,-.12,.06),hl=(.0,.5,-.9),brow=.0,lid=.12,mouth=.6,hp=.12),'s'))
    act(None, k, u); h = hand('c', 'r')+[0,0,.10]; g = smooth((u-.5)/.5); fx.glow('mag', h, .075*g*(1+.12*math.sin(u*40)), 1.8, 30*g)
    if g > .1: orbs(u, h+[0,0,.1], 9, .27, 3, .022); fx.sparks((u*1.0) % .4, h, 14, 2.5, .12, .01, int(u/.4), k='mag', life=.4, g=-2)
    return facecam('c', 1.85-.1*v, .50-.06*v, -.22, 46, .08, (0,0,-.07)), dict(focus=(h, .6*g), bgfx=((190,30,150),(35,10,70)) if u > .42 else None)
HIT4 = .72
def s4(u, v):
    # charge and fist clash, then slow motion
    T = u if u < HIT4 else HIT4+(u-HIT4)*.35 if u < 1.5 else HIT4+.78*.35+(u-1.5)
    o = tk((0,P(OG,pos=(-13,0,0),pitch=.5,**{'hr':(-.5,-.3,-.2)}),'s'),(HIT4-.1,P(OW,pos=(-1.6,0,.1),pitch=.45),'i'),(HIT4,P(OPR,pos=(-.98,0,.12),pitch=.2),'l'),(1.0,P(OPR,pos=(-1.0,0,.12),pitch=.18),'l'),(1.4,P(OG,pos=(-5,0,0),pitch=-.15),'o'))
    c = tk((0,P(CF,pos=(13,0,.2),yaw=PI,pitch=.6),'s'),(HIT4-.1,P(CG,pos=(1.8,0,.0),yaw=PI,pitch=.5,hr=(-.5,-.3,.1),twist=-.6),'i'),(HIT4,P(CPR,pos=(1.12,0,0),yaw=PI,pitch=.3,crouch=.2),'l'),(1.0,P(CPR,pos=(1.14,0,0),yaw=PI,pitch=.28,crouch=.2),'l'),(1.4,P(CG,pos=(5.5,0,0),yaw=PI),'o'))
    act(o, c, T); h = T-HIT4
    for i in range(6):   # sprint puffs
        a = i*.12; fx.dust(T-a, (-13+11*(a/HIT4)**2.5,0,.1), 7, 2, .3, .6, seed=i); fx.dust(T-a, (13-11*(a/HIT4)**2.5,0,.1), 7, 2, .3, .6, seed=i+9)
    P0 = (0.05,-.12,1.85)
    if h >= 0:
        fx.glow('white', P0, .5*math.exp(-h*5), 2.2, 300*math.exp(-h*5)); fx.ring(P0, (.75,-.65,.1), h, 7, .5, .6); fx.ring((0,0,.3), (0,0,1), h, 13, .6, .7)
        fx.sparks(h, P0, 90, 24, .6, .04, 2); fx.sparks(h, P0, 40, 18, .5, .035, 3, k='mag'); fx.dust(h, (0,1.0,.1), 40, 24, .7, 1.1, ring=True); fx.rubble(h, (0,0,.2), 70, 10, .24, 4, up=2)
    C.cr = [(0,0,4.2*smooth(h*9),.75,h if 0 < h < 1 else None)]
    s = shake(v, HIT4, .35, 3)
    if v < .38: ox = float(o(v)['pos'][0]); q = (V((ox+2.7,-3.7,1.0))+s, V((ox+.9,0,1.45)), 24, .08)
    else: q = (V((0+.25*v,-7.0+.9*(v-.4),1.1))+s, V((0,0,1.65))+s*.5, 27, -.04)
    f = u-HIT4; return q, dict(focus=(P0, 0 if f < 0 else max(.25, 1-f)), streak=1.0 if v < .38 else .55 if f < 0 else 0, neg=0 <= f < .125, sfx=('ドン!!', .70, .20, f, 1.0, 12))
def s5(u, v):
    X = lambda d, x, z=0., **k: P(d, pos=(x*.74,0,z*.35), **k)
    o = tk((0,X(OG,-2.6),'s'),(.14,X(OW,-1.6),'i'),(.24,X(OPR,-1.0,.35),'i'),(.42,X(OG,-1.1,.2),'s'),(.54,X(OPL,-.95,.45),'i'),(.76,X(OG,-1.3),'s'),(.92,X(OG,-1.45,.0,hl=(.5,-.35,.25),hr=(.5,.35,.2),crouch=.25,lid=.5),'i'),(1.08,X(OW,-1.4,.1,crouch=.35),'s'),(1.22,X(OPR,-.95,.5),'i'),(1.4,X(OPL,-.9,.75,bend=.1,hl=(.85,-.4,.5)),'i'),(1.62,X(OG,-1.0,.3),'s'),(1.9,X(OG,-1.1,.0,hl=(.5,-.3,.3),lid=.0,brow=.9),'s'),
      (2.1,X(OHURT,-1.7,.5),'i'),(2.5,P(OHURT,pos=(-3.4,3.4,2.2),pitch=-1.7),'l'),(2.8,P(OHURT,pos=(-4.4,6.2,3.6),pitch=-2.6),'l'))
    Y = lambda d, x, z=0., **k: P(d, pos=(x*.74,0,z*.35), yaw=PI, **k)
    c = tk((0,Y(CG,2.4),'s'),(.16,Y(CG,1.0),'s'),(.24,Y(CG,.95,0,hl=(.55,-.4,-.35),hr=(.55,.4,-.3),crouch=.4,bend=.1),'i'),(.42,Y(CG,1.0),'s'),(.54,Y(CG,1.15,0,crouch=.95,bend=.35,fl=(.7,.3,0),fr=(-.7,-.3,0)),'i'),(.74,Y(CG,1.0,0,crouch=.5,hr=(-.3,-.3,-.1),twist=-.6),'s'),(.92,Y(CPR,.75,0,crouch=.7),'i'),(1.08,Y(CG,.9),'s'),(1.22,Y(CHURT,1.1,.1,pitch=.35,bend=.7),'i'),(1.4,Y(CHURT,1.35,.35,pitch=-.6),'i'),(1.62,Y(CG,1.7,0,crouch=.5),'o'),(1.86,Y(CG,.9,.3,crouch=.6,twist=-1.),'s'),(2.0,Y(CKICK,.35,.4,brow=0),'i'),(2.25,Y(CKICK,.3,.45,brow=0),'s'),(2.8,Y(CG,.6,0),'s'))
    act(o, c, u)
    for t0, p, k, big in ((.24,(-.1,-.2,1.95),'hot',.7),(.54,(.0,-.2,2.2),'hot',.6),(.92,(-.65,-.2,1.7),'mag',.8),(1.22,(.2,-.2,2.1),'hot',1),(1.4,(.5,-.2,2.75),'hot',1.1),(2.03,(-.9,-.2,1.9),'mag',1.7)):
        h = u-t0; p = (p[0]*.7, -.12, p[2]*.95)
        if h >= 0: fx.glow(k, p, .26*big*math.exp(-h*13) if h < .3 else 0, 1.9, 60*big*math.exp(-h*10)); fx.sparks(h, p, int(26*big), 13*big, .4, .03, int(t0*50), k=k, life=.35); fx.ring(p, (.6,-.75,.2), h, 1.7*big, .2, .35); fx.dust(h, (p[0],0,.1), int(12*big), 9, .4, .7, ring=True, seed=int(t0*9))
    fx.dust(u, (0,0,.1), 30, 1, .5, 2.4, box_=(12,8,.1), seed=60); fx.rubble(9, (0,0,.2), 70, 10, .24, 4, up=2); C.cr = [(0,0,4.2,.75,None)]
    a = -1.95+.62*v; s = sum((shake(v, q, b, 9) for q, b in ((.24,.1),(.54,.1),(.92,.14),(1.22,.16),(1.4,.18),(2.03,.4))), V((0,0,0)))
    last = max([q for q in (.24,.54,.92,1.22,1.4,2.03) if q <= u], default=-9)
    return (V((4.3*math.cos(a), 4.3*math.sin(a), 1.25+.25*math.sin(v*2)))+s, V((-.1-.9*smooth((v-2)/.5), 1.0*smooth((v-2)/.5), 1.6)), 27, .12*math.sin(v*2.2)), dict(focus=((0,0,2), .8*math.exp(-6*(u-last))), neg=0 <= u-2.03 < .09, streak=.5 if u < .15 else 0)
def s6(u, v):
    f = lambda t: P(OHURT, pos=tuple(V((-3,-3,2.6)).lerp(V((0,11.5,7)), clamp(t/.32)) if t < .32 else V((0,11.5+(t-.32)*20,7))), yaw=-1.25, pitch=-1.35-t*2)
    act(f, None, u); h = u-.32; C.bld['B1'] = ('burst', h, dict(at=(0,11,7.6), dir=(0,1,.0), r=4.2, sp=32)) if h > 0 else None
    if h >= 0: fx.dust(h, (0,10.6,7.6), 60, 17, 1.5, 1.6, dirn=(0,-1,.1), spread=1.0); fx.rubble(h, (0,10.8,7.6), 90, 13, .34, 6, dirn=(0,-1,.4), spread=.9); fx.glow('white', (0,10.4,7.6), 1.6*math.exp(-h*9), 1.8, 250*math.exp(-h*8)); fx.ring((0,10.4,7.6), (0,1,0), h, 9, .5, .6); fx.sparks(h, (0,10.4,7.6), 60, 24, .8, .06, 5, dirn=(0,-1,0), spread=1)
    C.cr = [(0,0,4.2,.75,None)]; s = shake(v, .32, .55, 4)
    return (V((-5.5+.7*v,-6.8,1.3))+s, V((-.6,8,5.6+.4*v)), 23, .10), dict(focus=((0,11,7.4), 1-smooth(abs(h)*1.2)*.6), streak=0, neg=0 <= h < .09, sfx=('ドガァン!', .30, .24, h, .8, -10))
def s7(u, v):
    land = .72
    def f(t):
        if t < .2: return P(OHURT, pos=(0,15,8), yaw=-PI/2, pitch=-2.2)
        if t < land: k = (t-.2)/(land-.2); return P(OHURT, pos=(0,21.5+k*7,8+3.2*k-11.2*k*k), yaw=-PI/2, pitch=-2.2-k*4.08)
        k = 1-math.exp(-(t-land)*4.2); return P(OG, pos=(0,28.5+4.2*k,0), yaw=-PI/2, crouch=.42, bend=.55, fl=(.6,.45,0), fr=(-.55,-.4,0), hl=(.55,.25,-.95), hr=(-.3,-.6,-.3), brow=.05, hp=-.35, mouth=.5)
    act(f, None, u); h = u-.2
    C.bld['B1'] = ('burst', h+.33, dict(at=(0,11,7.6), dir=(0,1,0), r=4.2, sp=32, fall=.75, lean=3.))
    if h >= 0: fx.dust(h, (0,21.4,7.8), 50, 15, 1.3, 1.5, dirn=(0,1,.1), spread=.9); fx.rubble(h, (0,21.3,7.8), 80, 15, .3, 8, dirn=(0,1,.25), spread=.7); fx.ring((0,21.5,7.8), (0,1,0), h, 8, .45, .5)
    l = u-land
    if l >= 0:
        for i in range(5): fx.dust(l-i*.07, (0,28.5+4.2*(1-math.exp(-i*.07*4.2)),.1), 12, 5, .5, .9, seed=30+i)
        fx.sparks(l, (0,29,.2), 40, 10, .35, .03, 9, dirn=(0,-1,.6), spread=.8)
        fx.dust(l-.25, (0,20,1), 90, 13, 2.3, 2.2, box_=(16,8,5), stag=.5, ring=True, seed=44)
    s = shake(v, .2, .3)+shake(v, land, .3)+shake(v, 1.0, .15, 1)
    return (V((3.6,38.2-.3*v,.95))+s, V((0,25,4.6-1.7*smooth((v-.3)/.6))), 23, -.07), dict(focus=((0,24,5), .55 if u < .75 else .1), sfx=('ゴゴゴゴ', .17, .22, u-.95, .75, 8))
def s8(u, v):
    ht = (.95, 1.42); X = lambda t: -13+9.5*smooth(t/1.0)*.9+5*max(0, t-.6)
    o = tk((0,P(OG,pos=(-11.5,0,0),pitch=.35),'s'),(.8,P(OW,pos=(-7.4,0,.5),pitch=.3),'l'),(.95,P(OPR,pos=(-6,0,.8),pitch=.2),'i'),(1.28,P(OPL,pos=(-3.6,0,.5),twist=.7,hl=(-.5,.4,0)),'l'),(1.42,P(OPL,pos=(-2.4,0,1.3)),'i'),(1.65,P(OG,pos=(-.8,0,0),crouch=.5,bend=.4),'s'),(2.4,P(OFLY,pos=(6,0,8.5),pitch=.55,hr=(.2,-.1,.95)),'i'))
    def run(t):
        p = o(t)
        if t < .75: a = t*17; p['fl'] = np.array((.5*math.sin(a),.25,max(0,.35*math.cos(a)))); p['fr'] = np.array((-.5*math.sin(a),-.25,max(0,-.35*math.cos(a)))); p['hl'] = np.array((-.45*math.sin(a),.1,-.3)); p['hr'] = np.array((.45*math.sin(a),-.1,-.3))
        return p
    c = tk((0,P(CF,pos=(6.6,0,3.2),yaw=PI,hl=(.6,.5,.5),hr=(.6,-.5,.5),brow=0,mouth=.5),'s'),(.5,P(CF,pos=(6.6,0,4.2),yaw=PI,hl=(.4,.6,.8),hr=(.4,-.6,.8),brow=0,mouth=.7),'s'),(.62,P(CPR,pos=(6.4,0,4.2),yaw=PI,fr=(-.4,-.14,.4)),'i'),(1.0,P(CF,pos=(6.5,0,4.3),yaw=PI,hl=(-.2,.6,.6)),'s'),(1.1,P(CG,pos=(6.4,0,4.3),yaw=PI,hl=(1.3,-.3,0),twist=-.6,fr=(-.4,-.14,.4)),'i'),(2.4,P(CF,pos=(6.9,0,4.6),yaw=PI,brow=.9,mouth=.6,lid=0),'s'))
    act(run, c, u); fx.shell('mag', (6.6,0,5.4+.4*min(u,1)), (1.5+.1*math.sin(u*30),1.4,2.1)); orbs(u, (6.6,0,5.6), 26, 3.2, 5, .26); steam(u, 20, .16, 4)
    st = {1:(-6,7.4), 2:(5,-7.6), 3:(12,7.5)}
    for j, (ci, tt) in enumerate(((2, ht[0]), (3, ht[1]), (1, 9))):
        sx, sy = st[ci]; lift = V((5.5+3.4*j, (-1.8,2.2,3.6)[j], 6.2+j*.8)); k = smooth(u/.5); p = V((sx,sy,0)).lerp(lift, k); tl = tt-.38
        end = V((-4.9,0,1.5)) if j == 0 else V((-1.3,0,2.1))
        if u >= tl: p = lift.lerp(end, (u-tl)/.38)
        if u < tt: city.cars[ci].set(0, M(p, (u*2.2*k+j, u*3*k, u*1.5+j))); fx.shell('mag', p+V((0,0,.7)), (2.5*k,1.5*k,1.4*k)) if k > .2 and j < 2 else None
        h = u-tt
        if h >= 0:
            cc = (.08,.42,.75) if False else [(.98,.72,.12),(.9,.9,.88)][j]
            fx.rubble(h, tuple(end), 70, 15, .24, 20+j, dirn=(.4,0,.5), spread=1.1, col=cc); fx.glow('hot', end, .95*math.exp(-h*9), 1.7, 200*math.exp(-h*8)); fx.dust(h, tuple(end), 34, 13, .9, .9, col=(1,.62,.30) if h < .25 else (.45,.42,.5), seed=j); fx.sparks(h, tuple(end), 60, 20, .5, .04, 40+j); fx.ring(end, (.7,-.7,.2), h, 5, .35, .5)
    j = u-1.75
    if j > 0: fx.dust(j, (-.6,0,.1), 40, 16, .7, 1., ring=True, seed=70)
    C.skip = (1,2,3); C.cr = [(0,0,4.2,.75,None),(-.8,0,2.2*smooth(j*9),.4,None)]
    ox = float(run(v)['pos'][0]); s = shake(v, ht[0], .3)+shake(v, ht[1], .35)+shake(v, 1.75, .2)
    last = max([q for q in ht if q <= u], default=-9)
    return (V(((ox+6)*.5+.6,-8.9,.9))+s, V(((ox+6)*.5,0,3.1+3*max(0,v-1.65))), 21, .05), dict(focus=((ox,0,2), .85*math.exp(-5*(u-last))), neg=0 <= u-ht[1] < .045, streak=.35 if u < .9 else 0)
HIT9 = .55
def s9(u, v):
    T = u if u < HIT9 else HIT9+(u-HIT9)*.25 if u < HIT9+.45 else HIT9+.1125+(u-HIT9-.45)*1.05
    P1 = V((4,26,33)); Tw = V((34,48,35)); hx = HIT9+.1125
    o = tk((0,P(OFLY,pos=(-6,15,22),yaw=.8,pitch=.7),'s'),(HIT9-.12,P(OW,pos=(2.6,24.6,30.6),yaw=.8,pitch=.2),'l'),(HIT9,P(OPR,pos=(3.45,25.45,31.85),yaw=.8,hr=(.85,.4,.55),bend=-.1),'i'),(1.0,P(OPR,pos=(4,26,32.4),yaw=.7,hr=(.85,.4,.55),bend=-.1),'o'),(3,P(OG,pos=(4.5,26.5,32),yaw=.7),'s'))
    def c(t):
        if t < hx: return track([(0,P(CF,pos=(4,26.4,29),yaw=.8+PI,brow=.8),'s'),(HIT9-.05,P(CG,pos=(4.2,26.4,31.4),yaw=.8+PI,fr=(-.4,-.14,.4)),'l'),(HIT9,P(CHURT,pos=(4.25,26.45,31.6),yaw=.8+PI,pitch=-.5),'i'),(hx,P(CHURT,pos=(4.7,27,32),yaw=.8+PI,pitch=-.8),'l')], t)
        k = (t-hx)/.38; return P(CHURT, pos=tuple(V((4.7,27,32)).lerp(Tw, k)), yaw=.8+PI, pitch=-1.2-k*1.5)
    act(o, c if T < hx+.6 else None, T); h = T-HIT9; q = (4.0,26.0,33.85)
    if h >= 0: fx.glow('white', q, .7*math.exp(-h*6), 1.8, 400*math.exp(-h*6)); fx.sparks(h, q, 90, 28, .9, .06, 3); fx.ring(q, (.7,.7,.3), h, 11, .5, .6); fx.dust(h, q, 9, 14, .6, .6, col=W)
    m = T-(hx+.33); Cc = V(C.B['c']['chest'].translation) if 'c' in C.B else Tw
    if hx < T: fx.ray('white', (4.7,27,33.5), Cc, .28*math.exp(-3*max(T-hx,0)), 2.2)
    if m >= 0:
        C.bld['T'] = ('topple', m*1.6, dict(at=(28,46,35), dir=(.8,.5,0), r=6.5, z=31.))
        for e, sd in (((29,44,35), 1),((38,50,36), 2)): fx.dust(m-.08*(sd-1), e, 60, 20, 2.6, 2.4, dirn=(-.7,-.4,.1) if sd == 1 else (.7,.4,.1), spread=1.1, seed=sd); fx.rubble(m-.08*(sd-1), e, 90, 18, .7, sd, dirn=(-.7,-.5,.2) if sd == 1 else (.7,.5,.2), spread=.9)
        fx.ring((28,43,35), (.8,.55,0), m, 14, .5, .8); fx.dust(m-.35, (34,48,31), 70, 14, 3., 2.2, box_=(16,12,2), ring=True, stag=.5, seed=8)
    s = shake(v, HIT9, .35, 4)+shake(v, 1.35, .8, 2.5); k = smooth((v-.88)/.26)
    return (V((8.0,21.9,32.5))+s, V((3.7,25.9,33.0)).lerp(V((31,46.5,34)), k), 32-9*k, .14-.2*k), dict(focus=(q if m < 0 else (30,44,35), max(0, .95-abs(u-HIT9)*1.2) if m < 0 else .7*math.exp(-m*2)), neg=0 <= u-HIT9 < .125, sfx=('ズドォン!!', .28, .25, m, .9, -8), streak=.9 if .86 < v < 1.16 else 0, bgfx=((255,120,30),(120,10,20)) if 0 <= u-HIT9 < .33 else None)
def s10(u, v):
    X = lerp(.1, -3.6, smooth((u-1.15)/1.05)); o = tk((0,P(OG,pos=(-6.6,0,0)),'s'),(.3,P(OG,pos=(-6.6,0,0),hl=(.2,-.2,-.3),hr=(.2,.2,-.3),crouch=.3,bend=.2),'s'),(.42,P(OG,pos=(-6.6,0,0),hl=(.95,-.34,.05),hr=(.95,.34,.05),crouch=.28,bend=.2,mouth=1,brow=0,fl=(.6,.4,0),fr=(-.6,-.4,0)),'i'),(1.2,P(OG,pos=(-6.7,0,0),hl=(.95,-.34,.05),hr=(.95,.34,.05),crouch=.3,bend=.2,mouth=1,brow=0,fl=(.6,.4,0),fr=(-.6,-.4,0)),'s'),(2.3,P(OG,pos=(-7.3,0,0),hl=(.7,-.34,.1),hr=(.7,.34,.1),crouch=.5,bend=.1,mouth=1,brow=.6,lid=.4,fl=(.6,.4,0),fr=(-.6,-.4,0)),'s'))
    c = tk((0,P(CF,pos=(6.4,0,.4),yaw=PI),'s'),(.3,P(CF,pos=(6.4,0,.4),yaw=PI,hl=(.1,-.1,.0),hr=(.1,.1,.0),brow=0),'s'),(.42,P(CF,pos=(6.4,0,.4),yaw=PI,hl=(1.35,-.36,-.35),hr=(1.35,.36,-.35),bend=.15,brow=0,mouth=1,lid=.05),'i'),(2.6,P(CF,pos=(5.6,0,.5),yaw=PI,hl=(1.35,-.36,-.35),hr=(1.35,.36,-.35),bend=.15,brow=-.1,mouth=1.2,lid=.0),'s'))
    act(o, c, u); a, b = (hand('o','l')+hand('o','r'))/2, (hand('c','l')+hand('c','r'))/2; g = smooth(u/.35); wob = 1+.12*math.sin(u*55)
    if u < .42: fx.glow('hot', a, .3*g*wob, 1.8, 40*g); fx.glow('mag', b, .3*g*wob, 1.8)
    else:
        k = smooth((u-.42)/.12); m = V((X,-.1,1.85+.0*X)); fx.ray('hot', a, V(a).lerp(m, k), .30*wob, 1.8); fx.ray('mag', b, V(b).lerp(m, k), (.32+.12*smooth((u-1.1)/.8))*wob, 1.8)
        r = .78*k*wob*(1+.35*smooth((u-1.2)/1.2)); fx.glow('white', m, r, 1.55, 260); fx.sparks((u-.42) % .5, m, 60, 17, .5, .04, int((u-.42)/.5)); fx.sparks((u-.2) % .5, m, 60, 17, .5, .04, 9+int((u-.2)/.5), k='mag')
        fx.ring(m, (.8,-.6,.1), (u-.42) % .45, 4.5, .45, .4); fx.dust((u-.42) % .9+.9, (X,0,.1), 60, 17, .6, .9, ring=True, stag=1.8, seed=4)
        orbs(u, (X,2.5,3), 22, 5.5, 8, .16)
    fin = smooth((u-2.25)/.4)
    if fin > 0: fx.glow('white', (X-1.5,0,1.6), 9*fin, 1.2, 900)
    C.cr = [(0,0,4.2,.75,None),(X,0,3.4*smooth((u-.4)*3),.8,None)]; s = shake(v, .42, .16, .15)
    return (V((-.2-1.0*smooth(v/2.6),-9.4+1.4*smooth(v/2.6),.95))+s, V((-.2-1.0*smooth((v-1.1)/1.2),0,2.15)), 20, .05*math.sin(v*1.5)), dict(focus=((X,0,1.8), .0 if u < .42 else .35), flash=clamp((v-2.4)/.3), neg=.42 <= u < .5)
def s11(u, v):
    k0 = dict(pos=(-9,0,-.55), crouch=.42, bend=.7, fl=(.45,.3,0), fr=(-.55,-.3,0), hl=(.45,.1,-.75), hr=(.5,-.1,-.8))
    f = tk((0,P(k0,hp=.55,lid=1,brow=.5),'s'),(.6,P(k0,hp=.5,lid=1,brow=.5),'s'),(.95,P(k0,hp=-.35,bend=.45,lid=.05,brow=-.1),'o'),(2.2,P(k0,hp=-.42,bend=.38,crouch=.36,lid=.0,brow=-.15,mouth=.9),'s'))
    act(f, None, u); e = smooth((u-.7)/.6); steam(u, int(14+50*e), .12+.16*e, 2+9*e); C.cr = [(-8.6,0,5.,1.0,None)]
    fx.dust(u+1, (-8,1.5,-.2), 26, 1.2, .5, 2.6, col=(.80,.76,.80), box_=(9,7,.3), stag=1.5); fx.rubble(9, (-8.6,0,.2), 60, 8, .25, 4, up=2, floor=-.4)
    c = V((-9,0,.9))
    if e > .02: [fx.sparks(.05+((u+k*.045) % .36), (-9.45,.25,-.5), 13, 8.5*e, .62, .15, k*7+int((u+k*.045)/.36), dirn=(-.08,0,1), spread=.75, g=-3, life=.5) for k in range(8) if e > .05]; fx.sparks(u % .45, (-9,0,-.3), 50, 7, .35, .025, int(u/.45), dirn=(0,0,1), spread=1.1, g=-5, life=.45); orbs(u, (-9.6,1.9,1.1), 18, 1.5, 9, .07*e)
    s = shake(v, .8, .02, .1); return facecam('o', 1.95-.18*v, -.5, .02+.02*v, 46, .06, (0,0,-.05), s), dict(focus=((-8.8,0,1.1), .75*e), bgfx=((255,175,40),(200,30,20)) if u > 1.25 else None)
def s7b(u, v):
    f = tk((0,P(CF,pos=(6.6,0,3.2),yaw=PI,hl=(.4,.8,.2),hr=(.7,-.6,.3),brow=0,hp=.10),'s'),(.75,P(CF,pos=(6.6,0,3.25),yaw=PI,hl=(.4,.8,.2),hr=(.7,-.6,.3),brow=0,hp=.10),'s'),(.95,P(CF,pos=(6.6,0,3.3),yaw=PI,hl=(.2,.9,.5),hr=(.95,-.35,.25),brow=-.1,hp=-.05,bend=.15),'o'),(1.7,P(CF,pos=(6.6,0,3.35),yaw=PI,hl=(.2,.9,.5),hr=(.95,-.35,.25),brow=-.1,hp=-.05,bend=.15),'s'))
    act(None, f, u); orbs(u, C.B['c']['head'].translation+V((.9,1.0,0)), 9, 1.0, 5, .06); s = shake(v, .85, .02, 1)
    return facecam('c', 1.6-.12*v, .42, -.20, 44, -.09, (0,0,-.05), s), dict(focus=((6.4,0,5.5), .65), bgfx=((150,40,190),(25,8,60)))
def s8b(u, v):
    f = tk((0,P(OG,pos=(-1,0,0),brow=-.1,lid=.05,hp=.12,bend=.3,hl=(.7,-.1,.1),hr=(.5,.0,.0)),'s'),(1.1,P(OG,pos=(-.8,0,0),brow=-.15,lid=0,hp=-.05,bend=.35,hl=(.75,-.1,.0),hr=(.5,.0,-.05)),'o'))
    act(f, None, u); steam(u, 20, .10, 4); s = shake(v, .1, .035, .6); return facecam('o', 1.42-.14*v, -.42, -.06, 42, .10, (0,0,-.045), s), dict(focus=((-.6,0,2.1), .85), bgfx=((255,165,30),(195,25,25)))
HIT12 = .72
def s12(u, v):
    T = u if u < HIT12 else HIT12+(u-HIT12)*.3 if u < 1.05 else HIT12+.1+(u-1.05)*1.4
    o = tk((0,P(OFLY,pos=(-9,0,.1),pitch=1.1),'s'),(.2,P(OFLY,pos=(-8.6,0,.1),pitch=1.1,crouch=.2),'s'),(HIT12-.12,P(OW,pos=(5.4,0,-.05),crouch=.35,pitch=.6,hr=(-.4,-.2,-.7)),'i'),(HIT12,P(OPR,pos=(6.42,0,.2),hr=(.55,.35,.85),bend=-.25,pitch=-.1,twist=.6),'i'),(HIT12+.1,P(OPR,pos=(6.5,0,.6),hr=(.5,.35,.9),bend=-.25,pitch=-.1,twist=.6),'l'),(1.5,P(OPR,pos=(6.5,0,24),hr=(.4,.3,.95),bend=-.2,twist=.5),'i'))
    c = tk((0,P(CF,pos=(8,0,.4),yaw=PI,hl=(.5,.3,-.2),mouth=.7,brow=.1),'s'),(HIT12-.12,P(CG,pos=(7.4,0,.1),yaw=PI,brow=1,lid=0,mouth=.8,pitch=-.15),'s'),(HIT12,P(CHURT,pos=(7.12,0,.1),yaw=PI,pitch=-.25,hp=-.9),'i'),(HIT12+.1,P(CHURT,pos=(7.2,0,.55),yaw=PI,pitch=-.4,hp=-1.),'l'),(1.5,P(CHURT,pos=(7.6,0,27),yaw=PI,pitch=-1.2),'i'))
    act(o, c, T); q = np.array((6.98,-.12,2.5)); op = o(T)['pos']
    for i in range(12):
        a = .2+i*.043; p = o(a)['pos']
        if a < HIT12-.05: fx.dust(T-a, (p[0]-.6,0,.5), 9, 5, .5, .8, W, i, dirn=(-1,0,.2), spread=.9)
    if T < HIT12: fx.shell('hot', op+np.array((.3,0,1.2)), (1.8,1.0,1.2)); fx.light(op+[1,-1,1], 60, HOT); fx.sparks((T*2) % .4, op+[0,0,1], 30, 14, .6, .04, 3, dirn=(-1,0,.1), spread=.4)
    h = T-HIT12
    if h >= 0:
        fx.glow('white', q, .55*math.exp(-h*6), 1.8, 400*math.exp(-h*5)); fx.sparks(h, q, 110, 26, .8, .05, 6, dirn=(.1,0,1), spread=.9); fx.ring(q, (0,0,1), h, 8, .45, .6); fx.ring((6.8,0,.3), (0,0,1), h, 14, .6, .7); fx.dust(h, (6.8,1.2,.1), 40, 24, .55, 1.0, ring=True); fx.rubble(h, (6.8,0,.2), 60, 13, .25, 12, up=3)
        if h > .1: fx.ray('hot', (6.8,0,.3), op+[0,0,.6], .45*math.exp(-(h-.1)*2), 2.2)
    C.cr = [(-8.6,0,5.,1.0,None),(6.8,0,3.6*smooth(h*9),.8,h if h > 0 else None)]; s = shake(v, HIT12, .4, 4); k = smooth((v-.2)/.5); up = max(0, v-1.05)
    return (V((1.4+3.4*k,-4.7,1.0))+s, V((-3.2+9.9*k,0,1.4+.5*k+34*up*up)), 22, -.09*k), dict(focus=(q, .3 if h < 0 else .95-h), streak=.7 if .2 < u < HIT12 else 0, neg=0 <= u-HIT12 < .125)
HIT13 = .85
def s13(u, v):
    T = u if u < HIT13 else HIT13+(u-HIT13)*.18 if u < 1.4 else HIT13+.1+(u-1.4)*1.3
    Z = 125
    o = tk((0,P(OFLY,pos=(-1.6,0,Z-14.3),pitch=.1,hl=(.2,.1,.95),hr=(.2,-.1,.95)),'s'),(.42,P(OG,pos=(-1.3,0,Z+2.8),pitch=-.35,hl=(-.25,-.35,.95),hr=(-.25,.35,.95),bend=-.35,fl=(-.4,.3,.35),fr=(-.5,-.3,.45),mouth=1,brow=0),'o'),(HIT13-.1,P(OG,pos=(-1.35,0,Z+2.9),pitch=-.45,hl=(-.4,-.35,.9),hr=(-.4,.35,.9),bend=-.45,fl=(-.5,.3,.4),fr=(-.6,-.3,.5),mouth=1,brow=-.1),'s'),(HIT13,P(OG,pos=(-1.1,0,Z+1.75),pitch=.55,hl=(.85,-.38,-.25),hr=(.85,.38,-.25),bend=.6,fl=(-.4,.3,.3),fr=(-.5,-.3,.5),mouth=1,brow=-.1),'i'),(2,P(OG,pos=(-1.1,0,Z+1.65),pitch=.6,hl=(.75,-.38,-.6),hr=(.75,.38,-.6),bend=.6,fl=(-.4,.3,.3),fr=(-.5,-.3,.5),mouth=.8,brow=-.1),'s'))
    def c(t):
        if t < HIT13+.1: k = smooth(t/.6); return P(CHURT, pos=(.8,0,Z-9+9.5*k-1.2*max(0,t-HIT13)*4), yaw=PI, pitch=-1.45-.5*k*.2, brow=1, lid=0, mouth=1)
        q = t-HIT13-.1; return P(CHURT, pos=(.9+q*4,0,Z+.0-q*110), yaw=PI, pitch=-1.7)
    act(o, c, T); city.deck.hide_render = False; city.deck.location.z = 10; h = T-HIT13; q = np.array((.0,-.2,Z+2.35))
    f = (hand('o','l')+hand('o','r'))/2; ch = smooth((u-.35)/.45)
    if h < 0: fx.glow('hot', f, .42*ch*(1+.1*math.sin(u*60)), 1.8, 120*ch); fx.sparks(u % .4, f, 60, 9, .45, .035, int(u/.4), g=0, life=.4); steam(u, 40, .22, 8)
    else:
        fx.glow('white', q, 1.2*math.exp(-h*4.5), 1.7, 500*math.exp(-h*4)); fx.sparks(h, q, 160, 30, 1., .06, 7); fx.ring(q, (.0,.25,1), h, 15, .5, .7); fx.ring(q, (.3,.2,1), h-.04, 9, .5, .6); fx.dust(h, tuple(q), 40, 20, 1., .9, W)
        if T > HIT13+.1: fx.ray('hot', q, C.B['c']['chest'].translation, .7, 2)
    s = shake(v, HIT13, .5, 3); return (V((-.2+.4*v,-4.9-.6*v,Z+1.2-.7*v))+s, V((-.1,0,Z+3.0+.3*smooth(v/.4)-6*max(0,v-1.45)**1.5)), 25, .13-.1*v), dict(focus=(q, .55 if h < 0 else 1-h*.8), neg=0 <= u-HIT13 < .17, attack=u, bgfx=((255,190,40),(190,20,30)) if .45 < u < HIT13+.45 else None)
def s14(u, v):
    t0 = .42; h = u-t0; p = V((26,-6,120)).lerp(V((0,0,0)), clamp(u/t0)); act(None, None, u)
    if h < 0: fx.glow('white', p, 1.7, 1.8, 200); fx.ray('hot', p, V((26,-6,120)).lerp(V((0,0,0)), max(0, clamp(u/t0)-.35)), 1.1, 2); fx.sparks(.05, p, 60, 20, 1.6, .12, int(u*24), dirn=(.2,0,1), spread=.4)
    for n, b in city.B.items():
        if b.des and n not in ('B1','T') and h > 0: C.bld[n] = ('collapse', h, dict(at=(0,0,0), sp=30., t0=.06, f=17, up=9))
    if h >= 0:
        e = 1-math.exp(-h*4); fx.glow('white', (0,0,1), 13*e*math.exp(-max(0,h-.42)*3.0), 1.25, 2000); fx.shell('hot', (0,0,0), (24*e*(1 if h < .7 else 0),)*3) if h < .5 else None
        fx.ring((0,0,1.5), (0,0,1), h, 60, .9, 1.2); fx.ring((0,0,9), (0,0,1), h-.05, 34, .7, .9)
        fx.dust(h, (0,0,1), 170, 70, 6.0, 2.6, ring=True, seed=5, col=tuple(np.array((1.25,.62,.22))*(1-smooth(h/.9))+np.array((1,.90,.76))*smooth(h/.9))); fx.dust(h-.1, (0,0,4), 90, 34, 5.5, 2.8, dirn=(0,0,1), spread=.45, seed=6, rise=3, col=tuple(np.array((1.3,.75,.28))*(1-smooth(h/1.1))+np.array((1,.93,.82))*smooth(h/1.1))); fx.rubble(h, (0,0,1), 220, 34, .9, 15, up=2.4); fx.sparks(h, (0,0,2), 120, 60, 3, .22, 8, life=.8)
    C.cr = [(0,0,12*smooth(h*6),2.4,h if h > 0 else None)]; s = shake(v, t0, 2.2, 2.5)
    return (V((-37-4*v,-5-1.5*v,23+3*v))+s, (2,0,5), 23, -.07), dict(focus=((0,0,3), .9 if abs(h) < .2 else .35*math.exp(-h)), flash=max(0, 1-abs(h-.05)*9), neg=.12 < h < .22, sfx=('ドォォォン!!!', .5, .17, h-.2, 1.35, -5))
def s15(u, v):
    c0 = P(CHURT, pos=(2.3,-.5,-3.2), yaw=2.6, pitch=-1.62, hl=(.1,1.3,.3), hr=(.1,-1.3,.35), bend=.0, hp=0, lid=.95, brow=.9, mouth=.8, fl=(.45,.4,.15), fr=(.75,-.35,.5))
    def c(t): p = dict(c0); tw = max(0, math.sin(t*26))*(.12 if .35 < t < .75 else 0); p['fr'] = np.array(p['fr'])+[0,0,tw]; return p
    ho = dict(pos=(-1.9,-.6,-2.05), yaw=-.62); r1 = dict(hl=(.18,.2,-.85), fl=(.12,.26,0), fr=(-.12,-.26,0))
    o = tk((0,P(ho,**r1,hr=(.62,.0,-.32),brow=.35,lid=.2),'s'),(.6,P(ho,**r1,hr=(.62,.0,-.32),brow=.4,lid=.25),'s'),(1.15,P(ho,**r1,hr=(.55,.40,-.02),brow=.7,lid=1.0,hp=-.05),'s'),(1.75,P(ho,**r1,hr=(.55,.40,-.02),brow=.7,lid=1.0,hp=-.10),'s'),(2.6,P(ho,**r1,hr=(.62,.05,-.28),brow=.6,lid=.62,hp=0),'s'))
    act(o, c, u); cp = hand('o','r'); up = V(cp)+V((.10,-.06,.10)); cup.set(0, M(up, (0,-.25*smooth((u-.8)/.4)*(1-smooth((u-1.7)/.4)),2.2)) @ Matrix.Scale(.72,4))
    fx.dust(u % 1.+1, tuple(up+V((0,0,.25))), 8, .5, .06, 1., W, 3, dirn=(0,0,1), spread=.4, stag=2, rise=.3); steam(u, 8, .09, 1.)
    fx.rubble(9, (1.5,1.6,-1.6), 70, 11, .32, 15, dirn=(0,1,.6), spread=1.5, floor=-1.5); fx.dust(u+1.2, (0,17,.5), 40, 1.5, 1.5, 3.4, box_=(50,8,1), stag=2., rise=.7, seed=9)
    if u > 1.75: fx.dust(u-1.95, (4,28,1), 50, 14, 2., 2, box_=(12,2,2), ring=True, seed=2)
    k = smooth(v/2.4); return (V((-2.4+.45*k,-5.6+.55*k,-.75+.15*k)), (.25,0,-.72), 29, .0), dict(dusk=1, end=u)
import timeline as TL
FN = {1:s1,2:s2,3:s3,4:s4,5:s5,6:s6,7:s7,7.5:s7b,8:s8,8.5:s8b,9:s9,10:s10,11:s11,12:s12,13:s13,14:s14,15:s15}
SHOTS = [(FN[i], d) for i, d in TL.SHOTS]; IDS = [i for i, _ in TL.SHOTS]; START = [TL.START[i] for i in IDS]; TOTAL = int(round(TL.TOTAL*FPS))
def frame(f):
    t = f/FPS; n = int(np.searchsorted(START, t+1e-6, 'right')-1); n = min(n, len(SHOTS)-1); v = t-START[n]; u = max(0., (f//2)*2/FPS-START[n]) if f % 2 else v
    k = n; n = IDS[k]-1; C.n = n; C.start = START[k]; C.u = u; C.bld = {}; C.cr = []; C.skip = (); C.shadow = n not in (10, 12, 14); C.wind = (.55,.35,.1); C.B = {}; city.deck.hide_render = True; fx.reset(0); cel_group().nodes['fog'].inputs[2].default_value = 620 if n == 13 else 230
    (p, tg, lens, roll), post = SHOTS[k][0](u, v); fx.end()
    for nme, b in city.B.items():
        if not b.des: continue
        st = C.bld.get(nme)
        if st is None:
            if nme == 'B1' and n > 6: st = ('burst', 30., dict(at=(0,11,7.6), dir=(0,1,0), r=4.2, sp=32, fall=.75, lean=3.))
            elif nme == 'T' and n > 8: st = ('topple', 30., dict(at=(28,46,35), dir=(.8,.5,0), r=6.5, z=31.))
            elif nme not in ('B1','T') and n > 13: st = ('collapse', 30., dict(at=(0,0,0), sp=30., t0=.06, f=17, up=9))
        if n == 14 and b.b[2] < 0: b.cap.hide_render = True; continue
        b.d.o.pass_index = 3 if nme in C.bld else 0
        b.set(0, st)
    for x, y, o in city.props: o.hide_render = bool((abs(x) < 36 and n >= 13 and (n > 13 or v > .5)) or (n >= 5 and abs(x) < 7 and y > 0))
    if n == 14: C.cr = [(0,0,12,2.4,None)]
    cars(C.skip if n == 7 else ((1,2,3) if n > 7 else ())); city.ground(0, C.cr)
    m = setup.aim(p, tg, roll); cam.set(0, m); cam.o.data.lens = lens; cam.o.data.sensor_width = 36
    fx.puff.cam = fx.deb.cam = tuple(p); fx.puff.clear = 2.6; fx.deb.clear = 1.6
    for d in Dyn.all: d.flush()
    for d in Soft.all: d.flush()
    if 'focus' in post:
        q = m.inverted() @ V([float(a) for a in post['focus'][0]]); k = lens/36; z = max(-q.z, .1)
        post['focus'] = [clamp(.5+q.x/z*k, -.2, 1.2), clamp(.5-q.y/z*k*16/9, -.2, 1.2), float(post['focus'][1])]
    post.update(f=f, t=t, shot=n, u=u, v=v)
    json.dump(post, open(f'{A.out}/{f:04d}.json', 'w'), default=float); S.render.filepath = f'{A.out}/{f:04d}.exr'; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    fr = [int(x) for x in A.list.split(',')] if A.list else range(*[min(int(x), TOTAL) for x in A.frames.split(':')])
    for f in fr:
        if os.path.exists(f'{A.out}/{f:04d}.done'): continue
        t0 = time.time(); frame(f); open(f'{A.out}/{f:04d}.done', 'w').close(); print('T', f, round(time.time()-t0, 2), flush=True)
