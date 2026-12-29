"""Rig helpers shared by the fighters: joints, inverse kinematics, neutral pose, cloth ribbons."""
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
