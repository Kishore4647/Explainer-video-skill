"""new_project.py <folder> --audio voice.mp3 --script script.txt --brand brand.json"""
import argparse, shutil, json; from pathlib import Path
import common as c
p = argparse.ArgumentParser(); p.add_argument('folder'); p.add_argument('--audio', required=True); p.add_argument('--script', required=True); p.add_argument('--brand'); p.add_argument('--format', choices=['long', 'short'], help='long = 16:9 1920x1080, short = 9:16 1080x1920'); a = p.parse_args()
d = Path(a.folder); d.mkdir(parents=True, exist_ok=True)
if (d / 'storyboard.json').exists(): c.die(f'{d} already holds a project; choose a new folder')
for f in (a.audio, a.script, *([a.brand] if a.brand else [])):
    if not Path(f).exists(): c.die(f'not found: {f}')
shutil.copy2(a.audio, d / ('audio' + Path(a.audio).suffix.lower())); (d / 'script.txt').write_text(Path(a.script).read_text(encoding='utf-8-sig'), encoding='utf8')
if a.brand:
    b = c.rd(a.brand); lg = b.get('logo')
    if lg:
        q = Path(lg) if Path(lg).is_absolute() else Path(a.brand).resolve().parent / lg
        if not q.exists(): c.die(f'logo not found: {q}')
        shutil.copy2(q, d / ('logo' + q.suffix)); b['logo'] = 'logo' + q.suffix
    c.wr(d / 'brand.json', b)
else: c.wr(d / 'brand.json', {'channel_name': '', 'sub_line': '', 'handles': [], 'logo': '', 'voice': 'ASK: own | own_clone | hired | ai'})
if a.format: (d / 'format.txt').write_text(a.format)
print(f'created {d.resolve()}\nnext: align.py "{d}"')
