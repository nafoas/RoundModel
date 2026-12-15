# Light plan: the Fullbright Bnuy (approved 2026-12-08; L0 done 2026-12-13; L1-L2 first pass 2026-12-13, stopped at the light test)

Written 2026-12-08, revised with the owner's answers the same day. Owner: "After that, begin."

## The goal, in the owner's words
- "each pixel of him is his true fur color, light independent, and yet when the lighting conditions of the photo
  are recreated, it looks the same as it does in the normal anchor. That way he is dynamically lit, and there
  aren't bright spots/shadows baked into his fur texture."
- "his master is also affected by where the light is."
- "the master still needs to come out pixel-by-pixel identical, due to him still being illuminated by the same
  lighting conditions as the photo ... it allows you to directly check how right you got the lighting conditions,
  and it provides a direct point of reference."
- "lighting should come before those other steps, since it provides a consistent texture."

So the model stores two separate things:
- **His true colour** (the Fullbright Bnuy): no light in it, the master included.
- **Each photo's light:** the conditions that photo was taken in.

He is drawn as true colour × light.
- **Under the anchor's light, from the anchor's camera:** the model must be the PNG, pixel for pixel.
- **The check must be a real test:** that match must also measure how right the light is, not pass by
  construction.

## What the light is made of
How bright a bit of his fur looks in a photo depends on:
1. **How squarely it faces the main light.** The light is far away compared with his size, so its distance hardly
   changes across him. The anchor's main light was measured earlier (DECISIONS, "The light in the anchor photo"):
   one soft light from above, about 33 deg from straight up toward his right, explaining 94%.
2. **His body's own shading is NOT light** (owner, 2026-12-08: "don't mistake parts of his body that cast a shadow
   as being a shadow caused by the light, as those genuinely are baked into how he is"):
   - the darker greyish seam rising from his mouth through his cheeks, where his neck rotates (the approved head
     line's crease);
   - creases and folds, and the shade his own parts cast on him.
   These are part of him and stay in his true colour. The light model has no self-shadowing: it takes out only the
   broad light (items 1, 3 and 4).
3. **The soft fill from the room:** light from the ceiling and walls, from above; light bounced off the floor, from
   below. In the anchor this is the navy blanket's blue. Fill is coloured, so everything is done per colour
   channel.
4. **The camera:** exposure and white balance. These are part of each photo's light, and they replace stage A's
   white-balance gain.

Each photo's light is a handful of numbers (about 13), far too few to copy the picture:
- the main light's direction, colour and softness;
- the fill colour from above;
- the fill colour from below.

All the light maths is done in linear light. The photos are sRGB (checked: every photo carries an sRGB profile),
and they are converted back to sRGB only for drawing. No photo is clipped: his brightest fur is below pure white
in all ten (checked), so the light can be read everywhere.

## His true white (owner, 2026-12-08)
> "I think his true white would be best determined by looking at the current parts of his photo that look the most
> directly illuminated, and trying to work out what his "average" RGB is. He isn't, like, totally white. He is off
> white, and even a little greyish with some lavender hues at places. So don't just go off of completely white and
> call it a day. He has layers to his color."

- **It is measured, never assumed.** It is the average colour of his normal fur in the anchor, taken where the
  anchor's light falls on it most directly:
  - "Most directly" comes from which way the fur faces the light, not from how bright it is. A shiny spot is bright
    without being his colour, so brightness alone could pick shine.
  - Before averaging, the brightest and darkest few percent are dropped, so stray shine or a shaded hair cannot pull
    it.
  - Whatever off-white it measures is his white: greyish, lavender, warm. It is never rounded to pure white.
- **His layers stay.** His white is only the reference that fixes the light's scale. Each pixel's true colour keeps
  its own grey or lavender; only the light comes out.
  - Checked: the variety of his fur's colour, measured before and after taking the light out, must survive.
  - A flattened, one-colour coat is a failure (it happened once, 2026-12-13, lesson 55: the check now runs every time).
- **His white for the true colour** (owner, 2026-12-14: "his white in the photo is just his white"; brightness
  chosen by the owner 2026-12-15): the light's colour on his forehead, where he is plainly lit, is white, so his
  white's hue is the photo's forehead (a* 2.0, b* 1.1; it agrees with the hue from every photo, a* 2.6, b* 1.5;
  lesson 57). Its brightness: **his forehead's** (owner, 2026-12-15: "Take his forehead's brightness as the
  fullbright bnuy one, going forward ... since that's the one where he is actually fullbright"; `light_scale`,
  `BRIGHTNESS`): the light is 1 on his forehead, so his white is the photo's forehead (L* about 80) and every other
  part of him comes out lighter than the photo by the same factor. The other, used for the fourth and fifth passes'
  first looks: the photo's brightness (the light averages 1 over his white fur; forehead L* 66-67). It is one
  number for all of him and changes no difference between his parts. Before that: the lightness of his head's fur
  as it looks (L* 71.8, 2026-12-13). The most directly lit white above still fixes the light's scale while fitting; his true colour is
  then rescaled (the light takes the opposite scale, so he relights the same).
- **His lavender against the blanket's blue.** The anchor's underside is bluish partly from the navy blanket (owner,
  2026-11-16: "some of the blueness from underneath is from that"). Where a lavender patch belongs is decided by the
  L3 test, never assumed either way:
  - it shows at the same place on him in other photos: it is his colour;
  - only in the anchor: it is the blanket.
  - **Owner, 2026-12-14: "Remove the lavender".** On the anchor the blanket's blue now comes out (read off his white
    fur along the blanket's own colour, only bluer than his up-facing fur; DECISIONS, "The lavender comes out").
    The L3 test above still runs: lavender at the same place on him in other photos comes back as his.
  - **Owner, 2026-12-14 (third pass): "his actual, true, natural white is being affected by something and pulled
    towards beige".** On the anchor every colour his white fur shows broader than about 1 cm is the light's, warm or
    blue, all of him at once (DECISIONS, "His white is the photo's white"). The L3 test still runs both ways: a
    colour at the same place on him in other photos comes back as his.
  - **Owner, 2026-12-15: "purely subtractive ... We don't change his color or smooth out actual differences".** The
    evening is gone (lesson 58). Nothing is read off his colour: only the fitted light's own blue (its navy fill from
    below) comes out. Whatever lavender that light does not explain stays in his true colour, undecided. The pinned
    navy step (the blanket as a real surface) and L3 decide it, never his colour alone.
