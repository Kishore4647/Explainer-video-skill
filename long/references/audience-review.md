# Review as the audience

Done on the assets, on the preview, and once more on the final sheets. Imagine someone on a phone who has never heard of the topic, is about to scroll away, and does not know what you intended.

## For every asset
- Without a label, what would they call it? If the answer is wrong or "a ball", model further.
- Proportions, colour, material as in reality? Compare with knowledge or a photo, not with your code.
- From behind, above and close: holes, flat backs, box-like stones, floating parts, visible facets?
- Does any pattern accidentally look like something else, such as a face or letters?

## For every shot, in this order
1. Cover the text. What is seen, in one sentence? Is it what is being **said** at that moment?
2. Is the named thing the first thing the eye finds?
3. Is anything false: light from the wrong side, shadow without cause, wrong size, a part passing through another (calculate the closest distance for anything flying past a globe), a person looking the wrong way, something visible before it was introduced or gone afterwards?
4. Is the number on screen true when it is shown, and does the picture agree with it?
5. Is text readable at phone size, spelled as in the script, off the subject, off other text?
6. Black, washed out, empty or hazy areas? Same look as the shot before?
7. **What would make it richer?** Name one thing: another layer, something alive, wear, better light, a stronger angle. Add it if the shot looks bare.

Watch the four pictures of a shot as a sequence: something must have changed, in the right direction.

## Filling in `build/review/review.json`
For each asset and shot:
```json
"mars": {"key":"(leave)", "seen":"red planet, two moons, the light passes in front",
 "matches_words":"13 minutes is shown while it is said", "fault":"none left; moon covered the label, moved",
 "could_be_richer":"ground view added as the next shot", "verdict":"ok"}
```
Write what you saw in the picture, not what the code should do. Leave the verdict at `look` while a fault remains. A fault you cannot fix is told to the user at the end.
