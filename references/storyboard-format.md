# storyboard.json

Times: seconds, `"w12"`, `"w12e"`, `"w12+0.3"`, `"end"`. Positions are fractions of the frame: `[x, y]`, y down from the top.

```json
{
 "title": "Why a pressure cooker whistles", "fps": 30, "size": [1080, 1920],
 "originality": {"hook_type":"", "structure":"", "setting":"", "palette":"", "analogy":"", "closing":"", "whats_new":"", "human_input":""},
 "realistic_scenes": false, "ai_music": false,
 "facts": [{"claim":"...", "source":"title or URL"}],
 "shots": [
  {"id":"whistle", "start":0, "shows":"weight rattles, steam shoots out"},
  {"id":"open_pot", "start":"w4-0.3", "shows":"..."}
 ],
 "insets": [{"id":"phone_motor", "start":"w80", "end":"w88", "pos":[0.72,0.68]}],
 "overlays": [],
 "sfx": [{"name":"whoosh", "at":"w4-0.4"}, {"name":"engine", "at":"w20", "until":"w30", "gain":-3}],
 "music": {"file":"bed.mp3", "gain":-20, "licence":"where it is from and why it may be used"}
}
```

- A shot ends where the next one starts; the last ends with the audio. `id` must be a valid function name part: `shot_<id>` in scene.py.
- Start a cut 0.1-0.35 s before the word, in the pause, so the picture is there when the word is heard.
- An inset is a second scene in a yellow-rimmed circle over the main picture, for comparisons. It is square and has its own `shot_<id>`. Optional, like `music`.
- sfx names: whoosh pop ding thud click clank buzz rise spring; with `until`: hiss engine rattle water whir bubble scrape. `gain` in dB.

## Overlays
Common: `at`, `until` (default: end of shot, at most 2.2 s), `pos`, `color` (yellow white red green orange blue or #hex), `size`.

| type | extra fields |
|---|---|
| hook | `lines`: ["white line","yellow line"], `y` |
| label | `text` |
| callout | `text`, `anchor` (3D point named with `k.anchor` in **that** shot), `pos` of the text |
| cross / tick | `anchor` or `pos` |
| checklist | `items`: [{"text":"Drum","at":"w20","done":"w31"}] (grey with "?" until done) |
| meter | `text`, `keys`: [["w5",0],["w9",1]], `height` |
| gauge | `text`, `keys` 0..1 |
| counter | `keys` with real numbers, `prefix`, `text` (suffix), `decimals` |
| arrow | `dir`: up down left right or degrees, `length` |
| ring | `anchor`; circle that follows a small 3D point, `size` in pixels (automatic if left out) |
| subscribe | `text`, `pos` |

A callout must stay inside one shot, because its anchor belongs to that shot. `validate.py` and the preview list overlaps, off-screen anchors and text in the Shorts button area.