- **Cross-check:** the same average, taken from each other photo's best-lit normal fur after its own light is taken
  out, should agree with the anchor's. The differences are reported.

## What counts as his normal fur (owner, 2026-12-08)
> "make sure to not let this apply to his nose, mouth, eye rings (his little dark eye rings, you know), etc.
> Anything that isn't his normal white fur. If it seems way too dark, pink, or otherwise weird, then that is
> probably not a pixel of his normal fur. Make sure to not mistake the shine in his eyes, or other white spots that
> aren't fur, as something you need to tint, as well. Assume every edge case."

**Not normal fur:**
- never used to find his white;
- never used to fit any light;
- never tinted toward his fur colour.

**How each part is handled:**

Owner, 2026-12-08: "for his little eye rings, nose, mouth, and ear insides, just don't touch those, as those
wouldn't change nearly as much as his white fur, due to them being so dark. Change the fur around his eyes and
mouth, but not his eye rings or the inside of his mouth"; his peets: "that is still fur"; eye shine: "as that isn't
a physical thing, treat anything like that as something not to change". And, reviewing L0 (2026-12-08): the
neck seam "should follow the actual color, since that is what we're measuring"; "The actual furry bits of his ears
are still furs"; "the little dark marks on his peets are probably his hocks? Err on the side of caution. Don't mess
with them"; the pale pink inside the V of his nose "is fine as long as it doesn't get pulled to his average fur
color. It needs to maintain its' pinkish nose identity".

"Not touched" means kept exactly as in the photo: no light taken out, never whitened, never treated as fur.

