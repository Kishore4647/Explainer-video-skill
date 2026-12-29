"""Check the machine; --install creates the Python environment. Standard library only."""
import sys, os, shutil, subprocess, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import common as c
a = argparse.ArgumentParser(); a.add_argument('--install', action='store_true'); a = a.parse_args(); ok = True
def line(good, name, info):
    global ok; ok &= bool(good); print(('OK    ' if good else 'FIX   ') + name + ': ' + info)
if a.install and not c.VPY.exists():
    c.HOME.mkdir(parents=True, exist_ok=True); uv = shutil.which('uv')
    subprocess.check_call([uv, 'venv', '-q', '--python', '3.11', str(c.VENV)] if uv else [sys.executable, '-m', 'venv', str(c.VENV)])
if a.install:
    uv = shutil.which('uv'); pk = ['faster-whisper', 'numpy', 'pillow']
    subprocess.check_call([uv, 'pip', 'install', '-q', '--python', str(c.VPY), *pk] if uv else [str(c.VPY), '-m', 'pip', 'install', '-q', *pk])
b, v = c.find_blender()
line(b, 'Blender', f'{v} at {b}' if b else 'need 4.2 or newer. Windows: winget install BlenderFoundation.Blender.LTS.4.5 | macOS: brew install --cask blender | or set BLENDER=path')
for t in ('ffmpeg', 'ffprobe'): line(shutil.which(t), t, shutil.which(t) or 'install ffmpeg (winget install Gyan.FFmpeg | brew install ffmpeg | apt install ffmpeg)')
if shutil.which('ffmpeg'):
    f = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True).stdout
    line(' ass ' in f, 'ffmpeg libass', 'present' if ' ass ' in f else 'this ffmpeg build has no libass; install a full build')
if c.VPY.exists():
    r = subprocess.run([str(c.VPY), '-c', 'import faster_whisper,numpy,PIL'], capture_output=True, text=True); line(r.returncode == 0, 'Python packages', 'present' if r.returncode == 0 else 'run doctor.py --install')
else: line(False, 'Python environment', 'run doctor.py --install')
line(c.FONT.exists(), 'Font', str(c.FONT)); g = shutil.disk_usage(Path.cwd()).free / 1e9; line(g > 5, 'Disk', f'{g:.0f} GB free here (about 2 GB per video)')
print('\nREADY' if ok else '\nNOT READY: fix the lines above'); sys.exit(0 if ok else 1)
