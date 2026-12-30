"""align.py <project> [--lang ta] [--model small|medium|large-v3]  -> build/words.json
The user's SCRIPT is the text of record; speech recognition is used only for timing."""
import argparse, re, unicodedata, subprocess
import common as c; c.ensure()
import numpy as np
p = argparse.ArgumentParser(); p.add_argument('project'); p.add_argument('--lang'); p.add_argument('--model', default='small'); a = p.parse_args()
P = c.Project(a.project); text = (P.dir / 'script.txt').read_text(encoding='utf-8-sig')
text = re.sub(r'^\s*(#.*|\[.*\])\s*$', '', text, flags=re.M)          # allow notes: "# note" or "[visual ...]"
words = []; sent = 0
for tok in text.split():
    if not re.search(r'\w', tok): continue
    words.append([tok, sent])
    if re.search(r'[.?!…।]["”’)]*$', tok): sent += 1
if not words: c.die('script.txt is empty')
SK = dict(zip(range(0x15, 0x3a), 'k k k k n c c c c n t t t t n t t t t n n p p p p m y r r l l l v s s s h'.split()))
LA = {'b': 'p', 'g': 'k', 'q': 'k', 'd': 't', 'j': 'c', 'z': 's', 'f': 'p', 'w': 'v', 'x': 'ks'}
def skel(w):
    """Consonant skeleton shared by Latin and every Indic script, so 'Drum' matches 'ட்ரம்'."""
    o = []
    for ch in unicodedata.normalize('NFD', w.lower()):
        u = ord(ch)
        if 0x900 <= u <= 0xD7F:
            s = SK.get((u - 0x900) % 0x80)
            if s: o.append(s)
        elif ch.isdigit(): o.append(ch)
        elif 'a' <= ch <= 'z' and ch not in 'aeiouh': o.append(LA.get(ch, ch))
        elif ch.isalpha() and u > 0xD7F: o.append(ch)
    return ''.join(o)
from faster_whisper import WhisperModel
dur = c.duration(P.audio); lang = a.lang
if not lang:
    for lo, l in ((0xB80, 'ta'), (0xC00, 'te'), (0xD00, 'ml'), (0xC80, 'kn'), (0x980, 'bn'), (0xA80, 'gu'), (0x900, 'hi')):
        if sum(lo <= ord(ch) < lo + 0x80 for ch in text) > .1 * len(text): lang = l; break