| Not his normal fur | How it is found (anchor) | What happens to it |
|---|---|---|
| Eye shine (catchlights), and any reflection or glint | measured catchlight landmarks + the eye ovals; elsewhere, spots far brighter than the light there can make his fur | not touched |
| His eyes, the eye surface, lashes | fitted eye ovals, grown by a margin | not touched |
| His dark eye rings | the precision-protocol rule: every pixel darker than 130 joined to the eye's dark core, plus a margin | not touched (the fur around them IS fur) |
| Nose, nostrils | nose and nostril landmarks, plus pink near them | not touched |
| Mouth: its inside, the dark line of his lips, philtrum | lip and mouth corner and philtrum landmarks | not touched (the fur around it IS fur) |
| Ear insides (pink skin, thin fur) | the ear parts, plus pink near the ears (none shows from the front; 03 and 07 show them from the side) | not touched (the furry parts of his ears ARE fur) |
| His ears' fur (owner, 2026-12-10: "the ear fur should be answered differently") | his ears' fur outside the skin and marking, up to a line at each ear's base (`tools/ear_lines.py`: drawn by looking 2026-12-12, passed by the owner except 07's lobe and 05's middle, fixed 2026-12-13; the fix's recommendations stand, owner 2026-12-13: "we've beaten around the bush enough"; sheets `docs/images/review/2026-12-12_ear_bases_*.png`, `2026-12-13_ear_bases_fixed*.png`). Its own element, `EAR_FUR` in `tools/light.py`, 2026-12-13 | fur: the light is taken out, its own colour kept (like the pink fur around his nose) |
| His ears' darker grey-brown marking ("that little brown spot") | the peets' half-way rule on each ear, outside its skin (none from the front; 03, 07, 04, 06, 05), each zone decided one by one | not touched (owner: "the same reason he has the little eye marks") |
| Dark marks on his peets (probably his hocks) | compact dark spots at least 12 px inside a peet (darker bits at a peet's edge are shade); each edge half way to the fur around it | not touched (owner: "Err on the side of caution. Don't mess with them") |
| Whiskers, eyebrow whiskers, wisps | the traced whiskers and wisps | left out entirely: weight 0, added last, never painted over |
| Background showing at his edge | the outer 4 px of his outline | left out (the pale rim, fixed in the edge step) |
| His body's own shading: the neck seam, creases, folds | measured, following the actual colour: the dark valley across the approved head line and fold line, edges at half its depth, kept where deeper than plain fur gives by chance | part of him: kept in his true colour, never taken out as light |
| The pink fur around his nose (inside the V and around it) | pinker than his head fur ever is away from his nose (a* above its 99.9th percentile, 4.8), joined to his nose | fur: the light is taken out, but its pink is his: never pulled toward his white, never blended, never smoothed into the fur around it |

**His peets are fur,** treated like his coat, except the dark marks on them (above: not touched). They sit mostly under him, in his own shade and near the floor's
bounce, so they are not used to fit the light, but they get their true colour like the rest of his coat.

**Colour tests, on top of the named parts:**
- **Way too dark:** darker than the light reaching that spot can explain for his fur.
  - Shadowed fur is still fur. The test compares against the light there, not a fixed darkness.
  - Deep creases too dark to read are left out of the fitting, but still get their true colour.
- **Pink:**
  - It only counts near his nose, mouth and ears.
  - Elsewhere, warm light makes fur look pinkish; the old pink-nose filter once dropped his warm-lit right side
    (DECISIONS, "The light in the anchor photo"). Warm-lit fur stays fur.
- **Otherwise weird:** far from every colour his fur shows anywhere.
  - His fur's normal range is measured first, including its greys and lavender, so lavender is never thrown out as
    weird.
  - What falls outside it is flagged and shown, not silently dropped.

**More edge cases:**
- **Fur sheen** (whiter streaks where light glints off hairs): it doesn't set his white (dropped by the trim). It
  stays in the true colour as a known limit, because fur sheen is not modelled.
- **Blur or compression smudges at feature edges:** the margins around named parts cover them.
- **Ears and peets sticking out:** their fur gets its true colour, but it is not used to fit the light. Their
  shape is less certain.
- **Case by case** (owner: "this entire thing needs to operate on an entirely case by case basis"): every rule
  above is a first sort. Each section of him is then examined (L0) and anything unusual is decided on its own and
  shown to the owner.
- **The other photos have no landmarks:** each is done case by case. Search boxes (and, for a mouth, a philtrum
  bottom and lip corners) are chosen by looking at full-resolution crops; the anchor's measured rules decide inside
  them (`PHOTO_FEATURES` in `tools/light.py`). Their fur maps are shown too. A box must never decide where a part
  ends (lesson 46): every run does the rules again with each box 40 px bigger and records what carries on past each
  edge; his eyes, ears and peets must show none unless named for the owner (`BOX_CUTS_NAMED`); his nose and
  mouth are stopped by their boxes on purpose, as the anchor's nose is by its circle.
- **Sensitive Bnuy Areas** (owner, 2026-12-09; METHOD §3): in his eyes, ears and peets every spot is catalogued and
  decided one by one, with its reason, and shown on a review sheet; rules only find the candidates. His ears' brown
  is a marking (not touched); his peets' marks, toes and nails are never smoothed; a dark spot at his outline is
  checked for being the background showing through his fur.
- **His ears** (the ears' pass, 2026-12-10): his ear skin's edge is half way to the ear fur in a ring around it
  (never the box: lesson 50); the paler pink at its soft edge (his skin seen through the wispy hairs) is found too;
  his ears' darker grey-brown zones are found by the peets' half-way rule outside the skin (`EAR_MARK`, not
  touched). Each piece and zone is decided in `tools/light_spots.py`; where his outline lets the background show
  between his hair tips, it is left out like his edge.
- **Never used for any of this:** the expression edits (only real photos measure him).
- **Clipped pixels:** none now (checked), but any pure-white or pure-black pixel would be left out of fitting.

## Steps

### L0. His flat maps, one per photo, and his elements, for the owner (before any light is fitted)
Owner: "decompress his model from being 3D, into being a flat texture map"; "cutting him up into sections, and
manually examining each section both locally and in context with the rest of his little round body". Then, seeing a
map built from the combined model (2026-12-08): "I'd rather you just did it for each image at a time" (DECISIONS,
lesson 42).
- **One flat map per photo:** each real photo's own pixels, unwrapped like a map of the world, nothing merged.
  - All on the same grid (0.125 deg cells from his box centre), so the maps can be laid side by side.
  - Around him goes across: his face in the middle, his back split at the left and right edges. Up and down goes
    up and down: his top along the top edge, his underside along the bottom edge.
  - Each photo's own rigid placement (the anchor's approved one; the others fitted to his box plus their stage A
    move). Not conformed, not filled from another photo: a cell this photo doesn't see stays empty (grey checks).
  - Per cell: the photo pixel it shows (the outermost point that way), its element, and how head-on the photo saw
    it (edge-on cells are stretched and are shown red).
  - His top and underneath as round maps (equal-area, unstretched), drawn from the photo's own points, for each
    photo that sees at least a quarter of that cap.
  - After L3 each photo's map holds that photo's true colour (albedo); they are compared where they overlap. How
    one texture for an engine is made from them is decided with the owner later.
- **His elements on the anchor:** fur, not touched (eyes, eye shine, eye rings and lashes, nose, mouth, ear
  insides), his form, whiskers and wisps, edge, and flags (darker, brighter or more colourful than the fur around).
  - His mouth: its dark core joined to the philtrum; its edge half way between that core and the fur around it.
  - His form (the neck seam): measured, not assumed (lesson 43): the dark valley across each approved line, its
    edges at half its depth, kept where deeper than 95% of the valleys plain fur gives by chance.
  - The other photos, each its own element map (`docs/images/light/l0_features_<photo>.png`, outlines at full
    resolution): the anchor's rules inside places chosen by looking. Differences, because they have no approved
    outlines: eye with its shine, eye ring and lashes are one not-touched element (darkness alone does not split
    them: tested on the anchor, overlap 0.3-0.8; nor his glints from pale gaps between his lashes); a mouth is joined along the philtrum and each lip
    line; ear skin is a pink core (a* over 10, which no ear showing no skin reaches) with its edge half way to the
    ear fur and the brighter hairs over it left as fur; peet marks are found inside each peet's box; the pink nose fur
    threshold is each photo's own (its light and camera). Whiskers in the other photos show as flags (only the
    anchor's are traced).
- **Sections:** each photo's sheet shows the photo (in context) beside its own map (close up, at full size). The
  anchor's sections are its approved parts.
- **Pixel grid views:** his eyes and eye rings, nose and mouth, one square per pixel (precision protocol §5).
- **His white:** the measured colour, its swatch, and the fur it was taken from.
  - "Most directly lit" read the owner's way: the parts that look the most directly lit, i.e. his brightest fur
    over about 0.5 cm (single hairs averaged out), the brightest 5%; then the mean in linear light between the
    10% and 90% by lightness. Measured again in L2 with the fitted light.
  - The same measurement in every other photo, to show how each photo's light and camera shift it.
- **Then stop:** wait for the owner's OK before L1.

### L1. His shape, for light only
- **Surface directions:** from each photo's own surface, smoothed over about 1 cm (fur is noisy; light varies
  smoothly). That is wider than his creases (the seam under his mouth is about 7.5 mm across), so their darkness
  stays his and is never read as light.
