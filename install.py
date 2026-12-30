"""python install.py [--all] : copy both skills (mechanism-explainer-video, long-explainer-video) to the agents found on this computer. --all also creates folders for agents not found."""
import shutil, sys; from pathlib import Path
S = Path(__file__).resolve().parent; H = Path.home(); n = 0; SKIP = shutil.ignore_patterns('__pycache__', '.git*', 'install.py', 'README.md')
T = {'Claude Code': (H/'.claude', H/'.claude/skills'), 'Codex': (H/'.codex', H/'.agents/skills'), 'Antigravity': (H/'.gemini', H/'.gemini/config/skills'), 'Antigravity (older builds)': (H/'.gemini/antigravity', H/'.gemini/antigravity/skills')}
def put(name, t):
    """Both skills share scripts, kit, assets, tests and references; the long one has its own SKILL.md and extra references from long/."""
    if t.exists():
        if not (t/'kit/mk.py').exists(): print(f'STOP  {t} exists and is not this skill'); return 0
        shutil.rmtree(t)
    shutil.copytree(S, t, ignore=lambda d, f: SKIP(d, f) | ({'long'} if Path(d) == S else set()))
    if name == 'long-explainer-video': shutil.copytree(S/'long', t, dirs_exist_ok=True)
    return 1
for agent, (probe, d) in T.items():
    if not probe.exists() and '--all' not in sys.argv: print(f'skip  {agent}: not found on this computer'); continue
    for name in ('mechanism-explainer-video', 'long-explainer-video'):
        if put(name, d/name): print(f'done  {agent}: {d/name}'); n += 1
print(f'{n} copies installed. For one workspace only, copy them from there to .claude/skills (Claude Code) or .agents/skills (Codex, Antigravity) in that workspace.')
