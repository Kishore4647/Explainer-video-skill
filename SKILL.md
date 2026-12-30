---
name: mechanism-explainer-video
description: Turns a narration audio file plus its script into a finished vertical 3D "how does it work / what is inside" explainer video (YouTube Shorts, Reels) with Blender-built scenes, red-faced cutaways, tracked labels, correct Tamil and other Indic captions, sound effects and QA, plus originality checks aimed at YouTube's repetitive-content and reused-content rules. Use when the user gives voice audio and a script and asks for an explainer, mechanism, cutaway, machine or "உள்ள என்ன இருக்கு" style video, or wants to edit or re-render one made with this skill. For 16:9 or long YouTube videos use long-explainer-video instead.
---

# Mechanism explainer video

Input: narration audio + the exact script. Output: `final.mp4` (1080x1920, 30 fps, -14 LUFS) and `publish.md`.

Everything runs locally: Blender renders the 3D, ffmpeg burns the text, Python does timing, sound and checks. **You write new Blender code for every video.** The kit supplies primitives (lathe, gear, cutaway, steam, person), never a finished scene. That is what gives the quality, and it is what keeps the channel from looking templated.

`SKILL` below means the folder holding this file. Use `python` or `python3`, whichever exists. Quote paths that contain spaces.

## Rules that are never skipped

1. Use the user's audio and script as given. Do not rewrite narration, and never invent facts. If the script says something technically wrong, tell the user before building.
2. Never open, copy or adapt an earlier project's `scene.py` as a starting point. Never copy another channel's name, logo, wording or shots. Reference videos are for style only.
3. Only the user's own brand, only material they have rights to. All sound effects come from `sfx.py`; music only with a licence note.
4. Look at the images. A script saying VALID or PASSED does not mean the picture is right.
5. Do not promise monetisation. The checks lower risk; YouTube decides.

## Workflow

### 1. Check the machine
`python SKILL/scripts/doctor.py --install` and fix every `FIX` line (it prints the install command). Continue only on `READY`.

### 2. Collect inputs
Needed: audio file, script text, brand. If the brand file does not exist yet, ask once, in one message, for: channel name, handles, logo image (optional), and **whose voice it is** (`own`, `own_clone`, `hired`, `ai`). Save it as `brand.json` in the folder that holds all projects and reuse it:

```json
{"channel_name":"...","sub_line":"YouTube · Instagram","handles":["YouTube: @...","Instagram: @..."],"logo":"logo.png","voice":"own"}
```

`python SKILL/scripts/new_project.py projects/<topic> --audio voice.mp3 --script script.txt --brand projects/brand.json`

### 3. Time the words
`python SKILL/scripts/align.py projects/<topic>` prints each sentence with numbered words. Those numbers are how everything is timed: `"w14"` is the start of word 14, `"w14e"` its end, `"w14+0.3"`, `"end"`. A weak-match warning means the script differs from the audio: compare, fix `script.txt`, or retry with `--model medium`.

### 4. Research the mechanism
List the parts, what touches what, what moves, which way, and the real proportions. Check each technical claim in the script against a reliable source; they go into `facts`. Wrong mechanics is the most damaging error in this format. If reference photos help, look at them, but model from understanding.

### 5. Decide what makes this video different
Run `python SKILL/scripts/ledger.py list projects/<topic>` once a storyboard exists, or read `projects/channel-ledger.json`, to see recent videos. Then read `references/originality.md` and choose a hook, structure, set, palette, analogy and closing that differ. Ask the user for one personal contribution (an observation, a local example, an opinion, a photo of the real thing) and record it in `human_input`. If they give none, write exactly what they did supply, such as "wrote and recorded the narration".

### 6. Write `storyboard.json`
Read `references/style-guide.md`, then `references/storyboard-format.md`. One shot per idea, cut on the word. For each shot, `shows` states what the viewer sees that proves the line.

