"""ledger.py check|record|list <project> [--ledger file]
Channel memory that stops template reuse. The ledger defaults to channel-ledger.json next to the project folder."""
import argparse, re, zlib, time, sys; from pathlib import Path; import common as c; c.ensure()
from PIL import Image
p = argparse.ArgumentParser(); p.add_argument('cmd', choices=['check', 'record', 'list']); p.add_argument('project'); p.add_argument('--ledger'); a = p.parse_args()
P = c.Project(a.project).load(); LP = Path(a.ledger) if a.ledger else P.dir.parent / 'channel-ledger.json'; DB = c.rd(LP) if LP.exists() else {'videos': []}; o = P.sb.get('originality', {}); KEYS = ('hook_type', 'structure', 'setting', 'palette', 'analogy', 'closing')
if a.cmd == 'list':
    for v in DB['videos']: print(v['date'], v['title'], '|', ' | '.join(f'{k}={v["o"].get(k)}' for k in KEYS))
    print(len(DB['videos']), 'videos in', LP); sys.exit()
def sh(toks, n): return sorted({zlib.crc32(' '.join(toks[i:i+n]).encode()) for i in range(max(0, len(toks) - n + 1))})
def dh(f): im = list(Image.open(f).convert('L').resize((9, 8)).getdata()); return sum((im[r*9+q] > im[r*9+q+1]) << (r*8+q) for r in range(8) for q in range(8))
def look():
    r = []
    for s in P.shots:
        for sub in ('frames', 'preview'):
            f = sorted((P.build / sub / s['id']).glob('0*.jpg'))
            if f: r.append(dh(f[len(f)//2])); break
    return r
me = {'title': P.sb.get('title', P.dir.name), 'dir': str(P.dir), 'date': time.strftime('%Y-%m-%d'), 'o': {k: str(o.get(k, '')).strip().lower() for k in KEYS},
      'script': sh([re.sub(r'\W', '', w['w'].lower()) for w in P.words], 4), 'code': sh(re.findall(r'[A-Za-z_]\w*|\d+\.?\d*|[^\s\w]', (P.dir / 'scene.py').read_text(encoding='utf8')), 12), 'look': look()}
old = [v for v in DB['videos'] if v['dir'] != me['dir']]; jac = lambda x, y: len(set(x) & set(y)) / max(1, min(len(x), len(y))); E, Wn = [], []
for i, v in enumerate(reversed(old)):
    s = jac(me['script'], v['script']); k = jac(me['code'], v['code'])
    if s > .2: E.append(f'script shares {s:.0%} of its phrases with "{v["title"]}": rewrite')
    if k > .5: E.append(f'scene.py shares {k:.0%} of its code with "{v["title"]}": build new hero, set and staging')
    elif k > .3: Wn.append(f'scene.py shares {k:.0%} of its code with "{v["title"]}"')
    if me['look'] and v['look']:
        q = sum(any(bin(x ^ y).count('1') <= 6 for y in v['look']) for x in me['look']) / len(me['look'])
        if q > .25: E.append(f'{q:.0%} of shots look like shots in "{v["title"]}"')
    if i < 6:
        same = [x for x in KEYS if me['o'][x] and me['o'][x] == v['o'].get(x)]
        if len(same) >= 3: E.append(f'same {", ".join(same)} as recent video "{v["title"]}": change until at most 2 match')
        if i == 0 and 'hook_type' in same: E.append(f'same hook_type as the previous video "{v["title"]}"')
        if i == 0 and 'setting' in same: Wn.append(f'same setting as the previous video')
print(f'compared with {len(old)} earlier videos in {LP}')
for e in E: print('ERROR', e)
for w in Wn: print('WARN ', w)
if a.cmd == 'record':
    if E: c.die('not recorded: fix the originality errors first')
    DB['videos'] = old + [me]; c.wr(LP, DB); B = P.brand; ai = B['voice'] == 'ai' or P.sb.get('realistic_scenes') or P.sb.get('ai_music')
    n = '\n'; (P.dir / 'publish.md').write_text(f'''# Publish checklist: {me["title"]}

**AI use question in YouTube Studio (Attributes): {"YES" if ai else "NO is normally correct"}**
{"Reason: AI voice, AI music or realistic invented scenes are declared in this project. YouTube says disclosure alone does not limit audience or earnings." if ai else "Reason: clearly stylised 3D animation with voice type '" + B["voice"] + "'. If any shot could be mistaken for real footage, or if you are unsure, answer YES; YouTube says disclosure alone does not limit audience or earnings."}

## What is original here
{o.get("whats_new")}

## Human contribution
{o.get("human_input")}

## Facts and sources (put the main ones in the description)
{n.join(f"- {f['claim']} ({f['source']})" for f in P.sb.get("facts", []))}

## Chapters (paste into the description)
{n.join(f"{int(P.t(x['at']))//60}:{int(P.t(x['at']))%60:02d} {x['title']}" for x in P.sb.get("chapters", [])) or "none"}

## Before pressing publish
- [ ] Watched the whole video with sound at least once
- [ ] Every fact above checked by a person
- [ ] Title and thumbnail promise only what the video shows
- [ ] Title, thumbnail layout and description are not copies of the previous upload with one word changed
- [ ] No third-party footage, logo, music or voice

These steps lower the risk of the "Generic or Repetitive Content" and "Reused content" policies. YouTube reviews the whole channel, so no tool can guarantee monetisation.
''', encoding='utf8'); print('recorded; wrote publish.md')
print('TOO SIMILAR' if E else 'ORIGINAL ENOUGH'); sys.exit(1 if E else 0)