- **Each photo's own surface:** used for its own pixels (where they sit after its placement and stage A move).
  Not the combined model with its holes filled (withdrawn 2026-12-08 with lesson 42: it carries the combined
  model's holes and seams). Where a photo saw him edge-on (stretched cells), its surface directions are least sure,
  so those pixels count less in the fit.
  - *Done 2026-12-13 (first pass):* smoothed with a 0.5 cm Gaussian (about 1 cm across); seen more than 80 deg
    edge-on is left out. Counting the rest less by how head-on they are was tested on the anchor: the light moved
    1-2 deg and the error did not change, so they are not weighted.

### L2. Each photo's light, fitted on his white fur only
- **Pixels used:** his white fur only. Left out:
  - everything not touched (eye rings, eyes, eye shine, nose, mouth, ear insides, his peets' dark marks), his
    body's own shading, and the pink fur around his nose (it is not his white);
  - his peets (fur, but in his shade and near the floor's bounce);
  - anything sticking out of his outline;
  - the outer 4 px (part background);
  - anything seen more than 80 deg edge-on.
- **His fur colour:** while the light is fitted, his normal fur is taken as one colour, his measured white
  (see "His true white"). This is only for finding the light. His layers come back in L3.
- **The fit:** robust, so stray hairs and the odd mark that got through cannot pull it.
- **Overfitting test:**
  - The light is fitted on half of his fur (2 cm patches in a checkerboard) and tested on the other half.
  - If the tested half is clearly worse than the fitted half, the light is copying noise: stop and report.
- **Cross-check, the anchor's main light:** it should come out near the earlier measurement (about 33 deg from
  straight up toward his right). If not, find out why before going on.
  - *Result 2026-12-13:* the light as a whole (main and fills together, measured as one direction, as the earlier
    measurement did) is 31.7 deg from straight up toward his right: it agrees. The main light alone is 75 deg,
    because the fill from above takes the "from above" part (DECISIONS, lesson 53). Seen from the side, the light
    as a whole comes 32 deg from behind him (not measured before).

### L1-L2 status (2026-12-13, first pass, not yet verified by the owner)
- `tools/light_fit.py`, results in `data/scene/light/l2.json`, pictures `docs/images/light/l2_light_test_anchor*.png`.
- All ten photos fitted (anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05); no overfitting stop (tested half at most 1.20x
  the fitted half's error, 09 and 10; limit 1.25).
- **The light test on the anchor:** his light and shade explained 0.872 pixel by pixel, 0.926 over half a cm;
  colour difference median 4.6, p95 11.2.
- **Stopped here** ("the light test leaves big patches that no plausible light explains"):
  - The broad patches left over are about 5-6 L*: the top of his head and forehead, the photo brighter; his cheeks,
    the photo darker; his left side by the neck seam, the photo brighter; his lower chest between his peets, the
    photo darker; his right peet, the photo brighter.
  - The most general distant light (27 numbers instead of 12) leaves the same patches at the same size
    (`python tools/light_fit.py distant`), so they are not the 12-number light's fault.
  - Their cause is one of the light's effects that depend on where a spot is, not on which way it faces, or his
    shape, or his colour. Not yet told apart.
  - **The owner's answer (2026-12-13):** the darker fur low on his chest is the navy blanket he stands on
    (environment: into the light). And the goal restated: the true colour keeps every hair; only the environment
    comes out, gently (DECISIONS, "The Fullbright Bnuy keeps every hair").
- **First look at his true colour** (`python tools/light_fit.py fullbright`, `docs/images/light/l3_first_look_anchor*.png`):
  the photo divided by the fitted light, every hair kept; relit, 637,497 of 637,497 pixels identical to the photo.
  What still shows, at full resolution:
  - the middle of his lower chest stays a little grey-blue (some of the navy left in);
  - under his chin and on his peets it comes out too warm and bright (the light there too dark: the crease below his
    chin in the surface, and his peets near the blanket);
  - what is kept exactly as the photo still carries the photo's light, so against his brightened fur it looks darker:
    his mouth, eye rings, peet marks, whiskers and wisps, and the 4 px edge (a grey rim). For the owner, later.
- **Next (owner, 2026-12-13: "Pin that navy step somewhere. First comes fixing the Fullbright bnuy"):** fix the true
  colour first (areas that look weird, jagged or unaffected; his unnatural luminous brightness), without changing
  that he relights pixel-identical. The navy step is pinned below.
- **The Fullbright Bnuy fixed, first pass (2026-12-13; `python tools/light_fit.py fullbright`,
  `data/scene/light/l3_first_look.json`, `docs/images/light/l3_first_look_anchor*.png`):**
  - **One smooth light over all of him:** the fitted light read off his fur's surface directions only, carried over
    everything else (holes in his surface, his form, his ears, and every part that is not fur), then smoothed over 1
    cm. No edge can appear in his true colour that the photo does not have.
  - **The same light out of every pixel of him** (owner: "Yes, all of them"): nothing is left looking unaffected.
  - **His white: his head's fur as it looks** (owner: "how he really looks, minus the shadow"): sRGB [179,175,178].
  - **No blanket correction** (lesson 55): only the light's shadow comes out; his broad colour stays.
  - Anchor: relit, 637,497 of 637,497 pixels identical; none of his fur past full white. His colour's variety
    (check 8), photo -> true colour: a* layers 0.78 -> 0.82, b* 6.0 -> 3.7, single hairs kept (L* 2.4 -> 2.8); L*
    layers 13.4 -> 4.5 (the shadow out).
  - Still showing: some of the navy's lavender-blue on his lower chest (the pinned step); a faint warm spot by the fold
    on his left side; his right side 1-3 L* darker than his left (the light model takes out a little more than the
    lamp gave).

- **The Fullbright Bnuy, second pass (2026-12-14; owner: "Remove the lavender without making him any flatter. Try
  to re add detail that was smoothed out"; `python tools/light_fit.py fullbright`, `data/scene/light/l3_first_look.json`,
  `docs/images/light/l3_first_look_anchor*.png`, before/after `l3_before_after_anchor.png`):**
  - **His white's hue from every photo** (above): his whole coat no longer carries the anchor's cool light.
  - **The blanket's blue out:** read off his white fur over 2 cm, along the blanket's colour only, counted from his
    up-facing fur; only bluer comes out (54% of his white fur has some taken out; at most B/R 1.145). Any warmer
    leftover stays his for L3. The navy's darkening stays pinned.
  - **The light's brightness over 2 cm** (was 1 cm), its colour over 1 cm: finer shade is his fur's own layers.
  - Anchor: relit, 637,497 of 637,497 pixels identical. Photo -> true colour b*: forehead +1.0 -> +3.3, muzzle -5.1
    -> +1.0, cheeks -3.6 -> +0.3, middle of chest -12.6 -> 0.0; peets -0.8 -> +9.1 (cream, kept); ears' fur +5.2 ->
    +4.8. L* at 1-3 cm 3.43 -> 2.50 (2.27 before), finer bands kept, a* layers 0.78 -> 0.77.
  - Still showing: his left side comes out beige (b* 6.0 against 3.3 on his forehead): a warm leftover of the light
    model, left for L3's rule across photos; his lower chest darker (the pinned step); 35,613 px far brighter than
    his white (30,253 before), 40 px past full white; the pink by his nose 0.19 a* nearer his white (check 7).

- **The Fullbright Bnuy, third pass (2026-12-14; owner: "Fix his white, make it more detailed, and fix the weird
  artifacts of the original lighting in the form of how his color changes a lot"; same command and files):**
  - **His white:** his forehead as the photo shows it (above).
  - **His colour evened over 1 cm, all of him at once** (`colour_evened`, replaces the blanket read): one field, so
    no seam where his parts meet. Evening each part on its own put b* jumps of up to 9.5 on the peet line; not used.
  - **The light's brightness over 3 cm** (was 2 cm): more of his detail.
  - **No glow brighter than his white** (`brighter_than_his_white`): over 0.5 cm, nothing of his white fur is brighter
    than his forehead at its brightest. Only his right peet and the fur just above it (9,004 px, at most 1.48x).
  - Anchor: relit, 637,497 of 637,497 pixels identical; past full white 0; 4,137 px of single hairs more than 7 L*
    above his white. Photo -> true colour b*: forehead +1.0 -> +1.2, muzzle -5.1 -> +1.4, cheeks -3.6 -> +0.3, middle
    of chest -12.6 -> +0.3, his left side -2.5 -> +1.1, peets -0.8 -> +2.7, ears' fur +5.2 -> +1.7. L* at 1-3 cm 3.43
    -> 2.81 (2.50 before); finer L* bands kept.
  - Not met, for the owner:
    - check 8: his colour at 3-10 mm is below the photo's (a* 0.17 vs 0.22, b* 0.60 vs 0.89), and colour layers
      measure like lesson 55's (a* 0.21, b* 0.88);
    - check 7: the pink by his nose is 3.03 a* above his white, against 4.41 in the photo. Against the fur right
      around it, it is exact (+2.80 vs +2.81).
  - Still showing: his lower chest darker under his chin (his own shade and the pinned step's darkening).
  - **Owner, 2026-12-14: "I like it. No notes."**

- **The Fullbright Bnuy, fourth pass (2026-12-15; owner: "accounting for the light would be a purely subtractive
  thing- figure out how the light affects the color, where it affects it, and subtract it, leaving the true color";
  same command and files, plus `docs/images/light/l3_fourth_pass_compare.png` and
  `l3_fourth_pass_lighter_darker.png`):**
  - **Only the fitted light comes out:** the 12 numbers on his shape, brightness over 3 cm, colour over 1 cm. The
    evening, the glow cap and the blanket read are gone (lesson 58). That light is exactly what `relight` carries for
    the photo's 12 numbers.
  - **His brightness:** the photo's (above); his forehead's shown beside it for the owner.
  - Anchor: relit, 637,497 of 637,497 pixels identical; 300,524 px lighter and 317,910 darker than the photo (at his
    forehead's brightness: 528,399 lighter, 82,798 darker); past full white 0.
  - His own colours back: his right peet L* 69.4 b* +8.5, his left peet 52.3, +3.4, the rest of his white fur 62.8,
    -0.2 (third pass: peets 82.3, +2.8 and 63.5, +2.6 against the rest 75.6, +0.9). Colour layers a* 0.71, b* 3.27
    (photo 0.78, 6.01; third pass 0.21, 0.88).
  - His marks (L*, photo -> now): eyes 14.0 -> 10.2, eye rings 43.7 -> 36.5, nose 30.1 -> 29.5, mouth 16.8 -> 18.6,
    pink fur by his nose 53.4 -> 52.9, peet marks 29.9 -> 37.1. Their violet is weaker (nose b* -7.5 -> -3.6,
    mouth -7.8 -> -1.8, pink fur -11.8 -> -3.4): the fitted light's navy fill from below. Undecided (below).
  - Still in his true colour: blue low on his chest (middle of chest b* -4.2) and a lavender tint on his lower face
    (muzzle -3.5), the part of the navy's blue a light from far away cannot give, or his own lavender; his left peet
    darker than his right.
  - **Owner, 2026-12-15: "It looks good, just, not enough. Do whatever you did but more."**

- **The Fullbright Bnuy, fifth pass (2026-12-15; owner: "not enough... more"; same command and files, plus
  `docs/images/light/l3_fifth_pass_compare.png` and `l3_fifth_pass_lighter_darker.png`, whose third panel is the
  change from the fourth pass):**
  - **The light follows his shape at 2 cm** (DECISIONS, "More: the light follows his shape"): his surface smoothed
    over 2 cm for the light's directions (`shape_normals`, `SHAPE_CM`), then its brightness and colour carried over 2
    cm (`BRIGHT_CM`, `COLOUR_CM`), instead of a blur across the picture. Still only the fitted 12-number light; relit,
    637,497 of 637,497 pixels identical; past full white 0.
  - More of the light out: his broadest lightness spread 2.90 -> 2.16 L* (photo 10.71); chest top and middle L* 51.4,
    55.1 -> 53.2, 57.3 (forehead 66.2, the rest of his fur 62.3). Light left in (`photo_light_left_in`, correlation
    with the photo's light): 1-3 cm 0.42, broader 0.85 (fourth pass: 0.57, 0.92).
  - More of him kept: colour layers b* 3.27 -> 3.80 (photo 6.01), 1-3 cm b* 1.75 -> 2.02 (photo 2.56). His marks'
    violet and colour (b*, chroma; photo -> fourth -> fifth): mouth -7.8, 9.4 -> -1.8, 4.4 -> -4.6, 6.4; pink fur by
    his nose -11.8, 13.4 -> -3.4, 6.7 -> -5.9, 8.0; nose -7.5, 14.8 -> -3.6, 12.0 -> -4.2, 12.6. Pink of his nose
    against the fur around it 2.64 -> 2.75 (photo 2.81).
  - Peets: right L* 70.3, b* +10.6; left 53.4, +4.5; the rest 62.3, 0.0. Eyes 10.0, rings 36.0, peet marks 37.7.
  - Costs: his mouth 18.6 -> 20.1 L* (photo 16.8; against the fur around it -8.0, photo -6.9). The top of his chest
    bluer (b* -1.2 -> -4.9): the navy's blue the fitted light does not hold, for the pinned step.
  - A small step: fourth -> fifth median 1.4 Delta E, 26% of him more than 2, 0.5% more than 5. Mostly just under his
    mouth and on his chin (lighter) and his upper head (a little darker). His neck seam's shade is kept (14 L* below
    the chin fur above it; photo 15).
  - Why no further: DECISIONS. Finer takes his mouth's own shade out; broader puts the light back in.
  - **Owner, 2026-12-15: "okay, I like this ... Way to go, I love it"**, with his forehead's brightness from now on
    (above, "His white for the true colour"). Of the relight: "I especially love the soft, cool daylight. That
    literally looks like the original photo, just without him being on the lavender blanket."

## The navy blanket step (owner, 2026-12-13, pinned; started 2026-12-15)
- **Its colour is pinned again too** (2026-12-15). The third pass's evening took the navy's blue out by reading his
  colour; that is gone (lesson 58). Now only the fitted light's navy fill from below comes out. The rest of the blue
  on his chest and lower face, and the violet it may take from his nose, mouth and the pink fur by his nose, waits
  for this step. Its darkening was pinned already.
- The navy blanket as what it is: a large dark-blue surface under him. Its glow on each spot depends on how much of
  the blanket that spot faces and how close it is, not one fill "from below", the same at every height.
- Why: the darker, bluer fur low on his chest and around his peets is the blanket he stands on (owner, 2026-12-13),
  so it belongs in the light, never in his texture. The relight test (L5b, 2026-12-14) shows it: lit from below or
  from the front, his chest stays darker than his white, and photo 10 says it is not.
- Then the true colour and the light test again.
- **Done, first pass (2026-12-15): the blanket's surface measured, and its light tested** (`tools/blanket.py`;
  DECISIONS, "The navy blanket he stands on" and "The navy blanket's glow cannot be ..."). The owner: "you send out
  rays to the blanket, and you meticulously recreate the surface the little bun is standing on".
  - **Its surface:** MoGe-2 on the photo the anchor was cut from, placed like his surface. 758 half-cm cells
    measured, the rest inferred and marked (`data/scene/blanket_surface.json`). He sits in a shallow dip; it rises
    behind him on both sides.
  - **Its light on him:** from each spot of him, 64 rays cosine-weighted over what it faces, each landing on the
    measured surface and glowing by the blanket's brightness there in the photo. His own body is never in the way
    (2026-12-08).
  - **Result: the blanket is nearly black,** reflecting 1-2%. Its glow is about a ninth of the light "from below"
    the photo's fit wants: his fur would have to reflect 8.9 times more than white fur can. With it, the middle of
    his chest is left darker (-0.118 log against -0.079) and bluer (b* -5.5 against -3.0). So the darker, bluer
    lower chest is not the blanket's light. Asked the owner (their 2026-12-13 answer said it is the blanket). His
    true colour is unchanged.
  - **His world:** him on the measured blanket under the photo's light and five others
    (`docs/images/world/world_sheet.png`). Its shape by height: `docs/images/world/blanket_surface.png`. In the
    room viewer: the measured surface, pale where inferred.
  - **Next, if the owner agrees:** test a low, soft light from his front (a window) in place of the fill from below.
    The 12 numbers can only call such a light "below".

## Pinned: the room's light, after he himself is done (owner, 2026-12-15; corrected the same day)
- The owner: "begin the other angles. We can finish the lighting once he himself is done ... Pin it and we can
  come back to the possibility of windows and some such." Then, of my reading of it: "I thought we would be doing
  the Fullbright Bnuy to the other parts?"
- **Corrected (lesson 59):** I read "the other angles" as the 3D build's open fixes and pinned the other photos'
  Fullbright Bnuy with the room's light. The owner meant the Fullbright Bnuy for every other photo now (L3 from each
  photo, his true colour); only the room's light waits. **Now:** L3 from the other photos, then the across-photos
  test of what is his and what is light (his right peet's brightness, the lavender on his lower face, the violet by
  his nose), then L4 onward.
- What waits here (the room's light):
  1. **The light from below.** The measured blanket's glow is about a ninth of it (above). Try a low, soft light
     from his front (a window, "and some such") in place of the fill from below, then the darker, bluer lower chest
     again. The owner's 2026-12-13 answer (it is the blanket) and the measurement disagree: theirs to settle.
  2. **The rise under the owner's hand** in the blanket's surface: the blanket bunched up, or something else?
- The approved Fullbright Bnuy (fifth pass, his forehead's brightness) is the reference the other photos' true
  colours are matched to.

### L3. His true colour from each photo
- **True colour = the photo ÷ that photo's light,** pixel by pixel.
- **His fine detail goes into the true colour:** each hair's own shade, every pixel of his marks. That is his
  texture, not light.
- **The broad leftover:** what the light model does not explain, at the scale of a centimetre or more. It is
  decided by where it appears:
  - **In the same place on his body in two or more photos:** it belongs to him (his true colour). Example: a
    slightly creamier patch.
  - **In one photo only:** it belongs to that photo's light (a reflection, a lamp the model does not have). It goes
    into that photo's light as a smooth correction, and its size is reported: it is exactly how wrong that light
    model is.
  - **Where only the master sees him:** shown to the owner, not decided silently.

### L4. One true colour for the model
- The master-per-point rule picks which photo's true colour each part of him takes, as now.
- Stage B's colour blend works on true colours, so it no longer fights the light.
- Stage B never blends his protected parts: everything not touched, and the pink fur around his nose. They keep
  their own photo's true colour (owner: the pink "needs to maintain its' pinkish nose identity").
- The current pipeline order becomes:
  - placement
  - stage A (shape only)
  - **the light (L1-L3)**
  - conforming
  - stage B
  - checks.

### L5. Checks (numbers reported; the owner judges)
1. **Light test (the owner's direct point of reference):**
   - His white fur is drawn in ONE true colour everywhere; his marks, eyes, nose, ear insides and peets keep their
     own.
   - It is lit by the anchor's light alone, with no correction and no fine detail, and seen from the anchor's
     camera.
   - It is compared with the PNG. What is left over is how wrong the light is, shown as a map on the photo:
     brighter than the photo in red, darker in blue. Reported as how much of his fur's light and shade the light
     explains, and the median and worst colour difference.
2. **Held-back test:** 08 and 17's true colours, lit by the anchor's light and seen from the anchor's camera, against
   the PNG where they see the same fur. Nothing is taken from the master's own pixels, so this tests both the
   anchor's light and theirs.
3. **Master exact check:** true colour × the anchor's light from the anchor's camera = the PNG. Expected 637,497 of
   637,497 pixels identical (8-bit, after the sRGB round trip).
4. **Fur is even:** the spread of his white fur's true colour in each photo, against the raw photo. It should shrink
   a lot.
5. **The belly-up photo:** the brightness step where 10 meets its neighbours, raw against true colour. The owner's
   bright belly should be gone.
6. **Same spot, two photos:** colour difference across every seam, raw against true colour.
7. **Identity (precision protocol):**
   - The parts not touched (eye rings, eyes, eye shine, nose, mouth, ear insides) are never recoloured, measured as
     fur or blended. In the true colour they are the photo divided by the same smooth light as the fur around them
     (owner, 2026-12-13: "Yes, all of them"; it was "exactly the photo in the albedo too"), so their look against
     that fur is the photo's, and under the anchor's light they are pixel-identical (part of check 3).
   - Pixel-grid views of his eyes and marks, in true colour and under the anchor's light, are shown to the owner.
   - Eye shine and other shine spots are unchanged in the true colour too, never tinted.
   - His peets' dark marks are exactly the photo too, and shown to the owner close up.
   - The pink fur around his nose stays pink: in its true colour, its pinkness above his white's (a*) is at least
     what the photo shows. It never moves toward his white.
8. **His layers survive:** the variety of his fur's colour (its greys and lavender) is measured before and after
   taking the light out. A one-colour coat is a failure. Measured size by size (`by_size`, 2026-12-14): finer than
   1 mm, 1-3 mm, 3-10 mm, 1-3 cm, broader than 3 cm, for L*, a*, b*. Every band finer than 1 cm stays at least the
   photo's; broader bands lose the light's shade and the blanket's blue, by design.

### L5b. Albedo tests (owner: "I think doing an albedo test could also help a lot")
- **Albedo = his true colour.** The model is drawn three ways:
  - albedo only (the Fullbright Bnuy);
  - albedo under one plain, even white light from all around;
  - albedo under the anchor's light.
- **The even-light test:** under an even light he should look evenly coloured all over. Any bright spot or shadow
  that is still there was left in the albedo by mistake. Exceptions: his own form (the neck seam, creases) and his
  real colour layers.
- **Agreement:** where two photos see the same spot, their albedos should agree (L5 check 6).
- **Relight test** (owner, 2026-12-14: "make sure that he looks sensical and normal from all lighting conditions";
  `python tools/light_fit.py relight`, `data/scene/light/l5b_relight.json`, `docs/images/light/l5b_relight_*.png`).
  First pass, anchor:
  - **Method:** his true colour lit by the photo's own light, and by 17 others on the anchor's shape: the other
    photos' fitted lights; even light from all around; studio lights from the front, above, each side, behind and
    below; a warm lamp; cool daylight.
    - Each light is carried as the model will carry it (`gentle_light`: brightness over 3 cm, colour over 1 cm),
      then exposed like a camera.
    - Checks per light: fur past full white; his zones' lightness against the light's alone; over 1 cm, how closely
      he follows the light.
  - **The photo's light:** 637,497 of 637,497 pixels identical (by construction).
  - **Other lights:** 16 of 17 sensible (zones follow the light 0.81-0.98); at most 119 px past full white; no glow
    or seam. Under photos 03-06's lights his front is lavender: the room's cool fill, the lamp being behind him.
  - **Not sensible:** lit from below (photo 10's light: 0.12) or from the front, his chest under his chin stays
    darker. It is 14-19 L* below his white in his true colour. Photo 10's own true colour has his chest as white as
    his face, so this is the anchor's light (the pinned navy step, and his head's shade). For the owner (DECISIONS).
  - **The photo's light still in his true colour** (`photo_light_left_in`; correlation with the photo's light
    unsmoothed):
    - broader than 3 cm: 0.92, but small (L* spread 10.7 in the photo, 3.4 in his true colour). It is mostly his
      chest, above;
    - 1-3 cm: 0.57 (photo 0.79). That is his layers and tufts, kept by design (BRIGHT_CM).
  - **Also seen:** his eye shine stays where the photo has it (owner: not to change). A thin pale outline at his
    very edge under some lights: the 4 px rim's background mix, for the edge step.
  - **Second run (2026-12-15, the fourth pass's true colour: only the fitted light out):**
    - The photo's 12 numbers, carried as the model will carry them, relight him to 637,497 of 637,497 pixels
      identical. That is no longer by construction alone: the third pass divided out two corrections no other light
      carried, so its "own light" relight was not the photo.
    - The "light alone" lightness is now measured on its own scale (its brightest on his fur is full white). The
      first run's measure could clip; with the new brightness it clipped every zone under the even light and photo
      10's light, so it read "None".
    - Other lights: 16 of 17 follow the light, 0.82-0.98. Photo 10's light 0.12 (his chest, as before).
    - Past full white (his white fur): none under 12 of the 19 lights (the photo's own included), at most 42 px
      under 3 more. More under 4:
      - his right peet, now his lightest fur (owner: "his peets are lighter"): under the even light 1,261 px, from
        below 2,945;
      - photo 10's light: 2,349;
      - a strong warm lamp clips red on his forehead: 986.
      That is exposure: he is exposed like a camera to the photo's 98th percentile. The third pass's cap held his
      peet down, so the most was 119.
  - **Third run (2026-12-15, the fifth pass's true colour: the light follows his shape at 2 cm):**
    - Relit by the photo's light, and by its 12 numbers as the model carries them: 637,497 of 637,497 identical.
    - Every light follows his shape better (zones, fourth -> fifth): photo 10's 0.12 -> 0.39; from the front 0.84 ->
      0.90; from below 0.82 -> 0.93; from his left 0.88 -> 0.91, his right 0.90 -> 0.92; the rest 0.93-0.99.
      Photo 10's is still low: his chest (the pinned navy step).
    - The photo's light left in his true colour: 1-3 cm 0.57 -> 0.42, broader 0.92 -> 0.85.
    - Past full white (his white fur), the same places as before and somewhat more: his right peet under the even
      light 2,295 and from below 3,694; photo 10's light 3,270; red on his forehead and ears under the warm lamp
      1,781. Exposure, as in the second run: his right peet is his lightest fur.
    - Viewed at full resolution (`l5b_relight_studio.png`, `l5b_relight_crops.png`): no seam, no glow. The 4 px rim's
      pale outline as before (the edge step).

### L6. Pictures (rule 6: full size, crops of ears, peets, sides, eyes)
- **Each photo:** the photo | its light alone (grey) | its true colour.
- **The Fullbright Bnuy:** his true colour, unlit, from all six sides.
- **The model under the anchor's light:** from all six sides, the same light everywhere (no bright belly).
- **The checks:** the light-test map (check 1), the exact master check (check 3), and the held-back test map
  (check 2).

## Stop and report if
- the half of his fur held back from the fit is clearly worse than the fitted half (copying, not light);
- the anchor's light comes out far from the earlier measurement and the reason is not clear;
- any identity pixel changes under the anchor's light, or a fix makes his eyes or marks worse (precision protocol
  §8: undo and stop);
- the light test leaves big patches that no plausible light explains.

## Known limits
- **Fur is not a flat surface:** its sheen, the light glowing through it, and the soft shading inside it are not
  modelled, so a little of that stays in the true colour.
- **His eyes:** the bright spots in them are reflections of the room, not colour. They stay as they are for now
  (the eyes get their own care later) and are flagged.
- **The outer 4 px of the master are part background white:** their true colour will be off. This is the pale rim
  from Session 7; it is fixed in the later edge step, and those pixels are left out of all fitting.
- **The shape has holes** (1.76% of his surface): shading near them comes from the smoothly filled shape (inferred).
- **This does not fix** the holes, the pale rim or the stretched sides. Those come next, on the consistent texture.

## Brought back later: his finer details
Deferred on purpose (owner, 2026-12-08: "write in those three exceptions ... so we can bring them back later once
we move on to his finer details"):
1. **The sheen and glow of his fur:** fur catches the light and lets some through. The light model treats his coat
   as matte, so a little of that stays in his true colour for now.
2. **The shine in his eyes:** kept exactly as in the photo now. A real eye reflects the room, so its shine should
   move with the light and the view. It comes back with his eyes.
3. **The master's pale rim:** its outermost pixels are part fur, part white background. They are left out of
   fitting the light until the edge step separates the two. (Since 2026-12-13 the same smooth light comes out of
   them in the true colour, like every part of him, owner: "Yes, all of them"; their background mix stays for the
   edge step.)

## Owner decisions
1. **How white is "true white":** decided (owner, 2026-12-08): measured from his most directly lit normal fur,
   off-white with his greys and lavender. See "His true white".
2. **Broad leftovers that only the master sees:** agreed (owner, 2026-12-08): shown to the owner one by one,
   defaulting to the light, so the texture stays clean.