print(f'recognising {dur:.0f}s of audio (language {lang or "auto"}, model {a.model}) ...', flush=True)
import os, hashlib, json
from concurrent.futures import ThreadPoolExecutor
key = hashlib.sha1(P.audio.read_bytes() + f'{lang}{a.model}v2'.encode()).hexdigest(); cache = P.build / 'recognised.json'
hyp = c.rd(cache) if cache.exists() else {}
if hyp.get('key') != key:                                            # cached: editing script.txt re-aligns instantly
    from faster_whisper.audio import decode_audio
    au = decode_audio(str(P.audio), sampling_rate=16000); fl = 1600; en = np.sqrt([np.mean(au[i:i+fl]**2) for i in range(0, max(fl, len(au) - fl), fl)]); cuts = [0]
    while len(au)/16000 - cuts[-1] > 28:                             # split at the quietest moment 16-26 s ahead
        lo = int((cuts[-1] + 16) * 10); w = en[lo:lo+100]; cuts.append((lo + int(np.argmin(np.convolve(w, np.ones(3), 'same')[1:-1])) + 1.5) / 10)
    cuts.append(len(au) / 16000); nw = max(1, min(3, (os.cpu_count() or 4) // 4, len(cuts) - 1))
    M = WhisperModel(a.model, device='cpu', compute_type='int8', cpu_threads=max(2, (os.cpu_count() or 4) // 2 // nw), num_workers=nw)
    def part(z):
        sg, _ = M.transcribe(au[int(z[0]*16000):int(z[1]*16000)], language=lang, word_timestamps=True, vad_filter=True, beam_size=1, temperature=0, condition_on_previous_text=False)
        return [[w.word, w.start + z[0], w.end + z[0]] for s in sg for w in s.words or []]
    with ThreadPoolExecutor(nw) as ex: hyp = {'key': key, 'words': sum(ex.map(part, zip(cuts, cuts[1:])), [])}
    c.wr(cache, hyp)
R, T = [], []                                                         # recognised skeleton chars + times
for w, s0, s1 in hyp['words']:
    k = skel(w)
    for i, ch in enumerate(k): R.append(ch); T.append((s0 + (s1 - s0) * i / len(k), s0 + (s1 - s0) * (i + 1) / len(k)))
A, own = [], []
for i, (w, _) in enumerate(words):
    for ch in skel(w): A.append(ch); own.append(i)
if not R: c.die('no speech recognised in the audio')
n, m = len(A), len(R); Ra = np.array(R); D = np.zeros((n + 1, m + 1), 'f4'); D[0] = -.5 * np.arange(m + 1); D[:, 0] = -.5 * np.arange(n + 1); idx = np.arange(m + 1)
for i in range(1, n + 1):
    d = D[i-1, :-1] + np.where(Ra == A[i-1], 2., -1.); row = np.empty(m + 1, 'f4'); row[0] = D[i, 0]; row[1:] = np.maximum(d, D[i-1, 1:] - .5)
    D[i] = np.maximum.accumulate(row + .5 * idx) - .5 * idx
hit = {}; i, j = n, m
while i and j:
    s = 2. if A[i-1] == R[j-1] else -1.
    if abs(D[i, j] - (D[i-1, j-1] + s)) < 1e-3:
        if s > 0: hit.setdefault(own[i-1], []).append((T[j-1], j))
        i -= 1; j -= 1
    elif abs(D[i, j] - (D[i-1, j] - .5)) < 1e-3: i -= 1
    else: j -= 1
N = len(words); L = [max(1, len(skel(w))) for w, _ in words]; S = [None] * N; E = [None] * N
for i, h in hit.items():
    if len(h) / L[i] >= .5: S[i] = min(x[0][0] for x in h); E[i] = max(x[0][1] for x in h)
last = 0.                                                            # keep anchors monotonic, then interpolate gaps
for i in range(N):
    if S[i] is not None:
        if S[i] < last - .05: S[i] = E[i] = None
        else: last = S[i]
rate = sum(hit and L) / max(1e-6, dur); matched = sum(s is not None for s in S) / N; i = 0
sp0, sp1 = T[0][0], T[-1][1]
while i < N:
    if S[i] is None:
        j = i
        while j < N and S[j] is None: j += 1
        a0 = E[i-1] if i else max(0, sp0 - sum(L[i:j]) / rate if j < N else 0); a1 = S[j] if j < N else max(sp1, a0 + .1); a1 = max(a1, a0 + .02 * (j - i)); tot = sum(L[i:j]); x = a0
        for q in range(i, j): S[q] = x; x += (a1 - a0) * L[q] / tot; E[q] = x
        i = j
    else: i += 1
out = []
for i, (w, s) in enumerate(words):
    st = max(S[i], out[-1]['s'] if out else 0); en = max(st + .04, E[i])
    if i + 1 < N: en = max(st + .04, min(en, max(S[i+1], st + .04)))
    out.append({'i': i, 'w': w, 's': round(min(st, dur), 3), 'e': round(min(en, dur), 3), 'sent': s})
# Recognisers often count the pause before a word as part of it. Move word edges out of the real silences of the recording.
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(P.audio), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True, check=True).stdout; x_ = np.frombuffer(raw, '<i2').astype('f4') / 32768
rms = np.sqrt((x_[:len(x_)//160*160].reshape(-1, 160)**2).mean(1)); quiet = np.convolve(rms, np.ones(3)/3, 'same') < max(.0015, .07 * np.percentile(rms, 90)); runs = []; k0 = None
for k_, q in enumerate(np.append(quiet, False)):
    if q and k0 is None: k0 = k_
    if not q and k0 is not None:
        if k_ - k0 >= 14: runs.append((k0 / 100, k_ / 100))
        k0 = None
moved = 0
for r0, r1 in runs:
    for i, w in enumerate(out):
        if w['e'] <= r0 or w['s'] >= r1: continue
        L_ = w['e'] - w['s']; before, after = r0 - w['s'], w['e'] - r1
        if after <= .04 or (before > after and before > .08): w['e'] = round(max(w['s'] + .04, r0), 3)      # the word ends where the silence begins
        else:
            if before > .08 and i: out[i-1]['e'] = round(max(out[i-1]['s'] + .04, min(r0, w['s'] + before)), 3)
            moved += r1 - w['s'] > .05; w['s'] = round(r1, 3)
for w, v in zip(out, out[1:]):
    v['s'] = max(v['s'], w['s'] + .04); w['e'] = max(w['s'] + .04, min(w['e'], v['s']))
print(f'{len(runs)} pauses found; {moved} word starts moved to where the voice really begins')
c.wr(P.build / 'words.json', {'duration': dur, 'matched': round(matched, 3), 'words': out})
cur = -1; buf = []
for x in out + [None]:
    if x is None or x['sent'] != cur:
        if buf: print(f"[{buf[0]['s']:6.2f}-{buf[-1]['e']:6.2f}] " + ' '.join(f"{y['i']}:{y['w']}" for y in buf))
        buf = []; cur = x['sent'] if x else None
    if x: buf.append(x)
print(f'\n{N} words, {matched:.0%} matched directly, rest interpolated. Duration {dur:.2f}s')
if matched < .55: print('WARNING: weak match. Check that script.txt is what is actually spoken, then retry with --model medium'); raise SystemExit(2)
