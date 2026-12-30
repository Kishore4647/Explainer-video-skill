---
name: long-explainer-video
description: Turns a narration audio file plus its script into a finished 3D explainer video with full environments suited to the topic (space with stars and planets, a street with houses and lights), word-for-word captions from the script, measured audio-to-picture sync, chapters, a thumbnail, and a review of every asset and shot as the audience before the final render. Default output is long YouTube format, 16:9 at 1920x1080; makes 9:16 only when the request asks for Shorts, Reels, vertical or 9:16. Use when the user gives voice audio and a script and wants a YouTube video, long video, documentary-style explainer, or any topic explained with rich surroundings in Tamil or other languages, or wants to edit or re-render one made with this skill.
---

# Long explainer video

Input: narration audio + the exact script. Output: `final.mp4` (30 fps, -14 LUFS), `thumbnail.jpg`, and `publish.md` with the chapter times.

Blender renders the 3D, ffmpeg burns the text, Python does timing, sound and checks, all on this computer. **You write new Blender code for every video.** The kit supplies parts and surroundings, never a finished video.

`SKILL` below means the folder holding this file. Use `python` or `python3`, whichever exists. Quote paths that contain spaces.

## Picture shape: decide this first

| The request says | `--format` | Size |
|---|---|---|
| nothing about shape, or "YouTube video", "long video", 16:9 | `long` | 1920x1080 |
| 9:16, vertical, Shorts, Reels | `short` | 1080x1920 |

A short audio file is not a reason to choose 9:16. All other steps are the same for both.

## Rules that are never skipped

1. Use the user's audio and script as given. Captions show the user's script, word for word. Never invent facts. If the script is technically wrong, tell the user before building.
2. Reference channels and videos are for learning craft only: pace, richness, camera, light. Never copy their names, logos, characters, wording, designs or shots. Never start from an earlier project's `scene.py`.
3. Only the user's own brand and material they have rights to. All sound effects come from `sfx.py`; music only with a licence note.
4. Look at the images. A script saying VALID or PASSED does not mean the picture is right.
5. Do not promise monetisation. The checks lower risk; YouTube decides.
6. Never fill in the review file without having opened the pictures. It exists to make you look.

## Workflow

### 1. Check the machine
`python SKILL/scripts/doctor.py --install`, fix every `FIX` line, continue on `READY`.

### 2. Collect inputs
Audio, script, brand. If `brand.json` does not exist in the folder that holds all projects, ask once, in one message, for channel name, handles, logo (optional) and whose voice it is (`own`, `own_clone`, `hired`, `ai`):

```json
{"channel_name":"...","sub_line":"YouTube · Instagram","handles":["YouTube: @..."],"logo":"logo.png","voice":"own"}
```

`python SKILL/scripts/new_project.py projects/<topic> --audio voice.mp3 --script script.txt --brand projects/brand.json --format long`

### 3. Time the words
`python SKILL/scripts/align.py projects/<topic>` prints every sentence with numbered words. `"w14"` is the start of word 14, `"w14e"` its end, also `"w14+0.3"` and `"end"`. All pictures, captions and sounds are timed with these numbers, never with guessed seconds. A weak-match warning means the script differs from the audio: compare, correct `script.txt`, or retry with `--model medium`.

### 4. Understand the script
Read `references/long-format.md`. For every sentence write down: what is claimed, what the viewer must **see** to believe it, and on which word. Check each factual claim against a reliable source; they go into `facts`.

### 5. Plan the places
Read `references/environments.md`. List the few places the story visits and fill in near, middle, far, light, life and details for each. The topic decides the surroundings: a road has houses, lamps, trees, traffic and people; space has stars, gas, planets, dust and hard sunlight. An object alone on an empty background is only right for a short diagram.

### 6. Decide what makes this video different
Read `projects/channel-ledger.json` if it exists, then `references/originality.md`. Choose a hook, structure, set, palette, analogy and closing that differ from recent videos. Ask the user for one personal contribution; if they give none, write in `human_input` exactly what they did supply.

