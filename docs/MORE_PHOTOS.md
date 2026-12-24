# More photos: one Prince, many poses (agreed with the owner, 2026-11-18)

The method for every photo after the anchor (`data/photos/anchor_front.webp`).

## The problem (owner)
"The little guy is pretty fluffy. He moves a lot. He doesn't look the same between photos ... Even him shifting
his weight is enough to cause a difference. Previous Claude had a heart attack dealing with different angles ...
we need to devise a way to make a cohesive model based on his objective biology between shots, not just how he
looks between them ... Keep in mind that each photo will have one master."

And: "I'd rather this remain entirely objective- I don't want any subjective sculpting put into it. That means
seams and other areas not covered well would need to be objectively sorted and covered."

So: **every placement, seam and fill is decided by a fixed rule from measurements**, never by hand; the owner
reviews the results. Photos are compared on what he IS, never on how he LOOKS.

## The photos (2026-11-18)
All in `data/photos/` (`data/photos/index.json`): the anchor, plus 18 photos of him sorted by where the camera
is around HIS body (`by_angle/01_front` ... `11_front_low`, from the old branch, with the owner's labelled
sheet). His underside: `by_angle/10_underneath/10_bottom_up.webp` (belly up, mid-roll). Not for measuring:
`expressions/` (made from the front photo; for his face later).

## 0. THE METHOD NOW (owner, 2026-12-04): rough placement, one master per point, an optimizer for the seams
Replaces precise placement from landmarks (§3-§5 below are kept as history; §1, §2, §6, §7 still hold).
1. **His box:** width 15.5 cm, 16.65 cm to the top of his head (approved); his length from the two side profiles
   (03, 07), each scaled so his height matches.
2. **Each photo's pixel model:** its measured surface (MoGe-2, its own camera; his outermost 4 px left out), turned
   to its labelled angle (front 0, three-quarter 45, side 90, back three-quarter 135, back 180 deg; top and
   underneath 90 deg up / down), scaled and moved to fit his box. No landmarks; his poses are not corrected for.
   **Lined up (owner, 2026-12-16: "Line them up"): built, not applied, back to the owner.** `tools/lineup.py`
   turns and shifts each photo, as one rigid piece with his size kept, until his nose, mouth and eyes (and his ear
   bases, for photos with fewer face marks) land where the front photo puts them. Built on, it left 16% of his
   surface uncovered (10 is mid-roll: lined up by its face, its belly leaves his underside). See DECISIONS, "Line
   them up".
   One photo per angle; the front photos besides the anchor add nothing the anchor does not see.
3. **One master per point** (REPLACED 2026-12-24 by "One photo per part, no ranks", DECISIONS): each spot on him
   belonged only to the highest-ranked photo that sees it (not edge-on);
   rank = how far the photo's angle is from the front; the anchor first; a tie goes to the photo that sees that
   spot more head-on. Output: a map of who owns what, and the gaps.
4. **The optimizer** (deterministic): moves only the lower-ranked side of each seam; the anchor never moves; his
   identity parts move only as a whole; moving far or changing colour costs score (no blurring or erasing his
   markings to win); whiskers and wisps stay out until last. Scored on less seam and more cohesion.

**Built (2026-12-04, first pass, not yet verified):** `tools/pixel_models.py` (steps 1-3 ->
`data/scene/overlay/overlay.json`, `docs/images/overlay/overlay_*.png`) and `tools/seam_optimizer.py` (step 4 ->
`optimized.json`, `optimized_*.png`). Details:
- **His pixels in each photo:** by colour (white fur; his marks and eyes inside him), cut at jumps in measured
  distance. Used for measuring only.
- **Placement:** each photo is turned to its labelled angle, then its extent is fitted to the box's ellipsoid as
  seen from that angle. It is then moved along its line of sight onto the box's near side.
- **One master per point** on a 0.25 deg grid of directions from the box centre.
- **The optimizer:** stage A is one small rigid move plus a white balance per photo, paid for by its size. Stage B
  is a fur-only blend within 13 mm.
- 02 is held out (label conflict).

