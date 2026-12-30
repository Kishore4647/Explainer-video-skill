"""Shared helpers. Importing this re-launches the script inside the skill's own venv."""
import sys, os, json, re, subprocess, shutil, glob
from pathlib import Path
SKILL = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get('MECHVIDEO_HOME', Path.home() / '.mechanism-video'))
VENV = HOME / 'venv'
VPY = VENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
FONT = SKILL / 'assets/fonts/ExplainerBaloo.ttf'
for st in (sys.stdout, sys.stderr):
    try: st.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass

DRAFT = 3                                      # a draft draws every 3rd frame, plus 10 frames in a row mid-shot for the flicker check
def draft_frames(n): m = max(1, n//2 - 5); return sorted({*range(1, n + 1, DRAFT), *range(m, min(n, m + 9) + 1)})
GRADE = 'eq=saturation=1.16:contrast=1.07:gamma=0.97'
def die(msg): print('ERROR: ' + msg); sys.exit(1)

def ensure():
    if not VPY.exists(): die(f'environment missing. Run first:  python "{SKILL / "scripts/doctor.py"}" --install')
    if Path(sys.prefix).resolve() != VENV.resolve():
        sys.exit(subprocess.run([str(VPY), *sys.argv]).returncode)

def find_blender():
    c = [os.environ.get('BLENDER')]
    c += sorted(glob.glob(r'C:\Program Files\Blender Foundation\Blender *\blender.exe'), key=lambda p: [int(x) for x in re.findall(r'Blender (\d+)\.(\d+)', p)[0]], reverse=True)
    c += ['/Applications/Blender.app/Contents/MacOS/Blender', shutil.which('blender')]
    for p in c:
        if p and os.path.exists(p):
            v = subprocess.run([p, '-b', '--version'], capture_output=True, text=True, encoding='utf8', errors='replace').stdout
            m = re.search(r'Blender (\d+)\.(\d+)', v)
            if m and (int(m[1]), int(m[2])) >= (4, 2): return p, f'{m[1]}.{m[2]}'
    return None, None

def run(cmd, **k):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf8', errors='replace', **k)
    if r.returncode: die(f'{Path(str(cmd[0])).name} failed:\n{r.stderr[-2500:]}')
    return r

def duration(p):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).stdout)

def rd(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def wr(p, d): Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf8')

class Project:
    def __init__(s, path):
        s.dir = Path(path).resolve(); s.build = s.dir / 'build'; s.build.mkdir(exist_ok=True, parents=True)
        a = [p for p in s.dir.glob('audio.*')]
        if not a: die(f'no audio.* file in {s.dir}')
        s.audio = a[0]
    def load(s):
        wp = s.build / 'words.json'
        if not wp.exists(): die('build/words.json missing: run align.py first')
        W = rd(wp); s.words = W['words']; s.dur = W['duration']
        s.sb = rd(s.dir / 'storyboard.json'); s.brand = rd(s.dir / 'brand.json')
        s.fps = s.sb.get('fps', 30); s.form = s.sb.get('format'); s.size = s.sb.get('size') or ([1920, 1080] if s.form == 'long' else [1080, 1920]); s.wide = s.size[0] > s.size[1]; s.total = round(s.dur * s.fps)
        s.shots = []; s.insets = []; raw = s.sb['shots']
        for i, r in enumerate(raw):
            r = dict(r); r['f0'] = 0 if i == 0 else round(s.t(r['start']) * s.fps); s.shots.append(r)
        for i, r in enumerate(s.shots):
            r['f1'] = s.shots[i+1]['f0'] if i + 1 < len(s.shots) else s.total
        for r in s.sb.get('insets', []):
            r = dict(r); r['f0'] = round(s.t(r['start']) * s.fps); r['f1'] = min(s.total, round(s.t(r['end']) * s.fps)); s.insets.append(r)
        for r in s.shots + s.insets: r['start'] = r['f0'] / s.fps; r['end'] = r['f1'] / s.fps
        return s
    def t(s, v):
        """Time syntax: 12.5 | "w14" start of word 14 | "w14e" its end | "w14+0.3" | "end" """
        if isinstance(v, (int, float)): return float(v)
        m = re.fullmatch(r'\s*(?:w(\d+)(e?)|(end))\s*([+-]\s*[\d.]+)?\s*', str(v))
        if not m: die(f'bad time "{v}" (use seconds, "w14", "w14e", "w14+0.3" or "end")')
        if m[1] and int(m[1]) >= len(s.words): die(f'time "{v}": script has only {len(s.words)} words (0-{len(s.words)-1})')
        b = s.dur if m[3] else s.words[int(m[1])]['e' if m[2] else 's']
        return b + (float(m[4].replace(' ', '')) if m[4] else 0)
    def shot_at(s, t): return next((x for x in s.shots if x['start'] <= t < x['end']), s.shots[-1])
