"""Original score and foley, synthesised from scratch. python sound.py out.wav"""
import numpy as np, sys, json
from timeline import START, LINES, TOTAL
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 48000; N = int(round(TOTAL*SR)); R = np.random.RandomState(1); mus = np.zeros((N, 2)); sfx = np.zeros((N, 2))
T = lambda shot, u: START[shot]+u
def tt(d): return np.arange(int(d*SR))/SR
def filt(x, f, kind, o=2): return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)
def put(b, t, x, g=1., pan=0.):
    i = int(t*SR); 
    if i < 0 or i >= N: return
    x = x[:N-i]; b[i:i+len(x), 0] += x*g*np.sqrt((1-pan)/2)*1.2; b[i:i+len(x), 1] += x*g*np.sqrt((1+pan)/2)*1.2
def noise(d): return R.randn(int(d*SR))
def boom(d=1.6, f=48, dr=4): t = tt(d); return np.tanh(2.2*np.sin(2*np.pi*(f*t+f*2.2/14*(1-np.exp(-14*t))))*np.exp(-dr*t))
def crash(d=1.4, lo=300, dr=4): t = tt(d); return filt(noise(d), lo, 'low')*np.exp(-dr*t)*2+filt(noise(d), 2500, 'high')*np.exp(-dr*3*t)*.5
def punch(big=1.): t = tt(.45); return np.tanh(3*(np.sin(2*np.pi*(70*t+9*(1-np.exp(-30*t))))*np.exp(-11*t)+filt(noise(.45), [500, 3500], 'band')*np.exp(-34*t)*1.3))*big
def clang(f=410, d=1.2): t = tt(d); return sum(np.sin(2*np.pi*f*k*t)*np.exp(-(3+k*1.3)*t)/k**.6 for k in (1,2.76,5.4,8.9))*.4
def whoosh(d=.4, lo=300, hi=3500):
    x = noise(d); n = len(x); e = np.sin(np.pi*np.linspace(0, 1, n)**1.6)**2; a = filt(x, [lo, lo*3], 'band'); b = filt(x, [hi/2, hi], 'band'); k = np.linspace(0, 1, n); return (a*(1-k)+b*k)*e*1.6
def rumble(d): x = filt(noise(d), 110, 'low', 4); e = np.minimum(1, np.linspace(0, 6, len(x)))*np.linspace(1, 0, len(x))**.6; return x*e*5
def debris(d=1.5, n=40):
    o = np.zeros(int((d+.2)*SR))
    for _ in range(n): t0 = R.rand()**1.6*d; k = tt(.05+.08*R.rand()); g = filt(R.randn(len(k)), [200+900*R.rand(), 2000+3000*R.rand()], 'band')*np.exp(-60*k)*R.rand(); i = int(t0*SR); o[i:i+len(g)] += g
    return o*1.8
def whistle(d, f0, f1, vib=1.):
    t = tt(d); k = np.linspace(0, 1, len(t)); f = f0*(f1/f0)**(k**.7)*(1+.010*vib*np.sin(2*np.pi*17*t)); p = 2*np.pi*np.cumsum(f)/SR
    return (np.sin(p)+.5*np.sin(1.5*p)+.25*np.sin(2*p)+.18*filt(noise(d), [2000, 7000], 'band'))*np.minimum(1, t*6)*np.minimum(1, (d-t)*14)*(.3+.7*k)