**The master rule (owner, 2026-12-07; built 2026-12-08, first pass):** "the master is simply *how he looks* from
the front ... from the right angle, it should be indistinguishable whether you are looking at the model or a PNG";
ears and peets "an extension of this rule"; "any anatomy must connect to any other anatomy".
- **The master keeps every pixel of him.** Its outer 4 px stay on their own lines of sight, at the depth of the
  nearest pixel 4 px inside.
  - Its outer 10 px (head, middle, undercarriage) are separated from the cut-out's white (2026-12-15): each carries
    how much of it is him and his hair's own colour. Laid back over the white from its own camera, they are the
    photo exactly; from anywhere else his edge is his fur (DECISIONS, "The master's edge, separated from the
    cut-out's white").
- **A lower photo conforms to every photo ranked above it** (the rank part REPLACED 2026-12-24 by "One photo per
  part, no ranks", DECISIONS; the front photo's check is kept). Seen from that photo's camera, it must stay inside his
  outline (and, for the master, behind his surface, and never behind a pixel that is partly white: it would show
  through). Everything must also be above the floor. Photos of equal rank do not limit each other.
- **How conforming is done:**
  - The limits are traced out from the box centre.
  - A piece of the lower photo within 13 mm past a limit is pulled onto it; further past is left out.
  - After the blend, every final point is tested exactly. A point that fails moves in, up to 2 mm.
- **Nothing floats:** on the grid, and finally in 3D (1 mm voxels): a piece not touching the master's is left out.
- **Check:** a render from the master's exact camera against the PNG, pixel by pixel
  (`optimized.json` `master_check`; `docs/images/overlay/master_check*.png`).

## 1. Three layers of him
| Layer | Between photos | What it is |
|---|---|---|
| **His biology** | fixed | skull and face proportions (eye size and spacing, eye to nose), ear size and shape, peet size, his markings (hotot rings, cream right peet, grey left peet), his overall size |
| **His pose** | a few numbers per photo | head turn / tip / nod on his body; each ear's angle at its base; body lean and weight shift; how upright or loafed; where his peets are |
| **His fur** | per photo, soft | how puffed or pressed down it is: a soft layer over his body |

His outline is NOT biology: it is fur + pose + viewpoint. Comparing outlines is what made other angles look
"wrong" before.

## 2. Home pose = the anchor's pose
No neutral pose is invented. Every other photo is bent back into how he sat in the anchor photo (head tipped
~5 deg, turned 0.5 deg; `docs/SPACE.md`).

## 3. Placing a new photo: rigid parts first
**In a chain** (owner, 2026-12-04): each photo is placed against the already-placed photo it shares the most with,
starting from the anchor (17_from_below_da_boss before the belly-up photo). Below, "the anchor" means that photo.
1. **Head first** (a skull: the most rigid part): the photo's camera from head landmarks it shares with the
   anchor (eyes, nose, ear bases), least squares.
2. **Other rigid-ish parts** (each ear, each peet) from their own landmarks: their pose numbers.
3. **The soft body last**: the gentlest bend (as-rigid-as-possible) that makes the overlaps agree. This absorbs
   weight shifts and fur. Computed, not sculpted.
4. **Scale from biology** (eye spacing, head width), never from the outline; his size stays as approved
   (15.5 cm wide).
Each photo's surface is measured the same way as the anchor's (MoGe-2, its own camera, nothing invented;
`tools/visible_depth.py`).

## 4. Who masters which area: a quality score
Every patch of his surface gets a score for how well each photo sees it: **the size of one of that photo's
pixels on his surface there** (distance from the camera / focal length / cos of the viewing angle: smaller is
better; it grows as the camera moves away and as the surface turns edge-on). A photo's outermost 4 px count as
not seen (measured: their depth blends into the background). **The anchor masters everything it sees**
(outside its outermost 4 px), unless the owner specifies otherwise for an area (owner, 2026-11-19: "The little
front photo is the original. I think it should remain the master unless otherwise specified"; CLAUDE.md rule
4). Every patch it does not see goes to the other photo that scores best. The score map shows where the anchor
sees him nearly edge-on (near its outline), so the owner can see where those areas are. Where
another photo also sees a mastered patch, it is used ONLY to place that photo (camera and pose): it never
changes the master's surface.

## 5. Seams: placed and joined by rule
Neighbouring areas overlap a little (that overlap is how a photo is placed). The seam runs where the two
photos' scores are equal. **No blending band:** the less-sure photo's surface bends, as gently as possible
(as-rigid-as-possible), until it meets the surer one along the seam; the anchor never bends. The bend's size
is reported. (A blend band "no steeper than his surface's own bumps" was tried 2026-11-19 and dropped: the
measured surface is so smooth that it would spread a 1 mm disagreement over about 8 cm.) No hand-drawn bridges.

## 6. Gaps: found by rule, covered by photos
The quality map lists every patch no photo sees well, and where a camera would have to be to see it face-on.
Gaps are covered by photos, never filled by hand. Physical rule in the home pose: nothing of him goes below the
surface he sits on.
**His underside:** owner, 2026-11-18: a belly-up photo exists, taken while he was midway through rolling over
("the only view of him belly up we have"; not posed: "I don't wanna hurt him"; 2026-12-04: no other can be
taken, and none is ever to be asked for: "I also don't wanna make the little guy uncomfortable"). His peets are rigid parts, so
their undersides come over cleanly; his belly is soft and mid-roll, so it takes the biggest bend: its biology
checks and seam agreement are shown to the owner.

## 7. Checks: biology only, with tolerance
The only consistency checked between photos: does his biology come out the same (eye spacing, ear length,
peet size, ...) within a tolerance? Everything else differing is expected (pose, fur) and never an error. A
biology check outside tolerance is shown to the owner; the owner's eye decides. A photo is never "wrong".
**Perspective is part of every tolerance** (owner, 2026-12-04: "it should be accounted for somehow, as to avoid
the problem of this process breaking every time he does a thing"): measured on the three same-moment shots, the
depth model wobbles about 17x more toward the camera than across the picture. So each check's tolerance is twice
its own expected wobble, worked out from which way its distances point in that photo (more toward the camera =
looser). Beyond it is him, not the measuring: a part that moved (his nose sniffing, his eyes turning) or a
mis-found point; it is flagged with the part named and shown to the owner, and nothing stops. Parts that move
(his nose: up to +42% when sniffing with his head lowered) are not fixed checks; they carry their own measured
give.
**Fixed before any new photo is placed** (so no number is tuned to make a result look good, rule 8): the
tolerances, the seam rule, and the quality score's formula.

## 8. Where the numbers come from (2026-11-19)
Owner: "We need to determine how to determine objectivity from a little fluffy creature that moves a lot."
**He sets the yardstick:** photos of him from about the same angle at different moments show how much a
measurement of him changes when only time changes. That measured spread is the tolerance (2 standard
deviations: 95%, the usual convention). `tools/his_variation.py` -> `data/scene/his_variation.json`.
- First try (2026-11-19): his eye spacing (3D) / an eye's size, on the anchor and 6 front photos. With his
  head level (anchor, 01, 18) it agrees within 1.5%, which is encouraging, but it follows his head's nod
  (raised +20%, lowered -33%): an eye's size read flat off the picture changes with the angle the eye is seen
  at. **Not usable.** Next: only 3D distances between rigid points (between his eyes, from his eyes to his
  nose), which do not change when he turns or nods; that needs his nose found objectively in each photo.
- Eye fits that run into the background are rejected (more than 3 px off).
- Second try (2026-11-19): his eye spacing / the distance from his eyes to his nose, both in 3D. The nose was
  found as the pink in a rough box, but the pink runs from his nose down the stem of his upper lip and past the
  box in every photo, so the nose point depended on the box drawn: **not objective, not usable.** With his head
  lowered (13, 14) his nose hides. Rule learned: a finder must give the same answer when its box is grown.
- **Owner, 2026-11-19: the anchor, 01_front and 18_staring_at_boss are one moment** (three shots in quick
  succession). **Corrected 2026-12-15 (owner): 01_front is another moment,** the same stare another time
  (data/photos/index.json); the yardstick is regrouped on the anchor and 18 (DECISIONS, "The yardstick, measured";
  18 asked). Their agreement (1.5% on the first try) is the measuring's own repeatability, not how he varies;
  his variation between moments has to come from photos taken at other moments (owner: use other angles).
- Open: few photos from other moments show both his eyes and his nose (12; 11 with a clean eye fit); a spread
  needs more. Being decided with the owner.
- **Third try (2026-12-03), the method the owner approved:** rigid measures only (his skull does not change), so
  the three same-moment shots (anchor, 01, 18) show the measuring's own wobble, and the tolerance is twice it. Eyes:
  plain ovals; nose: the pinkest spot (box-independent; lands on the anchor's nose landmark). Wobble 4.9% (the
  points themselves: 0.6% flat on the picture; the rest is the depth model): **tolerance 9.7%**. Head raised (12):
  inside (its right eye partly hidden). Head lowered (13, 14): +21% and +42%, far outside; 13's nose point is
  right (the pinkness rule wrongly called it hidden). **Not yet pose-proof**: with his head lowered the measure
  jumps; whether the nose point or the depth model causes it is open.
- **Answered (2026-12-04), perspective:** the depth model wobbles about 17x more toward the camera than across the
  picture (measured on the three same-moment shots). Head raised (11, 12), his eyes-to-nose line points almost at
  the camera, so the expected wobble is wider (7-8%) and both are within it. Head lowered (13, 14), that line runs
  across the picture, so the expected wobble is tight (2.9%) and +21% / +42% is far beyond it: the depth model
  cannot explain it; it is him (owner: "that was definitely him sniffing"). His nose is a moving part, not a fixed
  check (§7).
- **How strongly the anchor is favoured** (the one choice measurement cannot make): owner, 2026-11-19, "it should
  remain the master unless otherwise specified": it masters everything it sees; no factor to tune.

## 9. For each new photo
1. Owner sends it (background removed if it shows the room: the repo is public).
2. Landmarks it shares with the anchor, named the same.
3. Its surface measured (MoGe-2, its own camera).
4. Placed: head, then rigid parts, then body; scale from biology.
5. Its mastered patches brought into the home pose; seams by rule.
6. Shown to the owner: the biology checks, the seam agreement, the remaining gaps.
Steps 2-3 are `tools/photo_measure.py` -> `data/scene/photos/<photo>.json` (his outline for measuring only, by
the anchor's rule; his surface, MoGe-2 in its own camera; the quality map; the landmarks it shares with the
anchor, or why not). Done so far: the belly-up photo (2026-12-04); how to place it is OWNER_QUESTIONS Q48.

## Precedent
Research that builds animals which move between shots keeps one fixed body shape and fits a few pose numbers
and a camera per image or frame: SMAL ("3D Menagerie", CVPR 2017), BANMo (CVPR 2022), RAC (CVPR 2023).

## Pinned: the other photos' cameras are probably too close (found 2026-12-24, in the Bnuy Belly Audit)

- Each photo's camera comes from its depth model's guess of its lens. Every photo but the front one has its camera
  11.5-20.7 cm from his middle (17: 11.5, about 2 cm from his face; 03: 20.7; 10: 18.9); the front photo's (MoGe-2,
  approved) is 33.4 cm. Too close a camera makes the parts nearest it too small, and the far parts too big, once his
  outline is fitted to his box.
- Shown on photo 10 (`tools/belly_audit.py`): its front peets 4.8 cm apart where the front photo's are 5.8; with its
  camera farther away they agree. To check on each photo before trusting its sizes: where each part lands as its
  camera moves back, against the front photo's.

## Pinned: his belly and peets, what is left (owner, 2026-12-24: "Apply tentatively")
Kept for now: trial 4, photo 10 for his belly (`docs/images/review/2026-12-24_belly10_trial_*.png`). All of photo 10
is moved 2.99 cm forward and 1.07 cm toward his right, so its front peets' middles and front ends meet the front
photo's; its peets are made 1.18x bigger where they are (to the front photo's spacing), fading out over 4 cm; other
photos are dropped under its front peets; on his underside (cells more than 30 degrees below level from his middle)
photo 10 is never left out, only laid onto his outline or the floor. The front stays exact (637,497 of 637,497).
**In his model, tentatively** (the build does this by itself: `tools/seam_optimizer.py --reuse-a`). To take it out
again: `python tools/seam_optimizer.py --reuse-a --no-belly-10`. Settings: `tools/peets_part.py` (`FADE_CM`, the
peets' outlines in `belly_audit.PADS`), `BELLY_DY` in `tools/seam_optimizer.py`; the story in DECISIONS
(2026-12-24, the Bnuy Belly Audit).

Left to come back to:
1. **Tentative**: the owner may still change it. What reads his model and was made before (`recolour.py`,
   `most_direct_light.py`, `registration_check.py`, `lineup.py`, the Bnuy Belly Audit's pictures) sees the new belly
   the next time it runs.
2. **Holes beside both back peets**, from underneath: 2.44 cm2 by his right (photo 10's belly there moved forward
   with the move; its stretched right back leg lands there; no other photo sees there) and 3.13 cm2 by his left (no
   photo has anything there; photo 10 all round it). I first called the left one "thin slivers" (DECISIONS,
   lesson 71). What leaves each hole empty: `data/scene/overlay/hole_causes.json`.
3. **Thin slivers along his back peets' inner edges**, and **a small hole at his back end**, from underneath.
4. **Streaks across the back half of each back peet**: photo 10's stretched back legs laid flat onto his outline,
   many points in one place. His back peets' soles are seen by no photo of him sitting (he sits on them).
5. **From his left, a crease near his back**: photo 10 ends there with an edge where 06 takes over, its back leg
   laid flat before it as a smooth patch.
6. **From his left, the fold** in the middle of his underside: photo 10's belly dipping between its front peet and
   its stretched back leg; partly a hole.
7. **From his right, hairline gaps along his side** (as in trial 3).
8. **17's streaks above his front peets**, seen from his right.
9. **Photo 10's chest and chin** go 3 cm past his outline with the move and are left out there (hidden behind the
   front photo): his body in photo 10 was in the right place, only his front peets (legs folded back, belly up) and
   his head (tipped back) were not. If the move is ever made a pose of his front legs instead, this is why.

## Pinned: his ears, what is left (owner, 2026-12-23: "ok. this is decent enough for now. Put them in the model, tentatively. Pin any remaining problems somewhere")
Kept for now: the combined version (`docs/images/review/2026-12-23_ear_combined.png`). His ears are made from the
fewest photos (the front photo, 03 for his right ear, 07 for his left). 03's and 07's ears are placed by his face, and
03's is lowered to the front photo's ear top. The front photo's ear is curved where it stands free and flat where it
meets his head. The front stays exact (637,497 of 637,497). **In his model, tentatively** (`ear_depth.npz`
"applied" 1; the build takes his ears this way by itself while it is applied). To take them out again:
`python tools/ear_depth.py` (without `--apply`), then `python tools/seam_optimizer.py --reuse-a`.
Settings in `tools/ear_depth.py`; the story in DECISIONS (2026-12-23, his ears).

Left to come back to:
1. **Tentative**: the owner may still change his ears. What reads his model and was made before (the shared colour,
   `recolour.py`; the most directly lit map, `most_direct_light.py`; the checks `registration_check.py` and
   `lineup.py`) sees the new ears the next time it runs; none of those is in his model yet. Tools that load the front
   photo's depth (`pixel_models.load("anchor")`) now get the ears' new depth; his box does not (it keeps the
   approved depth).
2. **Notches at the back of each ear's base**, seen from the sides: small gaps between 03's and 07's ear bases and
   his head. Not looked into yet; likely the same as the holes (3D build fix 2).
3. **A thin line down his right ear, seen from behind**: 03's ear is a flat sheet there, seen edge-on. No photo kept
   for his ears sees their backs. Curving 03's and 07's ears tore them from the sides and showed the pink inside
   from behind (tried, undone: `SHELL_SIDE`).
4. **From the top, a pale area at each ear's base**, with some straight edge left where the ear meets his head. The
   curve stops there, because curving it carved his head. It is the front photo's ear seen from above (a leaning ear
   shows from above), but a real ear's base would be rounder.
5. **From his left, a thin dark streak** at the base of his far (right) ear.
6. **Photo 10's small cream patches** beside his ears, seen from the top.
7. **Holes between his ears and his forehead**, seen from the top: there before this work (3D build fix 2, holes).
Also open in the 3D build: fix 2 (holes), one shared colour for him from every photo, the line-up by his face (built,
not applied), and the gentle body bend (built, not applied).
