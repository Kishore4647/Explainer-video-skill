"""Procedural sound effects (no samples, so no licence or reused-audio problem)."""
import numpy as np
SR = 48000; NAMES = {'whoosh', 'pop', 'ding', 'thud', 'click', 'clank', 'buzz', 'hiss', 'engine', 'rattle', 'water', 'whir', 'rise', 'bubble', 'spring', 'scrape'}
LOOP = {'hiss', 'engine', 'rattle', 'water', 'whir', 'bubble', 'scrape'}       # accept "until"
def _band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); X *= 1/(1+(lo/np.maximum(f, 1))**4) * 1/(1+(f/hi)**4); y = np.fft.irfft(X, len(x)); return y / (np.abs(y).max() + 1e-9)
def make(name, dur=None, seed=0):
    r = np.random.default_rng(seed); D = dur or {'whoosh': .42, 'pop': .13, 'ding': .9, 'thud': .45, 'click': .06, 'clank': .6, 'buzz': .38, 'rise': .9, 'spring': .7}.get(name, 1.5); n = int(D * SR); t = np.arange(n) / SR; w = r.standard_normal(n); S = np.sin; p2 = 2*np.pi
    v = 1 + r.uniform(-.06, .06)                                              # tiny pitch change so repeats differ
    if name == 'whoosh': y = _band(w, 300, 2600*v) * S(np.pi*t/D)**2.2
    elif name == 'pop': y = S(p2*(420*v*t + 1500*t*t)) * np.exp(-t*30)
    elif name == 'ding': y = sum(g*S(p2*f*v*t)*np.exp(-t*k) for f, g, k in ((1320, .6, 5), (2640, .25, 7), (3970, .15, 11)))
    elif name == 'thud': y = S(p2*(48*t + 9*(1-np.exp(-t*22)))) * np.exp(-t*10) + .35*_band(w, 60, 500)*np.exp(-t*35)
    elif name == 'click': y = _band(w, 1500, 7000) * np.exp(-t*160)
    elif name == 'clank': y = sum(g*S(p2*f*v*t)*np.exp(-t*k) for f, g, k in ((523, .4, 9), (1187, .3, 12), (2093, .25, 15), (3370, .2, 20))) + .3*_band(w, 2000, 8000)*np.exp(-t*70)
    elif name == 'buzz': y = np.tanh(3*S(p2*135*v*t)) * (np.minimum(1, (D-t)*25)) * .6
    elif name == 'hiss': y = _band(w, 2500, 9000)
    elif name == 'engine': y = np.tanh(1.6*(S(p2*38*v*t) + .6*S(p2*76*v*t+.4) + .4*S(p2*19*v*t))) * (.75+.25*S(p2*19*t)) + .22*_band(w, 80, 700)
    elif name == 'rattle': y = _band(w, 600, 4200) * (.25 + .75*np.maximum(0, S(p2*23*v*t))**6)
    elif name == 'water': y = _band(w, 250, 1900) * (.7+.3*_band(r.standard_normal(n), 1, 6))
    elif name == 'whir': y = .5*S(p2*210*v*t + 2*S(p2*7*t)) + .25*S(p2*420*v*t) + .25*_band(w, 500, 2500)
    elif name == 'scrape': y = _band(w, 900, 3600) * (.6+.4*_band(r.standard_normal(n), 3, 14))
    elif name == 'rise': y = S(p2*(180*t + 330*v*t*t/D)) * (t/D)**1.4 * np.minimum(1, (D-t)*30) * .7
    elif name == 'spring': y = S(p2*(300*v*t + 9*S(p2*17*t))) * np.exp(-t*6)
    elif name == 'bubble':
        y = np.zeros(n)
        for s in r.uniform(0, max(.01, D-.09), int(D*13)): i = int(s*SR); q = np.arange(min(n-i, int(.08*SR)))/SR; y[i:i+len(q)] += S(p2*(r.uniform(260, 620)*q + 2600*q*q))*np.exp(-q*45)*r.uniform(.4, 1)
    if name in LOOP: e = min(.18, D/4); y = y * np.minimum(1, np.minimum(t/e, (D-t)/e))
    return (y / (np.abs(y).max() + 1e-9)).astype('f4')
