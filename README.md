# Explainer-video-skill

Two skills for AI coding agents that turn **your narration audio and script** into a finished 3D explainer video. They work with Claude Code, Codex and Antigravity.

| Skill | Makes |
|---|---|
| `mechanism-explainer-video` | vertical videos (1080x1920) for YouTube Shorts and Reels |
| `long-explainer-video` | long YouTube videos (1920x1080), or 9:16 if you ask for it, with fuller surroundings, captions from your script, chapters and a thumbnail |

The agent writes new Blender scenes for each video, times them to your voice, and adds labels (Tamil and other Indic scripts are supported), sound effects and quality checks. Extra model packs cover space, history and surroundings.

## What you need

- Claude Code, Codex or Antigravity, installed and opened at least once
- Python 3.11, Blender 4.2 or newer, and a full build of ffmpeg
- About 2 GB of free disk space per video
- An NVIDIA graphics card is recommended. Without a good card, rendering can be many times slower.

Developed and tested on Windows 11 with Blender 4.4. macOS and Linux are untested.

## Install

**1. Install the programs**

Windows (PowerShell; close and reopen it afterwards):

```powershell
winget install Git.Git
winget install Python.Python.3.11
winget install BlenderFoundation.Blender.LTS.4.5
winget install Gyan.FFmpeg
```

macOS: `brew install git python@3.11 ffmpeg` and `brew install --cask blender`

**2. Download and install the skills** (on macOS or Linux, use `python3`)

```
git clone https://github.com/Kishore4647/Explainer-video-skill.git
cd Explainer-video-skill
python install.py
python scripts/doctor.py --install
```

`install.py` copies both skills into each supported agent it finds. `doctor.py` sets up the Python packages and checks the computer. It must end with `READY`; any `FIX` line says what to do.

**3. Restart your agent.**

No Git? Choose **Code > Download ZIP** on GitHub, extract it, open a terminal in that folder and run the two `python` commands.

### Where the skills are installed

`long-explainer-video` is placed beside each folder below.

| Agent | Folder |
|---|---|
| Claude Code | `~/.claude/skills/mechanism-explainer-video` |
| Codex | `~/.agents/skills/mechanism-explainer-video` |
| Antigravity | `~/.gemini/config/skills/mechanism-explainer-video` |
| Antigravity (older builds) | `~/.gemini/antigravity/skills/mechanism-explainer-video` |

For another agent that supports `SKILL.md` skills, copy the installed skill folders into its skills folder. Other agents are untested.

## Make a video

Put your audio and script in a new folder, open that folder in your agent, and type:

> Use the long-explainer-video skill. My audio is audio.mp3 and my script is script.txt. Make the video.

This makes a 16:9 video. Add "in 9:16" for a vertical one, or name the mechanism-explainer-video skill for a Short.

The first video also downloads a speech-timing model, so stay online.

## Update

```
git pull
python install.py
```

This replaces the installed copies, so keep your own videos outside the skill folder.

## Before you publish

- Use your own voice, script and channel name, and check the facts.
- Watch the draft first: changes are quick before the long final render. Then watch the whole final video. The automatic checks do not catch everything.
- The originality checks aim to lower the risk of repetitive content. They cannot guarantee YouTube monetisation.

## Credits

The font licence is in `assets/fonts/OFL.txt`. Image credits are in `assets/space/CREDITS.txt`.
