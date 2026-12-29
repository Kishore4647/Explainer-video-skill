"""python install.py [--all] : copy this skill to the agents found on this computer. --all also creates folders for agents not found."""
import shutil, sys, os; from pathlib import Path
S = Path(__file__).resolve().parent; NAME = 'mechanism-explainer-video'; H = Path.home(); n = 0
T = {'Claude Code': (H/'.claude', H/'.claude/skills'), 'Codex': (H/'.codex', H/'.agents/skills'), 'Antigravity': (H/'.gemini', H/'.gemini/config/skills'), 'Antigravity (older builds)': (H/'.gemini/antigravity', H/'.gemini/antigravity/skills')}
for name, (probe, d) in T.items():
    if not probe.exists() and '--all' not in sys.argv: print(f'skip  {name}: not found on this computer'); continue
    t = d / NAME
    if t.resolve() == S: continue
    if t.exists():
        if not (t/'kit/mk.py').exists(): print(f'STOP  {t} exists and is not this skill'); continue
        shutil.rmtree(t)
    shutil.copytree(S, t, ignore=shutil.ignore_patterns('__pycache__', '.git*')); print(f'done  {name}: {t}'); n += 1
print(f'installed in {n} place(s). For one workspace only, copy the folder to .claude/skills  (Claude Code) or .agents/skills (Codex, Antigravity) in that workspace.')
