# Long format

Where this differs from `style-guide.md` or `storyboard-format.md`, this file wins.

## Story
- 0-6 s: the most surprising true statement of the script, shown, not announced. No logo opening.
- Then a question the viewer now has. The rest answers it in steps, each step raising the next question.
- **Give the viewer one thing to follow**: a drop of water, a parcel, a packet of light, a worker. It visits the places in order and joins them into one journey. Mark it with the `ring` overlay when it is small.
- About every 30-60 s change the kind of picture: a new place, a cutaway, a comparison of sizes, a map-like view from above, a close detail.
- Return at the end to the first place, now understood.
- Several chapters may reuse one well-built place from new angles. Better five rich places than twenty empty ones.

## Pace and camera (16:9)
- 2.5-6 s per shot, average below 4.8 s, none longer than 9 s. Cut in the pause before the new idea.
- Subject fills 35-70% of the frame height. The wide sides show the surroundings: do not leave them empty and do not hide the subject in the middle of them.
- Place the subject on a third and the text on the other side.
- Alternate wide, middle and close. The first shot of a new place is wide.
- One clear camera move per shot, always a little movement.
- For 9:16 use the pace and framing of `style-guide.md`.
- In 9:16 the caption stands at 74 % of the height and the channel handle at 84 %. Whatever the sentence is about must lie between 20 % and 70 %: aim the camera a little **below** the object so that it moves up. The working end of a tool (tip, bit, hand) at the bottom of the picture is the usual victim; check it on every review sheet.
- In 9:16 the visible width is only 0.56 of the height: two objects side by side need the camera about 20 % further away; tall things (shafts, towers, holes, rockets) fill the picture by themselves.
- Never leave the frame empty while one object is replaced by another: the new one enters while the old one leaves.
- Moving water, mud and air made with `k.flow` must be small and many (`r` about 0.015 of the visible height or less, `stretch` about 2), with a solid body of water or mud behind them. Few large ones look like eggs or beans. Loose soil and powder: `k.rocks`, never `k.ball`, and never stretch a pile with `scale`, which makes spikes; show it layer by layer.

## Extra storyboard fields
```json
{
 "format": "long",
 "places": {"roof": {"near":"...", "middle":"...", "far":"...", "light":"...", "life":"...", "details":"..."}},
 "shots": [{"id":"mars", "start":"w46-0.4", "place":"space", "shows":"...",
   "beats":[{"at":"w47","part":"mars","does":"inview"}, {"at":"w46","text":"13"}]}],
 "captions": {"highlight": ["w14","w21"]},
 "chapters": [{"at":0,"title":"..."}, {"at":"w24-0.4","title":"..."}, {"at":"w75-0.4","title":"..."}],
 "thumbnail": {"at":"w62", "lines":["white line","yellow line"], "side":"left", "zoom":1.3},
 "overlays": [{"type":"ring","anchor":"light","at":"w13","until":"w18-0.4"}]
}
```
- `places`: all six fields are needed, see `environments.md`.
- `beats`: at least one per shot, on the word that matters. `part` is the beginning of the object's name in Blender (the `name=` you gave it). `inview` = clearly visible while the word is spoken, `appears` = comes into view on it, `moves` = is moving on it, `turns` = is turning in its place (wheel, pipe, knob). `text` = that text appears on the word, or a counter reaches its last value on it. Things smaller than 2% of the frame height do not count as seen; for a small point that glows or carries a ring add `"size": 0.004`.
- `chapters`: needed for long videos over 90 s: at least three, the first at 0, each at least 10 s.
- `thumbnail`: a moment of the finished video, 2-4 words in large letters on the empty side. The letters must not cover the subject: `zoom` enlarges the picture and slides it away from the text. It must show something that is really in the video.
- `ring`: yellow circle that follows an anchor; `size` in pixels at 1080p, automatic when left out.

## Captions
On by default, cut from the user's script and timed by its words, bottom centre, white with important words yellow. Choose the yellow words with `highlight`: numbers, names and the key word of the sentence, not every word. `"captions": false` only if the user asks for none. If a caption is misspelled, the script is: tell the user.

Labels must not repeat the caption beside it. Use them for the name of a new thing, a number, a unit.
- Keep the bottom 15% free for captions.
- Counters and dials belong in a corner or beside the subject.
- State on screen when sizes or distances are not true to scale.

## Exact match of sound and picture
1. The cut comes 0.1-0.4 s before the first word of the new idea.
2. The named thing is in view **during** its word. Labels start on the word.
3. An action peaks on its verb: the hammer lands on "hits".
4. A number on screen reaches its value when the number is spoken. A counter and the thing it measures arrive together.
5. `sync.py` must report no `MISS`, in the draft and again in the final. `qa.py` also measures the voice against the original recording.
