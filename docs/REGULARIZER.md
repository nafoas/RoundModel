# The Bnuy Anatomy Regularizer (owner, 2026-12-24): plan approved; step 0 in his model tentatively; step 0b started

The owner's name for this phase. It replaces the old rule for which photo makes which part of him, joins the photos
with lined-up gradual blends, and fills his holes. Owner decisions and the measurements behind them: DECISIONS,
"Which photo makes which part of him: consistency first". Status: agreed with the owner; suggestions below waiting for
the owner's review; nothing built.

**Owner's review (2026-12-24):** "add step zero, you need to fix that so he has an actual pixel resolution. Aim for
the pixel resolution of the Anchor Bnuy Front Angle. It needs to have a homogenous definition. I like the other
suggestions". Suggestion 12: the owner asked for it tightened ("specify it is implied to only be used in this specific step,
and if you find yourself doing it in any other step, to always ask first without exceptions. I wouldn't want you
just doing this all the time"), then: "add everything you said you'd add". Added to CLAUDE.md (rule 1's second
exception, "One pixel definition", the current plan pointing here).

## The owner's rules (in their words where possible)

1. **The front stays 1:1.** "There is no leeway, though; 1:1 pixel perfect or it isn't allowed, because the front is
   the anchor." But "multiple inputs can lead to the same output": the front may be arranged differently in 3D as
   long as it adds back up exactly. "Don't go overboard or take this as a blank cheque." Things blend *into* the
   front, never the other way round.
2. **Consistency, not closeness to the master.** "Photo 10 (belly) is obviously the main authority for his little
   belly. Only photo 10 should go into it. Same for each photo and what they respectively govern." Overlap only
   between photos that govern neighbouring parts (like his left side).
   **One photo per part, no ranks** (owner, 2026-12-24, replacing the rank rule; DECISIONS): "I think we should
   discard the rank rule. We optimize for consistency now, opting for one angle for each section of him, no angle
   extending too far or being chopped up and mangled. An angle for his back, an angle for his belly, etc."
   1. The front photo never changes: from its own camera he looks exactly like it, pixel for pixel, in every build;
      everything else is fitted to it, never the reverse.
   2. Each other part of him comes from the one photo that sees it most squarely. No photo outranks another.
   3. Each part whole: one clean piece, not reaching into a neighbour's part, not in scattered bits, not chopped up
      or bent out of shape to make room for another photo.
   4. Neighbours agree where they meet (surface, fur grain, colour, handed over gradually); a disagreement is
      settled by making the two consistent, never by which photo wins.
   5. Already approved, unchanged: his ears keep the front photo, 03 and 07; his peets the front photo and 10.
3. **Edges: gradual, lined up.** No hard cuts; the fur grain, colour and shape made to really line up. "Trust what it
   actually looks like, not just the numbers ... the final test is always if the little bnuy actually looks
   coherent."
4. **His exact pixel definition, before doing absolutely anything.** The same sharpness everywhere; the pixels
   already there moved or recoloured; new pixels only where needed and only with the owner's OK. "Upscaling is
   allowed only if it is regular and still 1:1 ties back to the original reference photo via averaging, such that
   you're not inventing detail." "Don't invent detail, take his detail with the shape of the reference, ideally."
5. **Holes, step one:** "Scour any and all photos to see if there is any master, of any kind, of any rank".
6. **Holes, step two:** start from his average colour, then the colour around the hole, then his fur texture and
   grain. Sources in order: his mirror (bilateral symmetry, within a margin), his neighbouring fur, then photos of
   other rabbits, "graded to become him": shaped to him, his colour and texture, following the grain around it.
7. **Other rabbits look like him.** Small dwarf breeds; the owner leans toward Dwarf Hotot (his smallness and black
   eye marks), maybe a Netherland Dwarf with eye marks; "you shouldn't use flemish giant anatomy".
8. **His anatomy first.** "The question isn't 'how can I conform him to typical rabbit anatomy' it's 'how does his
   little body get supported by the tools of the rabbit toolbox?' i.e. he is who he is, and work backwards from
   there."
9. **A flat coat now, his strand coat towards the end** (owner, 2026-12-25): "It is a real coat for a little bun, it's just that either his fur was ruffled or he changed directions or you measured weird. Anyways, since he is a little bnuy with fur, yes, the fur is elevated from his skin. For now, let's do a flat coat, then we add strand coat towards the end." The
   Regularizer's blends (step 4) and hole filling (step 5) work on his flat coat: his surface's colours, at his pixel
   definition. His strand coat (his fur standing out from his skin, a real coat; PLAN "Layers" 2) is added towards
   the end, after the Regularizer, before the wisps and whiskers. Where two photos meet, the flat coat is lined up
   from those two photos' own pixels, not from a model of his strands.

## Measured before planning (2026-12-24)

- **Detail his model keeps** (one photo pixel on him where the photo sees him squarely, against one cell of the model
  where that photo governs): front 0.16 mm (drawn from its own pixels, so kept whole); 17 0.10 vs 0.40; 08 0.17 vs
  0.33; 03 0.18 vs 0.38; 07 0.19 vs 0.40; 09 0.14 vs 0.29; 10 0.15 vs 0.33; 04 0.15 vs 0.44; 06 0.16 vs 0.45; 05 0.15
  vs 0.28. Every photo but the front is stored in cells 2-4 times wider than its own pixels: his sides, back, top and
  belly keep a quarter to a sixth of their photos' detail. The stepped, blocky strands in the side crops are this.
- **Who makes what now:** a fixed rank by camera angle; 17 in 59 scattered pieces, 06 in 362, 05 governs 11 of the
  167,702 spots it sees. Steps where photos meet: 0.3-0.6 mm on his left, 8-15 mm round photo 10, about 10 mm between
  03 and 09.