def hiss(d): t = tt(d); return filt(noise(d), 3000, 'high')*np.minimum(1, t*20)*np.exp(-3*t)
def beam(d, f): t = tt(d); s = sum(((f*m*t) % 1)-.5 for m in (1, 1.007, .5, 2.01)); return np.tanh(filt(s, 2400, 'low')*1.2)*(.8+.2*np.sin(2*np.pi*27*t))*np.minimum(1, t*12)*np.minimum(1, (d-t)*10)
# ---- foley, locked to the picture
put(sfx, 0, filt(noise(4.4), [250, 700], 'band')*(.5+.5*np.sin(tt(4.4)*2.2))*.5, .5)
for u in (.3, 1.3, 2.2): put(sfx, u, hiss(.6), .12, -.3)
put(sfx, T(1,.55), boom(1.5, 44), .8); put(sfx, T(1,.77), clang(196, 1.6), .22)
put(sfx, T(2,.62), clang(330, 1.4), .75); put(sfx, T(2,.62), punch(), .6); put(sfx, T(2,.62), hiss(.9), .35, .3)
put(sfx, T(3,.3), beam(1.1, 92), .22, .2); t = tt(1.); put(sfx, T(3,.4), np.sin(2*np.pi*(300*t+350*t*t))*t*.6, .22, .2)
put(sfx, T(4,0), whoosh(.75, 200, 5000), .9, -.3)
for i in range(6): put(sfx, T(4, i*.1), punch(.4), .5, -.4+i*.1)
put(sfx, T(4,.72), boom(2.0, 42, 3), 1.2); put(sfx, T(4,.72), crash(1.6), .9); put(sfx, T(4,.72), clang(240, 1.6), .6); put(sfx, T(4,.85), debris(1.2, 50), .5)
for u, b in ((.24,.8), (.54,.7), (.92,.9), (1.22,1.), (1.4,1.1), (2.03,1.6)): put(sfx, T(5,u-.17), whoosh(.2, 500, 5000), .5); put(sfx, T(5,u), punch(b), .95, R.rand()*.6-.3); (put(sfx, T(5,u), clang(520 if u < .6 else 350, .5), .28))
put(sfx, T(5,2.03), boom(1.2, 50), .9); put(sfx, T(5,2.05), whoosh(.85, 300, 3000), .9)
put(sfx, T(6,.32), boom(1.8, 40, 3), 1.1); put(sfx, T(6,.32), crash(1.6, 500, 3), 1.2); put(sfx, T(6,.34), debris(1.6, 90), .8)
put(sfx, T(7,.2), crash(1., 600, 5), .9); put(sfx, T(7,.72), punch(1.3), .9); put(sfx, T(7,.74), whoosh(.7, 200, 1500), .7); put(sfx, T(7,.8), rumble(2.2), 1.0); put(sfx, T(7,.9), debris(1.6, 120), .8)
put(sfx, T(8,0), beam(1.7, 60), .2, .5)
for u in (.95, 1.42): put(sfx, T(8,u-.35), whoosh(.38, 200, 2500), .8, .3); put(sfx, T(8,u), boom(1.2, 55), .9); put(sfx, T(8,u), crash(1.2, 700, 5), 1.); put(sfx, T(8,u), clang(280+u*60, 1.), .6); put(sfx, T(8,u+.05), debris(.9, 50), .7)
put(sfx, T(8,1.78), whoosh(.7, 300, 5000), .9)
put(sfx, T(9,.2), whoosh(.36, 300, 5000), .8); put(sfx, T(9,.55), boom(1.8, 45, 3), 1.1); put(sfx, T(9,.55), punch(1.6), 1.); put(sfx, T(9,1.02), whoosh(.42, 500, 6000), .9, .3)
put(sfx, T(9,1.4), boom(2, 36, 2.5), 1.2); put(sfx, T(9,1.4), crash(2., 500, 2.5), 1.2); put(sfx, T(9,1.5), rumble(1.6), 1.); put(sfx, T(9,1.5), debris(1.2, 120), .8)
put(sfx, T(10,.42), beam(2.25, 110), .42, -.4); put(sfx, T(10,.42), beam(2.25, 73), .46, .4); put(sfx, T(10,.42), boom(1.4, 50), .9); put(sfx, T(10,.5), rumble(2.3), .8); put(sfx, T(10,2.45), crash(1.2, 400, 4), 1.2); put(sfx, T(10,2.45), boom(2.2, 38, 2), 1.1)
put(sfx, T(11,.75), whistle(1.05, 900, 1900), .22); put(sfx, T(11,.75), rumble(1.1)[::-1], .7)
for u in (.1, .45): put(sfx, T(11,u), boom(.4, 46, 9), .5)       # heartbeat
put(sfx, T(12,.0), whistle(.72, 1500, 2300), .13); put(sfx, T(12,.1), whoosh(.62, 200, 6000), 1.); put(sfx, T(12,.72), punch(1.8), 1.); put(sfx, T(12,.72), boom(1.8, 44, 3), 1.2); put(sfx, T(12,.75), crash(1.2), .8); put(sfx, T(12,1.05), whoosh(.6, 400, 7000), .9)
put(sfx, T(13,.1), whistle(.75, 1200, 2900), .26); put(sfx, T(13,.85), boom(2.4, 36, 2), 1.4); put(sfx, T(13,.85), punch(2), 1.1); put(sfx, T(13,.85), crash(1.8, 700, 3), .9); put(sfx, T(13,.85), clang(180, 1.8), .6); put(sfx, T(13,1.4), whoosh(.8, 300, 6000), 1.)
t = tt(.42); put(sfx, T(14,0), np.sin(2*np.pi*(1700*t-1500*t*t))*t*2, .3)
put(sfx, T(14,.42), boom(3., 30, 1.4), 1.6); put(sfx, T(14,.42), crash(2.6, 400, 1.8), 1.6); put(sfx, T(14,.5), rumble(2.6), 1.6); put(sfx, T(14,.6), debris(2.6, 220), .9)
put(sfx, T(15,.45), clang(900, .3), .05); sl = filt(noise(.55), [900, 3200], 'band')*np.linspace(0, 1, int(.55*SR))**2; put(sfx, T(15,.42), sl, .2)
put(sfx, T(15,2.15), boom(1.2, 50), .7); put(sfx, T(15,2.6), clang(1900, .9), .22); put(sfx, T(15,2.5), whistle(.35, 1500, 1750, .3), .05)
# ---- score: 160 bpm, D minor, taiko + driving bass + saw brass
B = 60/160; hz = lambda m: 440*2**((m-69)/12)
def saw(m, d, cut=2200, det=.006, a=.01):
    t = tt(d); s = sum(((hz(m)*(1+e)*t+R.rand()) % 1)-.5 for e in (-det, 0, det)); return filt(s, cut, 'low')*np.minimum(1, t/a)*np.minimum(1, (d-t)*18)*.5
