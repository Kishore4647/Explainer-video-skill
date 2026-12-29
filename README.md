# Explainer-video-skill

A skill for AI coding agents that turns **your narration audio and script** into a finished vertical 3D explainer video (1080x1920, for YouTube Shorts and Reels). It works with Claude Code, Codex and Antigravity.

The agent writes new Blender scenes for each video, times them to your voice, and adds labels (Tamil and other Indic scripts are supported), sound effects and quality checks. Extra model packs cover space and history topics.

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

**2. Download and install the skill** (on macOS or Linux, use `python3`)

```
git clone https://github.com/Kishore4647/Explainer-video-skill.git
cd Explainer-video-skill
python install.py
python scripts/doctor.py --install
```

`install.py` copies the skill into each supported agent it finds. `doctor.py` sets up the Python packages and checks the computer. It must end with `READY`; any `FIX` line says what to do.

**3. Restart your agent.**

No Git? Choose **Code > Download ZIP** on GitHub, extract it, open a terminal in that folder and run the two `python` commands.

### Where the skill is installed

| Agent | Folder |
|---|---|
| Claude Code | `~/.claude/skills/mechanism-explainer-video` |
| Codex | `~/.agents/skills/mechanism-explainer-video` |
| Antigravity | `~/.gemini/config/skills/mechanism-explainer-video` |
| Antigravity (older builds) | `~/.gemini/antigravity/skills/mechanism-explainer-video` |

For another agent that supports `SKILL.md` skills, copy this folder into its skills folder and name it `mechanism-explainer-video`. Other agents are untested.

## Make a video

Put your audio and script in a new folder, open that folder in your agent, and type:

> Use the mechanism-explainer-video skill. My audio is audio.mp3 and my script is script.txt. Make the video.

The first video also downloads a speech-timing model, so stay online.

## Update

```
git pull
python install.py
```

This replaces the installed copy, so keep your own videos outside the skill folder.

## Before you publish

- Use your own voice, script and channel name, and check the facts.
- Watch the whole video. The automatic checks do not catch everything.
- The originality checks aim to lower the risk of repetitive content. They cannot guarantee YouTube monetisation.

## Credits

The font licence is in `assets/fonts/OFL.txt`. Image credits are in `assets/space/CREDITS.txt`.