- **Holes:** 9.26 cm2 of 778 cm2; 7.39 cm2 where no photo has anything even before trimming (beside each back peet,
  at each ear's base), 1.28 cm2 trimmed by a higher photo, 0.58 cm2 removed so nothing floats
  (`data/scene/overlay/hole_causes.json`). The biggest holes come in mirrored pairs: the mirror side is filled for
  only 46%, 30%, 46% and 20% of the four biggest.

**Owner's review of step 0 (2026-12-24):** approved, on two conditions: step 0b below comes before step 1, and
every part of him ends at one definition. In the owner's words: DECISIONS, "Step 0 approved, on two conditions".

**The order now:** 0 his pixel definition (in his model, tentatively); **0b which photo makes each part, then his
shape, then the loose pieces** (below; "who makes what", the old step 2, moved here, owner 2026-12-24); 1 the three
maps; 3 holes step one; 4 the blend pilot, then every border; 5 holes step two; then the owner's review of him as a
whole. Every step from here also keeps the definition rule below.

## Step 0b: his shape first (owner, 2026-12-24), before step 1 and before any smoothing

"If you look at his silhouette, especially from above or from the left, you see how the right angle of him is
grievously misaligned. It is jagged, and you can see the inside of him at points. That needs to be fixed before any
smoothing can begin." His right means HIS right (the owner).

- **Measured** (step 0's layer, before planning the fix; `docs/images/overlay/2026-12-24_step0b_whose_inside_*.png`,
  each spot coloured by the photo that makes it, the inside of a photo's surface striped in its colour):
  - His right side is photo 03's part. From his left, 5.35 cm2 of 03's inside shows past his back (up to 9.5 mm
    wide, along about 6 cm of his back edge): 03 sticks out past his back and curls over. This is the 10 mm step
    between 03 and 09 measured before the plan.
  - From above, 1.65 cm2 of 03's inside shows where his right side should meet his back (09), and his belly's
    inside (photo 10) shows through the gap beside it. His outline there is jagged, with specks outside it.
- **Cause, found (2026-12-24, `data/scene/overlay/step0b_cause.json`,
  `docs/images/overlay/2026-12-24_step0b_side_outlines.png`):** photo 03's back half is placed narrower and longer than
  he is: toward his middle (1-2 cm at his middle, 2.5-3 cm toward his rump, against his left side from 07), and
  1-2 cm too far back and up along his back. The photos themselves have the same shape (length over height 1.043 and
  1.033), so it is not his pose: it comes from the depth read from that one photo, and the build barely moved it.
  Every photo that sees his right-back puts it closer in (07 mirrored 5 mm, 05 7 mm, 04 17 mm, 09 21 mm). Nothing
  caught it: a photo was only checked against photos ranked above it (for 03: the front photo, 17 and 08, which do
  not see his back), and photos of equal rank (03, 07, 09, 10) never checked each other.
- **Do (by "One photo per part, no ranks"):**
  1. **Which photo makes each part:** every spot the front camera does not see goes to the photo that sees it most
     squarely; then the parts are made whole (one clean piece each, no scattered bits, borders where neighbouring
     photos agree best). His ears and peets keep their approved photos. First result: the map of who makes what from
     every side, for the owner.
     **First pass (2026-12-24, `tools/who_makes_what.py`, `data/scene/overlay/who_makes_what.json`, sheet
     `docs/images/review/2026-12-24_step0b_who_makes_what.png`; not in his model):** every photo placed as now,
     fitted to the front photo only (`seam_optimizer.py --reuse-a --placed-only`); each spot to the photo that sees
     it most squarely, a change of photo between neighbours costing more where their surfaces disagree; small stray
     pieces handed to the photo around them. His ears kept exactly as now (photo and surface, nothing added); his
     peets the front photo and 10. Result: 07 his left side, 06 his left-back, 05 the middle of his back, 04 his
     right-back, 03 his right side only, 09 the top of his back, 10 his belly; 08 and 17 almost nothing (0.3 and
     0.6 cm2, at his ears and the front photo's edge). Where parts meet, their surfaces are apart (median): 03 & 09
     19 mm, 05 & 06 19 mm, 10 & front photo 10 mm, 04 & 05 9 mm, 03 & 04 9 mm, 04 & front photo 8 mm, 06 & 07
     7 mm, 07 & 09 6 mm, 06 & 09 6 mm; 05's surface stands out behind him as a shell. That is what the next part
     closes.
  2. **His shape:** each part bent gently to meet its neighbours where they join (its pixels moved in or out, nothing
     cut or added; the front photo never moves). Photo 03 first: his right side, met by whichever photo makes his
     back; his left side (07) mirrored as a check, not the target.
     **First trial (2026-12-24, `tools/meet_parts.py`, `seam_optimizer.py --one-per-part-trial`,
     `data/scene/overlay/meet_parts.json`, sheet `docs/images/review/2026-12-24_step0b_meet_*.png`; not in his
     model):** each part bent (one smooth distance in or out from his centre, pixels only moved) to meet the front
     photo all the way and every other part halfway; the front photo met only where it saw that spot at least half
     head-on (its edge pixels at his top, seen edge-on, stand 13-14 mm past his outline as 04 and 06 see him; meeting
     them would have made his head 1.5-3.6 cm taller); his ears and photo 10's peets not bent and taken over exactly
     as now. Every part fitted to the front photo only, ownership by the map.
     - The front photo: 637,497 of 637,497 pixels identical in all four checks (his model and its finer layer, photo
       colours and the Fullbright relit); its cells and surface identical; the front picture the same file. His ears
       (39,195 cells) and 10's peets (19,446) identical to now.
     - Where parts meet (median): 05 & 06 19 -> 0.1 mm, 03 & 09 10 -> 0.5, 10 & front photo 10 -> 2.0, 03 & 04 0.4 ->
       0.1. The inside showing (red pixels): his left 35,712 -> 10,079, back 85,142 -> 44,545 (mostly the backs of
       his ears, kept as now), his right 21,906 -> 13,002, top 41,364 -> 10,530, underneath 56,417 -> 26,828.
     - Holes (lesson 72): 1.3 cm2 went from nothing to filled (1.07 of it photo 04 under his right-back, the photo
       now making that part), 0.11 cm2 from filled to nothing (0.07 of it photo 09 at his top, front, right).
     - His size (biology, ears left out), against his approved size (width 15.5, top of head 16.65, length 18.47
       cm): now 15.37 / 16.50 / 18.76, trial 15.56 / 16.61 / 18.41: the trial is closer on all three.
     - Each photo's outline through its own camera (information only, never pass or fail; corrected 2026-12-25,
       lesson 73): his back sits further inside 03's and 07's outlines (mismatch 03 19.7 -> 27.0%, 07 21.9 ->
       24.9%) and closer to 04's, 06's and 05's (17.8 -> 13.8%, 20.0 -> 17.5%, 21.2 -> 20.9%). An outline is him
       in that moment (fur, pose, viewpoint), not his shape (MORE_PHOTOS sections 1 and 7). Not applied.
     **Revised plan (2026-12-25, proposed, waiting for the owner).** Plan in one line: keep meeting halfway, each part
     bent gently, and judge it by what he is (his size, face, ears, peets) and by how he looks, never by another
     photo's outline. (I had proposed choosing each meeting surface by every photo's outline; owner: "Meeting by
     outlines seems a little bit like setting ourselves up for very harsh banding. They're all real photos, some of
     them he is just doing something slightly differently than the others." Dropped.)
     1. The meeting rule stays as in the trial: every photo is real and the difference between two is him moving,
        so neighbours meet halfway and neither wins; the front photo is met all the way, only where it saw that spot
        at least half head-on, and never changes; each part's bend is spread smoothly over the whole part (no step);
        his ears and 10's peets are not bent. This is MORE_PHOTOS section 3, "the soft body last: the gentlest bend
        that makes the overlaps agree".
     2. One check added, for "handed over gradually" (rule 3): where two parts meet, not only their surfaces but
        their slopes should agree, so there is no fold along the join. Measured on the trial first; only if a join
        folds, the two neighbours share the turn over a band on both sides instead of at the line.
     3. The checks, fixed before anything is run again (MORE_PHOTOS section 7, rule 8): the front photo 1:1 (four
        checks); his ears and peets exactly as now; his size against his approved size; the joins (gap and fold);
        the inside showing; holes counted cell by cell (lesson 72); every side at full size for the owner's eye.
        Each photo's outline is shown for information only.
     4. If the trial passes them (so far it does on all but the fold check, which is not done yet), the owner decides
        whether it goes into his model tentatively; then parts 3-5 below.
     **Done (2026-12-25, owner: "Yes, do the plan"; sheet `docs/images/review/2026-12-25_step0b_meet_band_*.png`; not
     in his model).**
     - The fold check (fixed before looking): a join folds where its two sides turn more sharply than his own surface
       does almost anywhere inside a part (beyond 18.7 deg over about 2 mm on each side, the steepest 5% of his own
       turns in his model now). Trial 2 folded on 45% of its joins (32% of those between photos other than the
       front one): the parts met on a line, on each part's own side, so their surfaces met but their slopes did not,
       and the bend had no stiffness, so it pinched small dents.
     - So, trial 3 (`tools/meet_parts.py`): the two parts agree over a band about 5.6 mm wide on both sides of each
       join (16 cells, firmest at the join, fading out), each moving halfway; the front photo is met all the way at
       the join and over its own side where it saw him at least half head-on, as before; the bend now has stiffness
       (its slope changes over about the band's width); his ears and 10's peets are held at exactly 0 (the first
       stiff run bent them up to 1.9 mm, which the build would have cut back into a step).
     - Results, now / trial 2 / trial 3: the front photo 637,497 of 637,497 in all four checks, its cells and surface
       identical; his ears (39,195 cells) and 10's peets (19,446) identical; his size (width / top of head / length,
       approved 15.5 / 16.65 / 18.47 cm) 15.37 / 16.50 / 18.76, 15.56 / 16.61 / 18.41, 15.62 / 16.62 / 18.50; joins
       between photos other than the front that fold 30% / 32% / 19% (06 & 05 27 -> 1%, 03 & 04 15 -> 5%, 04 & 05
       16 -> 4%, 09 & 06 90 -> 32%, 09 & 04 72 -> 40%); the inside showing about as trial 2 (his left 35,712 / 10,079
       / 9,653 pixels; behind 85,142 / 44,545 / 45,534; underneath 56,417 / 26,828 / 28,152); holes 1.31 cm2 from
       nothing to filled (1.07 of it 04 under his right-back), 0.14 cm2 from filled to nothing (photo 09 at his upper
       right front, beside the front photo's edge, bent 2-3 mm outward; most likely left out by "nothing floats",
       which took 1,078 of 09's cells; not yet pinned down cell by cell).
     - Still folding: (1) two hook-shaped folds behind his head where 09 (from above) meets 04 and 06 (from behind):
       already in the bent surfaces before the build; there 09 and 04 (and 09 and 06) see the spot about equally,
       each about 60 degrees from head-on (first written here as "04 nearly edge-on": wrong, corrected 2026-12-25
       after measuring), so the join wanders and the two surfaces tilt differently; wider bands made them worse
       (09 & 04 39% at 5.6 mm, 72% at 11 mm, 88% at 17 mm, on the surface before the build), so the band stays at
       5.6 mm (fixed below: "The hooks fixed"); (2) his belly's joins (10 with 04, 05,
       03: 40-50%); (3) the front photo's own edge (64%, unchanged: its edge pixels were seen nearly edge-on and stay
       exactly as they are; the open question below).
     - Each photo's outline through its camera (information only): within half a point of trial 2 for every photo.
     - Rule learned: a join is two things, where the surfaces are and which way they face; check both.
     - **The hooks fixed, and in his model, tentatively (2026-12-25; owner: "Fix the hooks, then apply, and ensure
       the front anchor bnuy is the same after it all").** Cause of the hooks: each part was bent on its own, so at
       the two points where three parts meet (09, 04, 05 and 09, 05, 06) a part was pulled two ways and the parts
       stayed up to about 1 mm apart, turning at different slopes. Fix (`tools/meet_parts.py`): every part's bend
       solved together; each pair of neighbours agrees over the 5.6 mm band on both sides of their join (where three
       meet, all three agree); each part keeps its own photo's size (the bend averages 0 over it); beside the front
       photo's edge, where it saw him nearly edge-on, a part stays where its photo placed it; then each join is handed
       over exactly, cell by cell. The build (`tools/seam_optimizer.py`) now does step 0b by default (`--by-rank`: as
       before); his ears and 10's peets are taken from his model as it was before step 0b, kept once in
       `.cache/step0b_before*.npz`. Two first runs were wrong and not kept (lesson 74): one made him wider (15.88 cm),
       one opened 0.54 cm2 of holes.
     - Results, before step 0b / trial 3 / now: the front photo 637,497 of 637,497 identical in all four checks, its
       cells and surface identical, the front picture not rewritten; his ears (39,195 cells) and 10's peets (19,446)
       identical; his size (width / top of head / length, approved 15.5 / 16.65 / 18.47 cm) 15.37 / 16.50 / 18.76,
       15.62 / 16.62 / 18.50, 15.46 / 16.57 / 18.71 (width and top of head closer; length about as before step 0b);
       joins between photos other than the front that fold 30% / 19% / 6% (09 & 04 3 / 40 / 0%, 09 & 06 30 / 32 /
       0%, 10 & 05 40% in trial 3 -> 0%); still folding: 10 & 04 27%, 03 & 10 20%, 07 & 09 28% (near his left ear),
       17 & 10 55% (worse than trial 3's 20%; 17 makes a small piece of him), the front photo's own edge 63 / 64 /
       66%; the inside showing (red pixels) his left 35,712 / 9,653 / 9,412, behind 85,142 / 45,534 / 51,413, his
       right 21,906 / 13,213 / 13,929, above 41,364 / 10,700 / 9,975, underneath 56,417 / 28,152 / 24,159 (the extra
       red from behind: a thin rim along his upper left edge, where parts stay as placed beside the front photo's
       edge-on edge: part of the open question about that edge); holes cell by cell: 1.16 cm2 from nothing to filled
       (0.93 of it 04 under his right-back), 7 single cells (under 0.01 cm2) from filled to nothing, each at the front
       photo's edge beside cells already empty; trial 3's 0.14 cm2 at his upper right front filled again.
     - Sheet: `docs/images/review/2026-12-25_step0b_applied_*.png`. First pass, not yet verified.
  3. His right ear comes from 03 (a Sensitive Bnuy Area, kept from the front photo, 03 and 07): it must come out as
     approved, checked pixel by pixel; when unsure, leave it untouched and ask.
     - **Checked (2026-12-25; sheet `docs/images/review/2026-12-25_step0b_right_ear_*.png`); nothing changed.** His
       right ear itself is the approved one: 20,030 of 20,030 cells identical (photo and surface), and in the finer
       layer 320,480 of 320,480 cells identical in photo, surface and both colourings. Around it his head (photo 09)
       moved a little with step 0b's bend: within about 1.4 mm of the ear 0.02 mm in the middle, 1.68 mm at most;
       within about 4 mm at most 2.06 mm; no cell emptied or filled; the step between ear and head 90% under 0.19 ->
       0.72 mm (over 3 mm: 5 pairs before and now). At full size from five sides the ear's pixels are identical except
       at its edges; six spots around it changed, each with its reason on the sheet: from his right, a little more
       inside showing at the ear's base (S1, S3) and the front photo's pixels there covered by 09 (S2); from above,
       the known gap between his ear and forehead now shows his far side's inside instead of nothing (S4); from
       behind, less inside showing overall (S5); from his left, the thin streak at the far ear's base mostly gone (S6).
     - Owner, 2026-12-25: "I think it looks better, but I am undecided on it. If it doesn't end up shaping up well in
       the later steps we can give it special care." Kept as step 0b left it; to look at again in later steps, and
       given special care then if needed.
  4. Then the same check everywhere: every side at full size, the inside showing (red) counted by area per photo,
     and each place listed with its cause. Fix what is the same cause; list the rest for the owner.
     - **Done (2026-12-25, overnight; sheet `docs/images/review/2026-12-25_step0b_parts4_5_*.png`); nothing changed
       in his model.** Every red pixel in the six full-size views given its cause (at 0.16 mm, all six sides): his
       ears and peets about 957 mm2 (one-sided sheets, their backs not made: as approved); seen through a hole
       1,474 (behind his ear bases 565, beside his back peets underneath 542: the holes steps); his edge curling
       over at his outline 183; folds where photos meet 165; folds inside one part 113; beside the front photo's
       edge-on edge 52. Most folds and curls share one cause: the front photo's edge-on rim (its outermost 4 px set
       flat by `fill_edge`) stands outside the photo beside it, by a median of 11 mm by 09 (90%: 30 mm), 5.5 by 04,
       3.5 by 10, 2.5 by 03, 0.5 by 07; a slice 8 deg above his middle on his left shows the front's rim at 7.3 cm
       out where 07 is at 6.4.
     - Tried for that cause, and **undone** (it made things worse, rule 5): the rim's pixels slid along the front
       camera's own lines of sight onto the surface beside them (`tools/rim_depth.py`, switched off in
       `data/scene/overlay/rim_depth.npz`; `tools/pixel_models.load` applies it only when switched on). Both ways:
       he came out 3.6 mm narrower and more inside showed on every side. Only away from the camera: the front's
       joins folding 66 -> 58%, but more inside on four sides (behind +3,812 px), 0.91 cm2 emptied, and the front
       photo no longer exact (637,439 of 637,497 in the finer layer). Open question for the owner (NIGHT.log #2).
- **Loose pieces** ("weird dots of random photos that aren't connected, or other floating bits"): every piece of a
  photo that is separate from that photo's main part, by its surface (not by a picture), listed with its size, its
  place and what touches it, and classified:
  - **(a) a floating bit that isn't supposed to be there at all:** removed entirely;
  - **(b) it should connect, but a hole stops it:** kept, marked, and fixed in the blends (step 4) and the hole
    filling (steps 3 and 5).
  - In the Sensitive Bnuy Areas (eyes, ears, peets, nose, mouth, whisker pads): spot by spot, each reason written
    down; when unsure, not touched (kept as (b)) and shown to the owner.
  - Counted first (step 0's build, same photo, neighbouring cells, no step over 3 mm): besides each photo's main
    part, about 1,600 pieces; about 1,580 of them specks under 0.1 cm2 (5.4 cm2 in all), 22 of 0.1-1 cm2, 6 over
    1 cm2. A separate piece is not always loose: a photo's part can be split by another photo's part, so each one
    is classified, not counted as wrong.
  - **Done (2026-12-25, overnight, part 5; `tools/loose_pieces.py`, list `data/scene/overlay/loose_pieces.json`;
    sheet `docs/images/review/2026-12-25_step0b_parts4_5_*.png`).** On his model after part 2: 2,159 pieces besides
    each photo's main piece (same photo, neighbouring cells, steps of 3 mm or less), classified by rules fixed before
    looking: the front photo's own 1,496 (163 mm2, never changed); in or beside his ears or peets 83 (883 mm2, kept
    as they are); meeting the surface around them on 40% or more of their border 351 (328 mm2: (b), kept for the
    blends and the hole filling; striped bands of 03, 09 and 06 beside the front's edge-on edge); floating 229
    (1.4 mm2: (a), all at the top of his head between his ears, where 06 and 09 alternate cell by cell); none a speck
    with another photo's surface under it. The floating ones are **removed** (a judgment call of the night,
    NIGHT.log #4, for the owner to approve): the build keeps their cells empty (`seam_optimizer` reads the list when
    it was measured on the same map). After: the front photo 637,497 of 637,497 in all four checks; ears and peets
    identical; size and folds unchanged; 444 cells emptied and 41 single cells beside them; 09's part bends a little
    differently (median 0.01 mm, at most 2.8 mm near his crown); +765 px inside showing from behind (the specks lay
    over the hole behind his ear bases: holes step one).
- **Check:** every side at full size, before and after, with the inside showing counted per photo; his outline from
  above and from his left next to his photos; the front exact (637,497 of 637,497); the list of pieces with each
  class and reason on the review sheet before anything is removed.

## By the end: one definition everywhere (owner, 2026-12-24)

"Make sure ... that the areas that aren't at the right pixel definition are eventually fixed as it becomes possible
to fix them. It needs to have the same definition by the end of this."

- Every step reports the pixel-size table (by area, per photo) next to the step before. No step may make any part of
  him coarser.
- A standing list of every part still coarser than 0.16 mm (more than 10% over), with why and which step can fix it:
  seen at a slant -> step 2 (the photo that sees it most squarely); borders -> step 4 (blends at 0.16 mm); holes ->
  steps 3 and 5 (at his pixel definition).
- **The limit, measured:** even where their photos see him squarely, 03 (his right side, 0.180 mm), 07 (his left
  side, 0.188 mm) and 10 (his belly, 0.178 mm since trial 4 made photo 10 bigger) are 11-18% coarser than 0.16 mm.
  Copying their pixels cannot make them finer without inventing detail ("Upscaling is allowed only if it is regular
  and still 1:1 ties back to the original reference photo via averaging"). With today's photos those parts can reach
  0.18-0.19 mm, not 0.16. Closing that gap is the owner's call, for example a closer photo of that part; never
  invented detail, and never another rabbit's photo outside holes step two without asking first (CLAUDE.md rule 1).
- **Definition is sharpness, not only pixel size** (owner rule 4, 2026-12-24: "The same sharpness everywhere";
  restated 2026-12-26: "well, he has one definition, no? we sorta established that. There can't be bnuy seams"). Each photo also blurs its own pixels
  differently (step 1: 05 reads his strands 2.0 px wide, the others 1.25-1.5 px), so equal pixel sizes still meet as
  a soft photo against a sharp one: a seam. Every part of him ends at the front photo's sharpness: a sharper photo is
  softened to it (no detail invented); a softer one has its own blur undone (owner, 2026-12-26: "Yes, that's fine. He needs to have one definition and one sharpness for one little bun. Make sure his strands are consistently bnuy"; DECISIONS). In his model since 2026-12-26 (owner: "Find then apply"; `tools/one_definition.py --apply`, the build applies it). Every step reports sharpness per part next to the pixel size.
- **End check:** the table shows all of him at 0.16 mm (within 10%) and at the front photo's sharpness and the list is empty, or each item left on it is
  agreed with the owner.

## Suggestions (for the owner to look over)

1. **Step 0: his pixel definition first (APPROVED).** One homogeneous pixel size over all of him: the front photo's,
   **0.16 mm** on his surface (its median where it sees him squarely). Today's model stores the other photos in cells
   by direction from his middle, 0.25 deg each: 0.28-0.45 mm, and not even (wider the farther a spot is from his
   middle, narrower toward the top and bottom). Step 0 replaces that with a surface sampled every 0.16 mm everywhere,
   and every photo's own pixels put onto it.
   - Photos with pixels finer than 0.16 mm (17 at 0.10, 09 0.14, 04 0.15, 05 0.15, 10 0.15) are averaged down to it.
   - Photos slightly coarser (08 0.17, 03 0.18, 07 0.19): each of their pixels covers one or two cells, its colour
     copied, nothing invented; averaging the cells back gives the photo exactly. They show as sharp as their photos,
     not sharper.
   - Where a photo sees him at a slant its pixels stretch; the detail there becomes homogeneous once step 2 gives each
     part to the photo that sees it most squarely. Step 0 shows where detail still falls short.
   - Check: each part of him side by side with its photo at full size; the front still exact (637,497 of 637,497).
   Everything after this (blends, fills, other rabbits' fur) is measured against it, so it goes first.
   - **In his model, tentatively (owner approved, 2026-12-24)**: every build makes it (`tools/fine_surface.py` ->
     `.cache/optimized_fine.npz`, report in `data/scene/overlay/optimized.json`, "one_pixel_size"), and his side
     pictures (`docs/images/overlay/optimized_*_full.png`, `optimized_views.png`) are drawn from it at 0.16 mm per
     picture pixel, holes red (black on the by-photo row). `--no-fine`: as before. The build's grid underneath is
     unchanged, array for array. Trial record `data/scene/overlay/fine_surface.json`; sheets
     `docs/images/review/2026-12-24_step0_*.png`. The other photos on a grid 4x finer each way
     (at most 0.13 mm on him), each photo pixel copied over the cells it covers, nothing mixed; the same cells, the
     same photo in each (624,865 build cells, none added); the front exact, both colourings. Pixel size over the
     other photos' part of him, by area: at 0.16 mm (within 10%) 2.7% -> 13.3%, 0.18-0.24 mm 14.8% -> 46.2%,
     0.32-0.48 mm 58.6% -> 14.8%, median 0.25 -> 0.19 mm. Through each photo's own camera, inside its part, the
     share of the photo's fine detail kept: 03 80% -> 98%, 07 87% -> 97%, 04 78% -> 98%, 09 94% -> 101%, 10 87%
     -> 100%, 08 88% -> 91%.
   - **Changed from the plan, the owner's call:** 09 (0.145 mm), 04 (0.147) and 05 (0.155) are within 10% of 0.16 mm
     and were not averaged down; only 17 (0.10) was. Photo 10's pixels are 0.178 mm now (trial 4 made all of photo
     10 bigger), not 0.152 as measured before.
   - Still coarser than 0.16 mm where the photo sees him at a slant (his left side from 08 and 07, 17's bits): step 2.
2. **Three maps, measured from his real photos before anything changes:**
   - his average colour (Fullbright, light taken out, over his white fur only: not his eye marks, ear insides, nose
     or peets), and how his colour drifts gently over his body (creamier toward his peets, for example);
   - his fur grain: which way the strands run in each small patch, from the photo that sees that patch most squarely;
   - his detail: strand width and sharpness in each part.
   These are the targets every blend and fill is checked against.
   - **Measured (2026-12-25, overnight; `tools/three_maps.py`, numbers `data/scene/overlay/three_maps.json`, maps
     `.cache/three_maps.npz`; sheet `docs/images/review/2026-12-25_step1_three_maps.png`); nothing in his model
     changed.**
     - His colour: over his white fur (87% of him) Lab 79.1 / 2.0 / 3.2 (sRGB 202, 194, 190). Smoothed over 1.5 cm
       it drifts from up to 6 L* lighter on top of his back to up to 8 darker low on him and on his chest; b* -5.6
       to +2.6. By photo (median L*): front 76.7, 03 81.8, 07 78.2, 09 84.5, 10 78.6, 04 79.2, 06 79.4, 05 80.2;
       where two photos meet it already steps by 0.6 L* or less. Not settled: his real fur or light left in.
     - His fur grain: read in each photo's own picture (band-pass, Gaussian slopes, structure tensor) on his fur,
       turned onto his surface with that photo's 3D points; 72% of him. Checked against the strands in crops of
       eight photos: the lines follow them. **Found by checking (rule 8):** two photos that see the same patch
       disagree: photos on the same side of him by 70-80 deg (03 & 04 77, 07 & 06 81, 04 & 05 69, 06 & 05 72,
       almost none within 20 deg), with the belly photo 10 by 11-30 deg. Systematic, not noise. Possible causes,
       not settled: his strands stand out from his surface (their direction in a picture then depends on the
       camera), the photos not lined up on his surface finely enough, or his fur lying differently that day. For
       step 4: the grain can jump where two photos meet; a join follows one photo's grain and hands over gradually.
       **One reading measured (2026-12-25, overnight, first pass; `tools/fur_stand.py`,
       `data/scene/overlay/fur_stand.json`; sheet `docs/images/review/2026-12-25_fur_stands_out.png`; NIGHT.log #9;
       corrected the same day, below):** if his coat were the same in every photo, his strands would stand out from
       his skin, so each photo sees them at its own angle. No flat direction on his model's surface fits any two photos (59-74
       deg apart, 1-5% within 20 deg); each photo's strands fan out from a spot in front of its own camera (from
       behind: three photos, three spots, each 4-15 deg from its camera); two photos together give the strand's 3D
       direction, about 35-70 deg out from his skin, lying down his back and sides, and that predicts a third photo
       about three times better (20-32 deg against 58-64). So the grain map holds each photo's own view, not his
       strands: it must not guide the joins as it is.
       His strand map over all of him (`--map`, all ten photos, 44% of him): about 45-54 deg out on his front, sides,
       back and underneath, tips mostly leaning down; where three or more photos see a patch, all agree on 92% of his
       sides and back.
       **Corrected (owner, 2026-12-25: "It is a real coat for a little bun, it's just that either his fur was ruffled or he changed directions or you measured weird. Anyways, since he is a little bnuy with fur, yes, the fur is elevated from his skin."):** his fur does stand out from
       his skin (a real coat), but the reading above assumed his coat is the same in every photo, which it is not
       (MORE_PHOTOS section 1: his fur is per photo, soft; DECISIONS "He is not static"). The 35-70 deg is what the
       whole disagreement would mean if it came from standing strands alone; part of it is his fur ruffled or lying
       differently in each photo, him having moved, or my measuring. Information only: nothing is built from these
       numbers or from his strand map (DECISIONS lesson 76).
     - His detail: every photo but 05 reads strands of 1.25-1.5 px whatever its pixel size (0.14-0.27 mm on him):
       each photo's definition, not his true strand width. Sharpness (finest-scale share): 03 0.24 (sharpest),
       17 0.19, 07 0.19, 08 0.18, 04 0.16, 06 0.16, 10 0.16, front 0.135 (compression blocks), 09 0.12, 05 0.075
       (blurred; strands 2.0 px). Sharper photos softened to the front photo's definition, never sharpened up: not a
       suggestion but owner rule 4, "the same sharpness everywhere" (corrected 2026-12-26, DECISIONS lesson 77).
3. **The new rule for who makes what** (moved into step 0b, owner 2026-12-24; now "One photo per part, no
   ranks"): each photo starts with the part of him it sees most squarely; the border
   between two photos goes where they agree best (smallest step, same grain, same colour), with a price on every
   change of photo so the pieces come out whole. His Sensitive Bnuy Areas keep their photos (ears: the front, 03,
   07; peets: the front, 10). First result to show: the who-makes-what map from every side.
4. **Pilot the blend on one border:** his left, where the front photo meets 08 (where the owner saw the grain break).
   Then his back (03/09, and 05), then every border. In the band, the side photo's pixels are moved so strands and
   marks meet, recoloured to match, and handed over along a line that follows the strands; never two photos averaged.
   - **Piloted (2026-12-25, overnight, a trial: nothing in his model changed; `tools/front_strands_pilot.py`,
     `data/scene/overlay/front_strands_pilot.json`; sheet `docs/images/review/2026-12-25_step4_pilot_left.png`;
     judgment calls NIGHT.log #6).** The border is the front photo & 07 (08 now makes 384 cells). Colour across it
     already meets (front 72.7 L*, 07 71.2 L* beside it). What breaks is texture: the front's slanted pixels on his
     left each cover a patch 0.6-2 mm long (median 0.84), drawn as smeared streaks beside 07's sharp strands, so
     there are no front strands to meet. The pilot lays 07's strands (Fullbright, at the same direction from his
     middle, exactly where the build puts 07) inside each patch, fully at cos 0.30 or less, none by 0.55, each
     patch's average kept exactly the front pixel's own value (38,131 of 38,131), Sensitive Bnuy Areas kept clear.
     28,185 pixels changed. Reading at full size: low on his side it becomes fur with 07's strands through it and the
     join shows less; higher up a hatched, woven look (the front's streaks stay, one stripe per patch, since each
     patch keeps its average). Not clearly better everywhere: not applied. Choices for the owner on the sheet.
   - **His back, trialled (2026-12-26, a trial: nothing in his model changed; `tools/border_blend.py`,
     `data/scene/overlay/border_blend.json`; sheet `docs/images/review/2026-12-26_step4_back_trial.png`).** On the flat
     coat (owner rule 9), at 05's joins with 04, 06 and 09, from the two photos' own pixels (each read exactly as his
     model has it): the hand-over line moved within 1.5 mm to where it crosses the fewest strands and the photos look
     most alike (one photo per pixel), the colour difference shared halfway over 10 deg. 05 & 10 left alone (its join
     lies in dark fur near the floor, kept clear as identity). Measured: colour already meets (same spot: 0.4, 0.5,
     0.7 dE median); the two photos' strands do not correspond at any small shift (correlation -0.01 to 0.03), so they
     cannot be moved to meet; what shows is texture: 05 the softest photo (sharpness 0.075 against 0.12-0.16) and each
     photo's grain its own way. At his pixel size the trial is hard to tell from before: not better, not applied, and
     not carried to other borders (rule 5). Safe throughout: surface identical, front 637,497/637,497 both colourings,
     ears and peets 1,106,304/1,106,304 fine cells. I offered three choices; **corrected (owner, 2026-12-26: "well, he has one definition, no? we sorta established that. There can't be bnuy seams")**: one sharpness everywhere is already the rule (owner rule 4) and no seams
     (rule 3), so leaving the joins for the strand coat is out, and the sharpness made one and the grain lined up
     gradually are what step 4 must do, not choices (DECISIONS lesson 77).
   - **Measured (2026-12-26, `tools/grain_joins.py`, sheet `docs/images/review/2026-12-26_step4_grain_measured.png`):**
     at seven joins the two sides' grain differs by 42-78 deg (weighted median), the strands leaning along the
     join, so a warp of each photo's own pixels cannot line them up without squeezing them thinner (tested). The
     best-supported cause: each camera sees his raised fur at its own slant (each side leans toward its own camera's
     away-direction, 80-100%; just as big in each photo's own picture). The owner chose (2026-12-26): "trial piece
     turning, combined with a new technique that directly goes pixel by pixel, at his resolution, changing pixels'
     tint and orientation to go with the grain directly".
   - **Grain turned at 04|05, trialled (2026-12-26, a trial: nothing in his model changed; `tools/grain_turn.py`,
     `data/scene/overlay/grain_turn.json`; sheet `docs/images/review/2026-12-26_step4_grain_turn_trial.png`).** Within
     5 mm of the join both sides turn to meet at the direction between them (fading to none at 5 mm and near kept
     cells); his own photo's fur in lock-shaped pieces (3 x 1 mm, along the turned grain) turned whole, the edges
     between pieces chosen pixel by pixel by a minimum cut; every pixel one pixel of its own photo, taken in one step
     as the build takes pixels; each pixel's tint kept over 1 mm, the sides meeting halfway. Grain gap at the join
     72.5 -> 6.1 deg; turn made 28/30 deg at the join; strand width away from piece edges within the measure's own
     +-5%; front, ears, peets, kept cells untouched. Not yet right: a few piece edges show at 4x (strand clarity
     0.46 -> 0.42 and 0.44 -> 0.40). For the owner's look before it goes in his model or to other joins.
   - **In his model at every join (owner, 2026-12-26: "refine the edges, make sure there is no hard cut between bnuy
     grains, then apply it and extend it"; sheet `docs/images/review/2026-12-26_step4_grain_turned_every_join_1.png`
     and `_2.png`).** Edges refined first: the tint evens his Fullbright only, his light kept as each photo's own
     (DECISIONS lesson 79), and treats every pixel alike; pieces reach 1 mm across each join so the hand-over goes
     strand by strand; cuts avoid running across strands; one way of working over his whole surface (the top of the
     grid too); every pixel taken as the build takes it (lesson 80). Switched on in the build (`grain_turn.py
     --apply`; `seam_optimizer` turns his grain after his fine layer is made) at 10 joins: 06|09, 03|04, 05|06, 06|07,
     04|05, 05|09, 07|09, 03|09, 04|09, 04|10. Grain gap 9-77 deg -> 2-13 deg; the brightness step across each cut
     4-10x -> 0.7-1.6x the step inside his fur (04|10 2.5x). **Left as built:** 03|10 (turning it made it worse on
     its few free cells, rule 5). **Pinned:** the belly joins 03|10 and 04|10 lie mostly in cells kept as identity
     (his shaded lower sides read darker than L* 55 even in Fullbright, the line set for his marks and grey peet), so a
     line between sharp shaded fur and 10's soft belly fur stays there: identity or shadow is the owner's call. A
     faint step at 04|09 where the hand-over still follows the build's stepped line (texture, not grain or
     brightness). Strand clarity on turned fur a little lower (e.g. 0.46 -> 0.42 on 03). The grid's top-pole wedges
     (older, in 06|09's crops).
5. **The front's freedom, used narrowly:** its pixels may move along their own lines of sight (the front view cannot
   change), to lay its stretched streaks along his sides better; and what the front camera cannot see may change.
   Every build runs the master check: 637,497 of 637,497 identical in both colourings, nothing outside his outline,
   nothing empty. Anything else fails.
6. **Photo 05 checked before it governs his back:** 75% of its points had to be pulled in, more than any other photo
   (his pose, or its camera placed wrong).
   - **Checked (2026-12-25, overnight; two trial builds, nothing in his model changed; sheet
     `docs/images/review/2026-12-25_step6_photo05.png`; NIGHT.log #7).** The 75% was an older build: now 5,107 of
     167,702 of 05's points (3%) are pulled in. Before any bend 05's surface lies outside every neighbour it overlaps
     behind his middle (04 by 8 mm, 09 9, 07 10, 06 14, 10 17), and the meeting step pulls 05 in (median 3.1 mm, at
     most 18.6) and 04 and 06 out (2.1 and 2.6). The neighbours also disagree among themselves there (3-18 mm), so 05
     is the farthest out, not the only one off. Likely cause: stage A's rigid move for 05, the largest of any photo
     (turned 4.5 deg against 0.3-2.1, shifted 11.4 mm), fitted on 9,468 overlap points only (04: 52,454): weakly
     determined. Trial 1 (its 7.9 mm backward shift undone) and trial 2 (its whole move removed): 05's bend median
     -0.8 and +0.1 mm, folds between photos 5.3% and 5.6% (now 6.0%), inside showing within 3%, front photo and ears
     and peets identical; but his length 18.10 and 17.96 cm against the approved 18.47 (now 18.71). Not applied.
     His model's outline from each photo's camera was looked at as information only (DECISIONS lesson 73; I nearly
     read it as a judge, caught and logged). Trial 3, run afterwards: 05 halfway (4 mm forward): his length 18.41 cm
     (0.6 mm from approved), width 15.47, bends 05 / 04 / 06 -1.9 / +0.9 / +1.6 mm (now -3.1 / +2.1 / +2.6), folds
     5.7%, inside showing within 1.2% of now on every side, front photo and ears and peets identical, 5 single cells
     emptied at the grid's top pole (the specks again). The owner's choice: keep, drop the move, halfway (suggested),
     or look again at the approved length.
   - **Applied, tentatively (owner, 2026-12-25: "Apply 05 halfway"; sheet
     `docs/images/review/2026-12-25_step6_05_halfway.png`).** `OWNER_MOVES` in `tools/seam_optimizer.py`: 05 keeps
     half of stage A's 7.93 mm backward shift (3.96 mm forward of stage A's place); everything else as stage A left it
     (its own moves kept in the cache as `moves_stage_a`). The chain run twice (the loose pieces listed again on the
     new build by NIGHT.log #4's rule: 225 specks removed, 1.35 mm2). The front photo 637,497 of 637,497 in all four
     checks; ears and 10's peets identical in every cell and array, and drawn on their own identical in every view.
     His size 15.47 / 16.57 / 18.41 cm; bends 05 / 04 / 06 -1.9 / +0.9 / +1.6 mm; folds between photos 5.7%; inside
     showing +0.5% behind, +1.2% his right (slivers along red already there at his bottom edge). Holes: 5 single cells
     emptied (0.034 mm2, the grid's top pole), 87 filled (4.92 mm2), of which 4.69 mm2 is hole (9), now covered by a
     separate piece of 05 (missed in trial 3's report); owner: kept as it is, "so small it isn't worth going back",
     not a rule change (the blends will smooth it). Holes list refreshed: 12 holes, 971.1 mm2, 51.9 by rule.
7. **Holes step one after the new rule** (it changes which spots are empty): every hole spot tested against every
   photo's camera (inside his outline there, not hidden), including pixels taken out earlier (08's and 09's ears, the
   trimmed ones). Expressions are never used (they do not measure him). What is left reported by area, with a
   picture (lesson 71).
   - **Measured (2026-12-25, overnight; `tools/holes_one.py`, `data/scene/overlay/holes_one.json`; sheet
     `docs/images/review/2026-12-25_holes_step1.png`); nothing filled, nothing in his model changed.** His holes:
     986 mm2 (besides 30 mm2 kept empty beside his ears as approved). Each hole's surface carried smoothly across
     from his surface around it (harmonic), then looked at from every photo's own camera. Seen by a photo with its
     own surface at the spot (within 5 mm; a judgment call of the night, NIGHT.log #5): 36 mm2 (10: 26, the front
     photo 3, 04 3, 06 2, 09 1). Seen by none: 950 mm2: beside his back peets underneath 355 and 288 mm2 (photo 10
     sees past them: he was on his back, legs stretched, its surface there 5-17 cm further from its camera); on top
     of his head in front of his ear bases 147 and 104 mm2 (his ears hide them from every camera); his grid's two
     poles about 50 mm2. These go to holes step two; the 36 mm2 are listed per cell for filling once the build can
     take points into empty cells.
8. **Holes step two, in the owner's order:** his average colour, the colour around the hole, then texture and grain;
   from his mirror where the mirror is filled (he is not a mirror everywhere: his front peets differ, cream and
   grey), then his own neighbouring fur, then other rabbits. Before any new pixel: a list of the holes left, their
   sizes, and what each would be filled with, for the owner's OK.
   - **Listed (2026-12-25, overnight; `tools/holes_two_list.py`, `data/scene/overlay/holes_two_list.json`; sheet
     `docs/images/review/2026-12-25_holes_step2_list.png`; NIGHT.log #8); nothing filled.** 12 holes of 1 mm2 or
     more, 976.5 mm2. None needs other rabbits: each has more of his own fur around it than its own size. His mirror
     is filled for only 4 small ones (the four big ones are mirror images of each other). By rule (nothing sensitive
     within 3 mm): 51.9 mm2. Owner-guided: 924.6 mm2: the two beside his back peets underneath (by anatomy: inferred),
     the two in front of his ear bases (his ears; one also touches his left eye ring), the one at the top of his head
     between his ears, two right beside his right eye, and one underneath with dark fur around it (L* 53, unsure
     what it is).
9. **Other rabbits' photos:**
   - Breeds: Dwarf Hotot first, then white Netherland Dwarf, then other small, short-furred dwarf breeds (Polish).
     Not rex fur (velvet), not long wool (Lionhead, Angora, Jersey Wooly), not lops near his ears, nothing big.
     White fur first: dark fur recoloured to white loses its strand detail.
   - Sharpness: on the rabbit, the photo's pixels must be at least as fine as his model's at that spot. Upscaling
     only by repeating each pixel as an even block, checked by averaging back to the original exactly.
   - Where from: this session reaches Hugging Face (public image collections), not general image search; the owner
     may also send some. Candidates shown to the owner before use.
   - The repo is public: those photos are never committed (kept in `.cache/`); only his model, with the graded
     pixels in it, is.
   - Only the look of the fur comes from them, laid onto his surface; his shape always comes from his model.
10. **His anatomy:** from his own measurements first; rabbit anatomy only for what no photo of him shows. Example:
    under his back while he sits, his back feet lie flat under him, heels to the back, his thigh fur rounding down
    over them (photo 10 shows his legs stretched: another pose). Each such call marked *inferred* and reviewed by
    the owner.
11. **Everything traceable and reversible:** a "what made this spot" map (which photo, moved front pixel, mirror, his
    own neighbouring fur, another rabbit, average colour); each step behind a switch in the build (like
    `--no-belly-10`), built as a trial and shown before it goes into his model.
12. **CLAUDE.md rule 1** says the photo exception covers whiskers and wisps only. Fur from other rabbits' photos for
    his holes is a new exception: suggest one line in CLAUDE.md in the owner's words (the look of the fur only, only
    for holes no photo of him sees, his shape, the owner's OK for each area), so a later session does not stop on
    it. The owner's call; not edited without their OK.
13. **One step per session** (rule 9), each ending with a review sheet: 0 pixel definition; 0b who makes what, his
    shape, loose pieces (owner, 2026-12-24); 1 the three maps; (2 who makes what: moved into 0b); 3 holes step one; 4 the blend pilot, then every border; 5 holes step two; then the owner's review of
    him as a whole. His strand coat towards the end (owner rule 9), then the wisps and whiskers.
