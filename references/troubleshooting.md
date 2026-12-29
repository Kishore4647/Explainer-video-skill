# Troubleshooting

| Symptom | Do |
|---|---|
| `Blender 4.2+ not found` | install it, or set the `BLENDER` environment variable to the executable |
| `SHOT_FAIL` with traceback | the last line that mentions scene.py is the fault; fix and run `--shots <id>` |
| Blender exits without `SHOT_FAIL` | graphics memory or driver: `--workers 1`, fewer `rocks`/`tree` leaves; servers without a GPU need a display (`xvfb-run -a`) |
| weak alignment match | script differs from the audio, or noisy audio: fix script.txt, `--lang ta`, `--model medium` |
| one word is mistimed | shift it: `"w31-0.2"` |
| part has a hole instead of a red face | shape is not closed; see "Closed, thick shapes" in modelling.md |
| picture too dark | add `lamp`, check that walls do not block the sun, change `sun_from` |
| flickering surfaces | two faces at the same height; separate by 2 mm |
| hand misses the object | `WARN reach` shows the distance; move the person closer |
| `anchor ... not defined` | call `k.anchor(name, obj, offset)` in that very shot |
| Tamil letters broken | text was drawn in 3D or by another tool; use overlays, and an ffmpeg with libass |
| script has letters outside Tamil/Latin | replace `assets/fonts/ExplainerBaloo.ttf` with a font for that script whose internal name is "Explainer Baloo", or change `FONT` in scripts/common.py and the style name in scripts/overlay.py |
| final render too slow | use the default `--quality standard`; lower `--samples 8`; fewer `puffs` and glass surfaces filling the frame |
| graphics card very hot | rendering pauses by itself at 86 C (NVIDIA only) and continues 10 C lower; `--max-temp 80` is gentler. Frequent pauses mean the card needs cleaning. Never raise the limit above 90 |
| `TOO SIMILAR` | redesign; see originality.md |

People self-test: `tests/people_test.py` (0 to 3), space: `tests/space_test.py` (0 to 5), history: `tests/history_test.py` (0 to 11, optional time in seconds), same arguments as below.

Kit self-test: `blender -b --factory-startup -P SKILL/tests/kit_test.py -- <outdir> 0` (scenes 0 to 3), then look at the pictures.