def taiko(g=1.): t = tt(.6); return np.sin(2*np.pi*(72*t+5*(1-np.exp(-25*t))))*np.exp(-8*t)*g+filt(noise(.6), 900, 'low')*np.exp(-45*t)*.5*g
def hat(): t = tt(.06); return filt(noise(.06), 7000, 'high')*np.exp(-70*t)
def snare(): t = tt(.2); return filt(noise(.2), 1500, 'high')*np.exp(-22*t)*.6+np.sin(2*np.pi*190*t)*np.exp(-28*t)*.6
a4 = T(4,0)
for m, d in ((38,a4), (45,a4)): put(mus, 0, saw(m, d, 380, .004, 1.5), .5)
for t in (.15, .95, 1.75, 2.55, 3.1, 3.5, 3.9, 4.3, 4.7, 5.1, 5.4, 5.8, 6.2, 6.6, 6.85): put(mus, t, taiko(), .5)
CH = [(38,(62,65,69)), (34,(58,62,65)), (41,(65,69,72)), (36,(60,64,67))]
def drive(t0, t1, lead=None, g=1.):
    n = 0; t = t0
    while t < t1-.02:
        root, ch = CH[(n//8) % 4]; put(mus, t, saw(root+(12 if n % 4 == 3 else 0), B/2*.9, 900), .55*g)
        if n % 8 in (0, 3, 6): put(mus, t, taiko(), .75*g)
        if n % 4 == 2: put(mus, t, snare(), .5*g)
        put(mus, t, hat(), .22*g, .3)
        if n % 8 == 0:
            for c in ch: put(mus, t, saw(c, min(B*3.6, t1-t), 1500, .009, .03), .17*g, (c % 3-1)*.5)
        t += B/2; n += 1
    if lead:
        t = t0
        for m, k in lead:
            if t >= t1: break
            if m: put(mus, t, saw(m, k*B*.95, 3600, .007, .02), .30*g, .1); put(mus, t+.19, saw(m, k*B*.95, 2000, .007, .02), .10*g, -.5)
            t += k*B
drive(T(4,0), T(9,0), [(74,1.5),(72,.5),(74,1),(77,1),(74,1.5),(70,.5),(72,1),(74,1),(81,1.5),(79,.5),(77,1),(76,1),(72,1),(74,1),(76,1),(79,1),(81,2),(77,1),(74,1),(77,2),(74,2),(81,1.5),(84,.5),(82,1),(81,1),(77,1),(79,1),(81,2)])
drive(T(9,0), T(11,0), [(82,2),(81,1),(77,1),(84,2),(81,1),(77,1),(79,1),(76,1),(79,1),(84,1),(86,3)], 1.05)
for m, d in ((38,1.8), (50,1.8)): put(mus, T(11,.05), saw(m, d+.3, 300, .004, 1.2), .6)
drive(T(12,0), T(14,-.1), [(81,1),(84,1),(86,2),(89,1.5),(88,.5),(86,1)], 1.15)
for c in (38, 50, 57, 62, 65, 69): put(mus, T(14,.45), saw(c, 1.2, 1300, .01, .005), .2)
def pluck(m, d=1.4): t = tt(d); return (np.sin(2*np.pi*hz(m)*t)+.4*np.sin(4*np.pi*hz(m)*t)*np.exp(-6*t))*np.exp(-3.2*t)
for t, m in ((T(15,.1),74),(T(15,.4),78),(T(15,.7),81),(T(15,1.0),86)): put(mus, t, pluck(m), .22, .2)
for c in (50, 57, 62, 66, 69, 74): put(mus, T(15,2.15), saw(c, 1.4, 1700, .008, .01), .19, (c % 3-1)*.4)
put(mus, T(15,2.15), taiko(), .9)
# ---- close-up stings and the voices
for q in (7.5, 8.5): put(sfx, T(q,0), whoosh(.3, 400, 5000), .6); put(sfx, T(q,.05), boom(.9, 55, 6), .6)
voc = np.zeros((N, 2)); aud = json.load(open('voice/lips.json'))
for n, L in LINES.items():
    v = wavfile.read(f'voice/{n}.wav')[1]/32768.; g = .8 if n == 'l15' else .95; put(voc, aud[n]['t0'], v, g, -.18 if L[0] == 'o' else .18)
# ---- mix: music and effects dip under speech; shared room; limiter
def follow(x, w): k = int(w*SR); return np.convolve(np.abs(x).max(1), np.ones(k)/k, 'same')
mus *= (1/(1+1.3*follow(sfx, .06)))[:, None]; dk = np.clip(follow(voc, .12)*5, 0, 1); mus *= (1-.62*dk)[:, None]; sfx *= (1-.58*dk)[:, None]
ir = R.randn(int(1.3*SR), 2)*np.exp(-5*tt(1.3))[:, None]; ir /= np.sqrt((ir**2).sum(0)); x = mus*.66+sfx*.56
# ride the bed under each line so speech sits about 7 dB clear, easing in and out
ride = np.ones(N)
for n in LINES:
    a, b = int(aud[n]['t0']*SR), min(N, int((aud[n]['t0']+aud[n]['dur'])*SR)); lv = np.sqrt((voc[a:b]**2).mean())*.8; bed = np.sqrt((x[a:b]**2).mean()); ride[a:b] = np.minimum(ride[a:b], np.clip(lv/max(bed, 1e-5)/10**(7/20), .22, 1))
k = int(.09*SR); ride = np.convolve(np.pad(ride, k, 'edge'), np.hanning(2*k+1)/np.hanning(2*k+1).sum(), 'valid')[:N]; x *= ride[:, None]
bedx = x.copy()
wet = np.stack([fftconvolve(filt(x[:, c]+.5*voc[:, c], 250, 'high'), ir[:, c])[:N] for c in (0, 1)], 1); x = x+wet*.16+voc*.80
x[:, 0] = filt(x[:, 0], 28, 'high'); x[:, 1] = filt(x[:, 1], 28, 'high'); x = np.tanh(x*1.05)*.92; x[-int(.15*SR):] *= np.linspace(1, 0, int(.15*SR))[:, None]
wavfile.write(sys.argv[1], SR, (x*32767).astype('int16')); print('peak', abs(x).max().round(2), 'len', len(x)/SR)
for n in LINES:
    a, b = int(aud[n]['t0']*SR), int((aud[n]['t0']+aud[n]['dur'])*SR); V_ = np.sqrt((voc[a:b]**2).mean())*.8; O = np.sqrt((bedx[a:b]**2).mean()); print(n, 'voice over bed', round(20*np.log10(V_/max(O, 1e-4)), 1), 'dB')
