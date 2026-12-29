import numpy as np, cv2, OpenImageIO as oiio
def load(p, ids=False):
    """Blender writes each pass as its own EXR part; gather all channels by name"""
    i = oiio.ImageInput.open(p); ch = {}; k = 0
    while i.seek_subimage(k, 0):
        sp = i.spec(); a = np.asarray(i.read_image(k, 0, 0, sp.nchannels, 'float')).reshape(sp.height, sp.width, -1)
        for j, q in enumerate(sp.channelnames): ch[q] = a[..., j]
        k += 1
    i.close()
    g = lambda key, cs: np.stack([next(v for q, v in ch.items() if key in q and q.endswith('.'+c)) for c in cs], -1).astype('f')
    ID = next((v for q, v in ch.items() if 'Index' in q), None)
    out = (g('Combined', 'RGB'), next(v for q, v in ch.items() if 'Depth' in q).astype('f'), g('Normal', 'XYZ'))
    return out+((ID.astype('f'),) if ids else ())
def ink(c, z, n, w=1., ID=None):
    """drawn outlines from depth and normal discontinuities"""
    h, W = z.shape; s = h/720*w; z = np.minimum(z, 2000); iz = 1/np.maximum(z, .05)
    d = np.zeros_like(z); e = np.zeros_like(z)
    for dx, dy in ((1,0),(0,1),(1,1),(1,-1)):
        f = np.roll(iz, (dy, dx), (0, 1)); b = np.roll(iz, (-dy, -dx), (0, 1)); d = np.maximum(d, np.abs(f+b-2*iz)/iz)
        nf = np.roll(n, (dy, dx), (0, 1)); e = np.maximum(e, 1-(nf*n).sum(-1))
    far = np.clip((130-z)/110, 0, 1); L = np.clip((d-.045)*14, 0, 1)*np.clip((400-z)/300, .0, 1); E = np.clip((e-.35)*2.5, 0, 1)*far*(z < 200)
    k = np.maximum(L, E*.8); k[:2] = k[-2:] = 0; k[:, :2] = k[:, -2:] = 0
    r = max(1, int(round(1.3*s*2))); k = cv2.dilate(k, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))); k = cv2.GaussianBlur(k, (0, 0), .55*s)
    k = k*np.clip((1.75-c.max(-1))*3, 0, 1)*(1-.65*np.clip(z/160, 0, 1))
    if ID is not None:     # full ink on figures and effects, only a pencil trace on painted scenery
        fg = cv2.dilate((ID > .5).astype('f'), np.ones((3, 3))); k = k*np.maximum(fg, .30)
    return c*(1-k[..., None])+np.array([.035,.02,.06], 'f')*k[..., None]
def kuwahara(im, r):
    """flat brush-dab filter: each pixel takes its calmest neighbouring quadrant"""
    g = im.mean(-1); k = r+1; best = None
    for ax in (0, r):
        for ay in (0, r):
            a = (ax, ay); m = cv2.blur(im, (k, k), anchor=a); q = cv2.blur(g, (k, k), anchor=a); v = cv2.blur(g*g, (k, k), anchor=a)-q*q
            if best is None: best, bv = m, v
            else: w = v < bv; best = np.where(w[..., None], m, best); bv = np.where(w, v, bv)
    return best