### 7. Write `scene.py`
Read `references/modelling.md` and skim the function list in `kit/mk.py`. Write set functions, hero-part functions, then one `shot_<id>(k, S)` per shot. Model the hero carefully: 60% of the effort goes there.

### 8. Validate and preview, then repeat
```
python SKILL/scripts/validate.py projects/<topic>
python SKILL/scripts/render.py projects/<topic> --preview
```
Open **every** image in `build/preview_sheets/` and go through the review list below. Fix, then preview only what changed with `--shots a,b`. Expect two to four rounds.

Then make the draft: the whole video, small, with the real voice, text and sounds. It takes a fraction of the final render.
```
python SKILL/scripts/render.py projects/<topic> --draft --workers 3
python SKILL/scripts/assemble.py projects/<topic> --draft
python SKILL/scripts/motion.py projects/<topic> --draft
```
Run the render in the background. `motion.py` measures the 3D scene on every frame and prints a `CHECK` line for each sudden jump, flash, flicker, frozen picture, sliding person or snapping limb. Open every image in `build/motion_sheets/`: `check_*` shows those moments frame by frame, `shots_*` the busiest moment of every shot. Judge each one: a cut inside a shot or a bang may be intended, a fault is fixed. It does not notice parts passing through each other or an unnatural way of moving, so look for those in the strips.

Give the user `draft.mp4` and ask them to watch it with sound and name the time (shown in the red mark) of anything to change. Changes are cheap now and cost a long render later, so wait for their answer unless they told you to go straight to the final. Do not start the final render with a known fault.

### 9. Originality gate
`python SKILL/scripts/ledger.py check projects/<topic>` must say `ORIGINAL ENOUGH`. If not, change the design. Never edit the ledger or reword labels to get past it.

### 10. Final render and assembly
`render.py projects/<topic>` runs at about 1 second per frame on an old 8 GB graphics card (about an hour for two minutes of video), much faster on a recent one. Run it in the background. `--quality high` renders the 3D at full 1080p and takes about four times longer. It resumes after interruption and re-renders only changed shots. Use `--workers 1` if Blender runs out of memory. Then:
```
python SKILL/scripts/motion.py projects/<topic>
python SKILL/scripts/assemble.py projects/<topic>
python SKILL/scripts/qa.py projects/<topic>
```
The final movement check sees every picture, a draft only one in three, so single bad frames show up here. Open every image in `build/motion_sheets/` and `build/final_sheets/`. Fix all `ERROR` lines and judge each `WARN`.

### 11. Record and hand over
`python SKILL/scripts/ledger.py record projects/<topic>` stores the video in the channel memory and writes `publish.md`. Give the user the path to `final.mp4`, the AI-use answer from `publish.md`, the facts to double-check, and anything that is weaker than you wanted. Ask them to watch it once with sound: you cannot hear it.

## Review list for every preview sheet

- Without the text, is it clear what the shot shows? Is the subject large (at least half the frame width) and lit?
- Does the mechanism match reality: contact, direction, order, proportions? Nothing floating, nothing passing through solid parts?
- **Continuity:** walk through the shots in story order. Is any part visible before the narration has introduced it (the opening hook may show the finished object)? Does any part vanish again afterwards? Model the unfinished versions, for example a lid that has no hole yet.
- Is a part named at the moment it appears, with its callout dot on the right part?
- Is all text readable at phone size, spelled as in the script, clear of the subject and of other text?
- Do neighbouring shots differ in angle or distance? Does something move in each shot (compare its three stills)?
- Are any shots black, washed out, empty or blurred by depth of field?

## Files

| Read when | File |
|---|---|
| choosing shots, pace, camera, text | `references/style-guide.md` |
| writing storyboard.json | `references/storyboard-format.md` |
| writing scene.py | `references/modelling.md` |
| the topic is space, rockets, satellites, planets | `references/space.md` |
| the topic is forts, temples, ships, old weapons, kings, armies, building methods | `references/history.md` |
| choosing how this video differs; policy questions | `references/originality.md` |
| a command fails or a picture looks wrong | `references/troubleshooting.md` |
