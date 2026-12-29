"""Japanese dialogue: Kokoro TTS (Apache-2.0), then WORLD resynthesis for shouting.  python voice.py k.onnx v.bin"""
import sys, json, numpy as np, pyworld as pw, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from kokoro_onnx import Kokoro; from misaki import ja
from timeline import *
K = Kokoro(*sys.argv[1:3]); G = ja.JAG2P(); st = K.get_voice_style
VO = {'o': st('jm_kumo')*.85+st('am_fenrir')*.15, 'c': st('jm_kumo')*.85+st('am_onyx')*.15}; lips = {}
def bp(x, lo, hi, fs): return sosfilt(butter(2, [lo, hi], 'band', fs=fs, output='sos'), x)
for n, (who, shot, off, jp, en, spd, semi, expr, tail, drive) in LINES.items():
    ph = G(jp); ph = ph[0] if isinstance(ph, tuple) else ph
    if n == 'l4': ph = 'ɯoːː oːː!'
    a, sr = K.create(ph, voice=VO[who], speed=spd, is_phonemes=True); a = np.asarray(a, 'd'); i = np.where(abs(a) > .02*abs(a).max())[0]; a = a[max(0, i[0]-400):i[-1]+1200]
    f0, t = pw.harvest(a, sr, f0_floor=60, f0_ceil=420); f0 = pw.stonemask(a, f0, t, sr); sp = pw.cheaptrick(a, f0, t, sr); ap = pw.d4c(a, f0, t, sr)
    v = f0 > 0; m = np.exp(np.log(f0[v]).mean()); N = len(f0); g = np.zeros(N)
    g[v] = m*(f0[v]/m)**expr*2**(semi/12)*(1+.10*(drive-1)*np.linspace(.4, 1, N)[v]*.6)          # wider, higher contour = anger
    if drive > 1.5: g[v] *= 1+.007*np.sin(np.arange(N)[v]*.55)+.005*np.random.RandomState(3).randn(v.sum())  # throat roughness
    T = np.linspace(0, 1, N); w = 1+(tail-1)*np.clip((T-.62)/.12, 0, 1)*2.4 if tail > 1 else np.ones(N); pos = np.interp(np.arange(0, w.sum()), np.cumsum(w)-w[0], np.arange(N)); q = np.clip(pos.round().astype(int), 0, N-1)
    fr = np.linspace(0, sr/2, sp.shape[1]); tilt = 10**((.75*(drive-1)*np.clip(np.log2(np.maximum(fr, 100)/700), -1.5, 2.2))/10*2)      # brighter = more effort
    warp = {'o': 1.02, 'c': .95}[who]; sp2 = np.array([np.interp(fr/warp, fr, s) for s in sp[q]])*tilt; y = pw.synthesize(g[q], np.ascontiguousarray(sp2), np.ascontiguousarray(ap[q]), sr)
    y = resample_poly(y, 2, 1); sr2 = sr*2; e = np.sqrt(np.convolve(y**2, np.ones(960)/960, 'same')); y = y/(e+.12*e.max())**.4; y /= abs(y).max()
    y = np.tanh(drive*.8*y)/np.tanh(drive*.8); y = y+.35*bp(y, 1800, 4200, sr2); y = bp(y, 95, 11000, sr2); y /= abs(y).max(); y[-960:] *= np.linspace(1, 0, 960)
    sf.write(f'voice/{n}.wav', y*.95, sr2, subtype='PCM_16'); k = sr2//24; E = np.array([np.sqrt((y[j*k:(j+1)*k]**2).mean()) for j in range(len(y)//k+1)]); E /= E.max()
    L = [0 if x < .14 else 1 if x < .42 else 2 if x < .72 else 3 for x in E]; L = [L[j//2*2] if L[j//2*2] else L[j] for j in range(len(L))]
    lips[n] = dict(who=who, t0=round(START[shot]+off, 3), dur=len(y)/sr2, env=[int(x) for x in L]); print(n, jp, 'shot', shot, 'dur', round(len(y)/sr2, 2), 'room', round(dict(SHOTS)[shot]-off, 2), 'f0', round(m), '->', round(float(np.median(g[v]))))
json.dump(lips, open('voice/lips.json', 'w')); print('total', TOTAL, TOTAL*24)