### 7. Write `storyboard.json`
Read `references/storyboard-format.md`, then the fields added in `references/long-format.md`. Each shot has a place, a sentence in `shows`, and `beats`: which object is seen, appears or moves on which spoken word. The beats are measured later.

### 8. Write `scene.py`
Read `references/modelling.md`; skim the function lists in `kit/mk.py` and `kit/env.py`; read the topic reference if one fits. Write in this order: hero parts, places, one `asset_<name>(k)` for every important object, one `shot_<id>(k, S)` per shot.

### 9. Look at the assets
```
python SKILL/scripts/validate.py projects/<topic>
python SKILL/scripts/render.py projects/<topic> --assets --workers 3
```
Open every image in `build/asset_sheets/` and judge each object by itself, from all sides. Improve it now: a weak object looks weak in every shot.

### 10. Look at the shots as the audience
```
python SKILL/scripts/render.py projects/<topic> --preview --workers 3
python SKILL/scripts/review.py projects/<topic>
```
Open every image in `build/review/`. Each shows the shot with the words that are heard. Follow `references/audience-review.md`: list what is wrong and what could be richer, change `scene.py`, render the changed shots, look again. Expect three or more rounds. Then answer every entry in `build/review/review.json`. `review.py projects/<topic> --check` must print `REVIEW PASSED`; the final render refuses to start before that, and a changed shot must be judged again.

### 11. Draft, movement and sync
```
python SKILL/scripts/render.py projects/<topic> --draft --workers 3
python SKILL/scripts/assemble.py projects/<topic> --draft
python SKILL/scripts/motion.py projects/<topic> --draft
python SKILL/scripts/sync.py projects/<topic> --draft
```
Run the render in the background. `motion.py` prints a `CHECK` line for each jump, flash, flicker, frozen picture or sliding person; open every image in `build/motion_sheets/`. `sync.py` compares the recorded 3D scene with the spoken words; every `MISS` is corrected in the scene or timing. Do not delete or loosen a beat to make it pass.

Give the user `draft.mp4` and ask them to watch it with sound and name the time in the red mark of anything to change. Wait for the answer unless they told you to go straight to the final.

### 12. Originality gate
`python SKILL/scripts/ledger.py check projects/<topic>` must say `ORIGINAL ENOUGH`. If not, change the design, not the labels.

### 13. Final
```
python SKILL/scripts/render.py projects/<topic> --workers 2
python SKILL/scripts/motion.py projects/<topic>
python SKILL/scripts/sync.py projects/<topic>
python SKILL/scripts/assemble.py projects/<topic>
python SKILL/scripts/qa.py projects/<topic>
python SKILL/scripts/thumb.py projects/<topic>
```
Run the render in the background; it resumes after an interruption and re-renders only changed shots. Use `--workers 1` if Blender runs out of memory. Tell the user the expected time: `render.py` prints it as it goes. Open every image in `build/motion_sheets/` and `build/final_sheets/` and the thumbnail. Fix all `ERROR` lines and judge each `WARN`.

### 14. Record and hand over
`python SKILL/scripts/ledger.py record projects/<topic>` writes `publish.md`. Give the user the paths of the video and thumbnail, the chapter times, the AI-use answer, the facts to double-check, and anything weaker than you wanted. You cannot hear the sound or see true motion, so ask them to watch it once fully.

## Files

| Read when | File |
|---|---|
| planning story, camera, captions, beats, chapters | `references/long-format.md` |
| planning and building places | `references/environments.md` |
| judging assets and shots | `references/audience-review.md` |
| basic storyboard fields and overlay types | `references/storyboard-format.md` |
| writing scene.py | `references/modelling.md` |
| storytelling and look of mechanisms | `references/style-guide.md` (written for Shorts: where it differs, `long-format.md` wins) |
| space | `references/space.md` |
| history, temples, forts, ships | `references/history.md` |
| how this video differs, policy questions | `references/originality.md` |
| a command fails or a picture looks wrong | `references/troubleshooting.md` |