_tex = {}
def gouache(W, H):
    if (W, H) not in _tex:
        r = np.random.RandomState(5); t = np.zeros((H, W), 'f')
        for s, a in ((6,.5),(24,.8),(90,1.)): t += a*cv2.resize(cv2.GaussianBlur(r.randn(H//s+2, int(W//(s*2.2))+2).astype('f'), (0,0), .8), (W, H), interpolation=cv2.INTER_CUBIC)
        _tex[W, H] = t/t.std()
    return _tex[W, H]
def paint(im, z, W, H):
    q = kuwahara(im.astype('f'), max(3, int(H/1080*9))); q = kuwahara(q, max(2, int(H/1080*5))); t = gouache(W, H)[..., None]
    q = q*(1+.035*t)+.012*t*np.array([1,.2,-1.]); far = np.clip((z-25)/90, 0, 1)[..., None]*.18; return np.clip(q*(1-far)+far*np.array([.72,.86,.97]), 0, 1)
def burst(cx, cy, a, b, seed, W, H):
    """abstract shouting background: colour burst with hand-cut rays"""
    y, x = np.mgrid[0:H, 0:W].astype('f'); dx, dy = x/W-cx, (y-cy*H)/W; r = np.hypot(dx, dy); th = np.arctan2(dy, dx); R = np.random.RandomState(seed)
    n = 150; ray = R.rand(n+1); ray[-1] = ray[0]; v = ray[((th+np.pi)/(2*np.pi)*n).astype(int)]; k = np.clip(r*1.5+(v-.5)*.55, 0, 1); k = np.floor(k*5)/4.
    im = np.array(a, 'f')/255*(1-k[..., None])+np.array(b, 'f')/255*k[..., None]; w = (v > .86)*np.clip((r-.16-.2*v)*5, 0, 1); return np.clip(im+w[..., None]*np.array([1,.95,.85])*.75, 0, 1)
def srgb(c): return np.where(c < .0031308, c*12.92, 1.055*np.maximum(c, 1e-6)**(1/2.4)-.055)
def quick(p):
    c, z, n = load(p); return (np.clip(srgb(np.clip(ink(c, z, n), 0, 1)), 0, 1)*255).astype('uint8')[..., ::-1]

# ---------------------------------------------------------------- drawn-on effects and lettering
import json, glob, os, sys
from PIL import Image, ImageDraw, ImageFont
def _find(pat):
    import subprocess
    for l in subprocess.run(['fc-list'], capture_output=True, text=True).stdout.splitlines():
        if all(q in l for q in pat): return l.split(':')[0]
_cjk = glob.glob(os.path.join(sys.prefix, 'lib/python*/site-packages/bpy/*/datafiles/fonts/Noto Sans CJK*'))
CJK = _find(['CJK', 'Bold']) or (_cjk[0] if _cjk else None); LAT = _find(['InterDisplay-Black.']) or _find(['Inter-Black.']) or _find(['DejaVuSans-Bold.'])
LIP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice/lips.json')))
def font(p, s): return ImageFont.truetype(p, int(s))
def lines(im, cx, cy, k, seed, W, H):
    """radial concentration lines"""
    if k < .04: return im
    r = np.random.RandomState(seed); m = np.zeros((H, W), 'uint8'); d = np.zeros((H, W), 'uint8'); R = W*1.2; x, y = cx*W, cy*H
    for i in range(int(40+120*k)):
        a = r.rand()*2*np.pi; w = (.002+.013*r.rand()**2)*(.6+k); r0 = W*(.62-.30*k+.22*r.rand())*(.75+.25*abs(np.cos(a)))
        pt = np.array([[x+r0*np.cos(a), y+r0*np.sin(a)], [x+R*np.cos(a-w), y+R*np.sin(a-w)], [x+R*np.cos(a+w), y+R*np.sin(a+w)]])
        cv2.fillPoly(m if r.rand() < .72 else d, [np.int32(pt*16)], 255, cv2.LINE_AA, 4)
    a = m[..., None]/255.*min(1, .35+k*.7); im = im*(1-a)+a; b = d[..., None]/255.*min(1, .3+k*.6); return im*(1-b)+b*np.array([.05,.03,.1])
def streaks(im, k, seed, W, H):
    r = np.random.RandomState(seed); m = np.zeros((H, W), 'uint8')
    for i in range(int(75*k)):
        y = r.rand()*H; y = y if abs(y/H-.52) > .13 else r.rand()*H*.3; x = r.rand()*W; l = W*(.25+.6*r.rand()); w = H*(.0012+.004*r.rand()**2)
        cv2.fillPoly(m, [np.int32(np.array([[x-l/2,y],[x,y-w],[x+l/2,y],[x,y+w]])*16)], 255, cv2.LINE_AA, 4)
    a = m[..., None]/255.*.85; return im*(1-a)+a
def text(size, s, f, fill, strokes, rot=0, skew=0, gap=0):
    """returns an RGBA layer holding stroked lettering"""
    w = int(sum(f.getlength(c)+gap for c in s))+int(size*1.2); h = int(size*2.0); L = Image.new('RGBA', (w, h), (0,0,0,0)); d = ImageDraw.Draw(L)
    for col, sw in strokes+[(fill, 0)]:
        x = size*.6
        for c in s: d.text((x, size*.35), c, font=f, fill=col, stroke_width=int(sw), stroke_fill=col); x += f.getlength(c)+gap
    if skew: L = L.transform((int(w+h*skew), h), Image.AFFINE, (1, skew, -h*skew*.5, 0, 1, 0), Image.BICUBIC)
    return L.rotate(rot, Image.BICUBIC, expand=True) if rot else L
def paste(im, L, x, y, a=1., sc=1.):
    if sc != 1: L = L.resize((max(1, int(L.width*sc)), max(1, int(L.height*sc))), Image.BICUBIC)
    H, W = im.shape[:2]; F = Image.new('RGBA', (W, H), (0,0,0,0)); F.paste(L, (int(x-L.width/2), int(y-L.height/2))); q = np.asarray(F, 'f')/255; al = q[..., 3:]*a
    return im*(1-al)+q[..., :3]*al
def pop(t, d=.14): return 1 if t > d else 2.4-1.4*(t/d)
def finish(p):
    c, z, n, ID = load(p, True); j = json.load(open(p[:-4]+'.json')); H, W = z.shape; f = j['f']; k2 = f//2; u = j['u']
    im = np.clip(srgb(np.clip(ink(c, z, n, 1.25, ID), 0, 1.0)), 0, 1)
    fg = cv2.GaussianBlur(cv2.dilate((ID > .5).astype('f'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(1, H//360),)*2)), (0,0), max(.5, H/1500))[..., None]
    raw = im; F0 = j.get('focus') or [.5,.45,0]
    if j.get('bgfx'): fg = cv2.GaussianBlur(((ID > .5) & (ID < 2.5)).astype('f'), (0,0), max(.5, H/1500))[..., None]; fg = np.maximum(fg, np.clip((c.max(-1, keepdims=True)-1.05)*4, 0, 1)); bg = burst(F0[0], F0[1], *j['bgfx'], k2, W, H)
    else: bg = paint(im, z, W, H)
    im = raw*fg+bg*(1-fg)
    hot = np.clip(c-1.02, 0, 1.6); s = W/1920.
    if hot.max() > 0:      # glow from energy only
        q = cv2.resize(hot, (W//4, H//4), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(q, (0,0), 5*s)*.6+cv2.GaussianBlur(q, (0,0), 18*s)*.7; im = im+cv2.resize(b, (W, H))*(1-im*.5)*.75
    y = np.linspace(0, 1, H)[:, None, None]
    if j.get('dusk'): im = im*np.array([1.08,.86,.74])+np.array([.10,.035,.05])*(1-y); im = im*(1-.12*y)
    else: im = im+np.array([.05,.045,.03])*(1-y)**2
    im = np.clip(im, 0, 1); L = im.mean(-1, keepdims=True); im = np.clip(L+(im-L)*1.12, 0, 1); im = im*.96+.02*np.sin((im-.5)*np.pi)+.02
    if j.get('streak'): im = streaks(im, j['streak'], k2, W, H)
    F = j.get('focus')
    if F: im = lines(im, F[0], F[1], F[2], k2, W, H)
    if j.get('neg'):       # impact frame: stark ink negative
        g = im.mean(-1); lv = np.where(g > .80, .02, np.where(g > .5, .97, .0)); im = np.repeat(lv[..., None], 3, -1).astype('f')
        if k2 % 2: im = 1-im
        im = lines(im, F[0], F[1], 1., k2+9, W, H); im = np.where(im > .5, im, im+np.array([.42,.0,.06])*(k2 % 2))
    if j.get('flash'): a = min(1, j['flash']); im = im*(1-a)+a*np.array([1,.99,.95])
    ink_, wh = (22,12,34,255), (255,255,255,255)
    x = j.get('sfx')
    if x and 0 <= x[3] < x[4]:
        S = H*.17*(1.25 if len(x[0]) > 6 else 1); jt = np.random.RandomState(k2).rand(2)-.5; fade = min(1, (x[4]-x[3])/.12)
        im = paste(im, text(S, x[0], font(CJK, S), (255,214,40,255), [(wh, S*.13), (ink_, S*.085)], x[5], .18, -S*.06), W*max(.27, x[1])+jt[0]*S*.12, H*x[2]+jt[1]*S*.12, fade, pop(x[3]))
    t = j.get('title')
    if t is not None and .15 < t < 2.9:
        S = H*.19; a = min(1, (2.9-t)/.2); q = t-.15
        im = paste(im, text(S, '沸点', font(CJK, S), (255,96,30,255), [(wh, S*.10), (ink_, S*.06)], 4, .12), W*.70, H*.22, a, pop(q, .18))
        if q > .22: S2 = H*.082; im = paste(im, text(S2, 'BOILING POINT', font(LAT, S2), wh, [(ink_, S2*.16)], 4, .18), W*.70, H*.385, a, pop(q-.22))
    import timeline as TL
    for q, L in TL.LINES.items():
        a0 = TL.START[L[1]]+L[2]; en = min(a0+max(LIP[q]['dur']+.3, 1.0), TL.START[L[1]]+dict(TL.SHOTS)[L[1]]+(.35 if q == 'l4' else 0))
        if a0 <= j['t'] < en:
            col = (255,236,150,255) if L[0] == 'o' else (240,205,255,255); S = H*.046
            im = paste(im, text(S, L[4], font(LAT, S), col, [(ink_, S*.17)]), W*.5, H*.925); S = H*.030; im = paste(im, text(S, L[3], font(CJK, S), wh, [(ink_, S*.2)]), W*.5, H*.872)
    t = j.get('attack')
    if t is not None and .08 < t < .84:
        S = H*.115; q = t-.08; im = paste(im, text(S, '必殺', font(CJK, S), (225,20,40,255), [(wh, S*.13), (ink_, S*.05)], 6, .15), W*.80, H*.13, 1, pop(q))
        if q > .40: S = H*.135; im = paste(im, text(S, '全開汽笛', font(CJK, S), (255,205,40,255), [(ink_, S*.12)], 6, .15), W*.76, H*.30, 1, 1+.6*max(0, 1-(q-.40)/.14))
        if q > .52: S = H*.085; im = paste(im, text(S, 'FULL WHISTLE!!', font(LAT, S), wh, [(ink_, S*.16)], 6, .2), W*.74, H*.46, 1, 1+.45*max(0, 1-(q-.52)/.14))
    t = j.get('end')
    if t is not None and t > 2.15:
        S = H*.16; im = paste(im, text(S, 'TETSU WINS', font(LAT, S), (255,205,40,255), [(wh, S*.13), (ink_, S*.09)], 3, .15), W*.62, H*.17, 1, pop(t-2.15))
        if t > 2.5: S = H*.09; im = paste(im, text(S, '完', font(CJK, S), (225,20,40,255), [(wh, S*.14)]), W*.93, H*.88, min(1, (t-2.5)/.15))
        if t > 3.1: im = im*(1-min(1, (t-3.1)/.17))
    return (np.clip(im, 0, 1)*255+.5).astype('uint8')[..., ::-1].copy()
