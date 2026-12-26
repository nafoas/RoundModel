# Progress log

Newest entries at the bottom. Every session appends one entry: what was done,
check.py output (if applicable), and the next step.

---

## 2026-11-05 — Session 1: project setup
- Talked through what went wrong in an earlier session: the model was made by
  tracing/cutting outlines from photos instead of building it, it quietly kept
  doing that after being asked not to, and instructions got lost in very long
  sessions. This project's design (parametric model + numeric grader +
  unattended optimizer + human-owned grading) is the response to that.
- Created CLAUDE.md, docs/PLAN.md, docs/PRINCE_SPEC.md, this log.
- No real photos are in this environment yet.

## 2026-11-05 — Session 2: documentation only (owner said: build nothing yet)
- Owner confirmed the plan and asked for everything to be documented, then to
  **hold off on building** — they will give more info next session.
- Found **unlogged draft code** from an earlier session that was not recorded
  here or ticked in PLAN.md:
  - `prince/model.py` (237 lines: parameters, bounds, SDF of smooth-unioned
    ellipsoids), `prince/camera.py` (86 lines), `prince/render.py` (86 lines),
    empty `prince/__init__.py`.
  - `out/look_default.png`: renders of the **default parameters** from 6 angles
    plus silhouettes. This is a generic round rabbit shape, NOT fitted to any
    photo of Prince. Do not present it as Prince.
  - No tests exist for any of it. `config/`, `data/`, `tests/`, `tools/` are empty.
  - Status: **unreviewed**. Do not build on it until reviewed and tested; owner
    decides whether to keep it.
- Updated PLAN.md (draft status, owner's goals, open questions) and
  PRINCE_SPEC.md (owner's framing; what "immutable anchor" really means).
- Git: repo initialized, nothing committed, no remote checked.
- **Next step:** read "Open questions for the owner" in PLAN.md and go through
  them with the owner. Then Phase 1 (photos) or review of the draft code,
  as the owner chooses. Build nothing without the owner's go-ahead.

## 2026-11-07 — Session 2 (cont.): anchor photo added
- At the owner's request, added the anchor front photo they shared in chat as
  `data/photos/anchor_front.webp`. It may be a recompressed copy; a
  full-resolution original would be better if the owner has one.
- Committed all docs + draft code locally. **No git remote yet**; the work only
  exists in the cloud container until pushed somewhere.
- Owner decision: **one Prince**, full quality, used everywhere. Only reduce
  quality if it measurably runs badly, and only with the owner's OK. PLAN.md
  "Decisions" updated.
- Corrected my earlier note: the anchor photo's background is pure white and
  Prince's fur is not, so his outline separates cleanly. (Owner pointed it out;
  verified by measuring pixel values.) Owner re-shared the same photo; it
  matches the stored copy apart from tiny compression differences, so no change.

## 2026-11-07 — Session 2 (cont.): parts and whisker layer
- Owner directed: split Prince into parts (head, undercarriage, ears, paws) so
  the outline can't be accidentally distorted; whiskers & wispy hairs kept
  exactly as they are, added meticulously as a final layer.
- Measured the anchor outline with whiskers removed (width profile in
  PRINCE_SPEC). Confirmed: no neck notch; widest at mouth/chin level;
  undercarriage fur measurably fluffier than head fur.
- Proved whiskers/wisps can be separated from the body outline (scratch only,
  owner hasn't reviewed it yet).
- PLAN: added "Layers" and exact whisker method. CLAUDE.md: narrow exception to
  rule 1 for the whisker/wisp layer only; whisker data is human-owned.
- Built nothing in the repo.
- **Correction:** I reported the whisker/wisp separation as working "on the
  first try". It didn't. The owner spotted that fluff under the feet and the
  bases of the wispy hairs were missed; zoomed crops confirmed it. Spec
  corrected, better method added to PLAN, and CLAUDE.md gains rule 6: inspect
  full-res zoomed crops before claiming visual work is right.

## 2026-11-07 — Session 2 (cont.): three-class attempts failed; strand plan proposed
- Owner asked for three classes: CORE (solidly him), FLUFF (gradient),
  WISPS (strands). Tried three automatic versions (scratch only):
  v1 disk-opening, v2 opacity + ridge filter, v3 opacity core + fluff
  envelope. All three labelled the **dark tufts hanging under the
  undercarriage** as solid body. Owner caught it. Cause: rule-based methods
  read "dark and dense" as "solid".
- Owner decided: classify strand by strand, done once, done right.
- Wrote docs/STRAND_PLAN.md (PROPOSED, awaiting owner review): tiled edge,
  ledger, golden-tile calibration, per-strand annotation, self-checks, owner
  review in batches, and a rule for handling flagged mistakes.
- Nothing has started. Next: owner reviews STRAND_PLAN.md and answers its
  open questions.
- Owner pointed out that pixel-by-pixel labels make his fur edge look pixelly.
  STRAND_PLAN updated: strands and the core boundary are sub-pixel smooth curves,
  edge pixels get soft fractional ownership, and pixels only appear when
  rendering (anti-aliased). Review overlays use outlines, not flat fills.
- Owner direction: (1) between the paws, judge where "he" ends and the hanging
  tuft begins; that's an *inferred* smooth body line, reviewed by the owner.
  (2) Don't flag the natural fuzz along his whole edge (e.g. ears); the core
  boundary must be gentle and smooth, making him less jagged, not more. Only
  distinct tufts and strands are split off. STRAND_PLAN updated.
- Owner direction: every part gets its own colour and its own step (head,
  undercarriage, ears, peets, fluff, wisps, whiskers). Whiskers over the face are
  coloured precisely but otherwise treated as nonexistent (weight 0) until
  last. The peets/undercarriage boundary follows a faint gray semicircular line
  the owner sees; Claude couldn't confidently see it between the peets, so
  asked the owner to mark it.

## 2026-11-07 — Session 2 (cont.): peet line approved; moved to the repo
- **Approved:** the peets/underfluff/body line, after 5 rounds of owner feedback.
  Saved to `data/lines/peet_line.json` with control points, smoothing and how it
  was reached; picture in `docs/images/peet_line_approved.png`. Reference used:
  the anchor photo only.
- Moved the project into the public repo `nafoas/RoundModel`, on a fresh branch
  `claude/little-prince` with no history from the old branch, which is abandoned.
- Owner decided: only the anchor photo comes across; they add new angles as
  needed. Use every photo in the branch, and say which ones you used.
- Wrote `docs/DECISIONS.md` (all decisions, reasons, lessons) and `README.md`;
  rewrote `CLAUDE.md`; brought STRAND_PLAN (now AGREED, current), PLAN and
  PRINCE_SPEC in line with every decision. Repo is public: noted in CLAUDE.md.
- Still unreviewed: draft code in `prince/` and `out/look_default.png`.
- **Next step:** STRAND_PLAN step 1 (tile the edge, ledger, count strands), then
  step 2, golden tiles with the owner. Open question: review depth per batch.

## 2026-11-07 — Session 3: STRAND_PLAN step 1 (tile the edge)
- Reference used: anchor photo only.
- Wrote `tools/edge_tiles.py` + `tests/test_edge_tiles.py` (4 tests pass).
- Result: 152 tiles (108 outline + 44 extension), ledger at
  `data/strands/ledger.json` (all `todo`), overview at
  `docs/images/edge_tiles_overview.png`. Coverage: 0 of 107,874 band pixels
  uncovered. Checked at zoom on every side.
- Job size: ~40-100 distinct wisps/whiskers (automatic count is rough: 95
  pieces ≥ 8 px). Face whiskers inside the outline still need their own tiles.
- **Next step:** step 2, golden tiles with the owner (tuft between the peets,
  peet undersides, a dense side fringe, the long wisps on the right, an ear edge,
  cheek whiskers). Open question: review depth after the first batch.
- Owner decision: they review **every** tile (not a sample). Recorded in
  STRAND_PLAN step 5 and DECISIONS.
- Owner decision: **each peet is its own part, like each ear** (left peet, right
  peet, and the underfluff tuft between them are separate). Recorded in
  STRAND_PLAN, DECISIONS, CLAUDE.md. Resolves the peet-underside question.
- Step 2 started: six golden tiles picked and shown to the owner
  (`docs/images/golden_tiles.png`) with proposed classifications and three
  questions. Tiles are now viewed at 4x with context (8x was too blurry).
  Waiting on the owner's answers before writing definitions.
- **Step 2 DONE.** Owner approved all six proposals, confirmed the long dark
  hairs at cheek/mouth height are whiskers and the thin hairs at the ears are
  eyebrow whiskers, and trusted the spike-vs-wisp rule. Written as "THE GUIDE"
  in STRAND_PLAN step 2; summary in DECISIONS.
- **Next step:** step 3, annotate tiles strand by strand against the guide,
  in batches of ~20, owner reviews every tile.

## 2026-11-07 — Session 4: STRAND_PLAN step 3, part 1 (body outline)
- Reference used: anchor photo only.
- Wrote `tools/body_outline.py` + `tests/test_body_outline.py` (5 tests pass).
  One smooth closed outline through his soft edge; gentle on his sides,
  faithful at the ears and peets (three versions tried; details in STRAND_PLAN).
- Batch 1 (T001-T020) self-checked at 4x with context; sheets in
  `docs/images/batch1_outline_1.png` and `_2.png`. Ledger `outline` field =
  self-checked for those tiles.
- Review moved to chat (no local web page).
- **Next:** owner reviews batch 1; open question about the corner at each eye.
- **Owner flagged:** the bend at the eye needs to be tighter; eyes and ears are
  sensitive. **Cause:** the eye corners were in the gentle-smoothing zone (only
  the ears and peets were faithful). **Fix:** a sensitive zone over the whole top
  of his head (both ears, both eyes), fitted as tightly as possible after removing
  thin strands. **Re-checked:** both eyes and both ears at 5-6x
  (`docs/images/sensitive_eyes_ears.png`). Tried a wider strand filter (r=6):
  it made the line hook into his right eye's area, so it was undone (r=4 kept).
  Remaining: a small bump above his right eye's lashes; asked the owner.
- Batch 1 sheets regenerated with the tightened outline.
- **Owner flagged:** a tiny bit of the black eye mark was cut off; be sub-pixel
  precise, pixel by pixel; the hotot eye marks make him, him. **Measured:** 12
  pixels (lum 98-114) of the tip of his right eye's mark (x 316-318, y 421-424)
  were outside. **Cause:** the strand filter treated the 4-px-tall mark tip as a
  strand. **Fix:** eye marks are protected and merged into the outline at 1/8-px
  precision with a 0.5 px margin. **Re-checked:** both eyes: 0 mark pixels
  outside (3,024 and 4,175 checked); pixel-grid views of both corners; lashes
  still outside. Test added (it caught corner-shaving, fixed). 6 tests pass.
- Owner: the bump above his right eye is a rogue wisp. Outline bridged past it
  (rows 368-401, owner-guided). First bridge had an 11 deg/2 px angle at its
  lower joint (directions were taken partly from the bumped stretch); fixed by
  measuring directions only outside the stretch (now max 6.8). Also made the
  closed outline evenly spaced all the way round. Eye marks still 0 px outside.
  The wisp is noted for the wisp step. Review images regenerated.

## 2026-11-07 — Session 4 (cont.): method documented
- Owner: sensitive areas (peets, underfluff/pelvis and stance, ears, later
  mouth, nose, whisker pads, plus the eyes) always get extreme precision and
  owner-guided handling where needed.
- Wrote `docs/METHOD.md`: the full working method and when to do what (gentle vs
  sensitive areas, the precision protocol, judgment lines, the guide,
  representation, viewing/checking, working with the owner, per-batch routine).
  CLAUDE.md and DECISIONS point to it.
- Batch 1 (T001-T020) outline: self-checked, sheets regenerated; **not yet
  approved by the owner.**
- **Next:** owner approves/corrects batch 1, then batch 2 (T021-T040: his left
  side down to his left peet, so the peet's sensitive edge is in it).
- **Batch 1 (T001-T020) outline: owner-approved.** Ledger updated. Owner: ears
  need pixel-perfect tweaks later, when each ear is worked on individually; the
  ears, peets, underfluff etc. get special care as separate units later (noted in
  METHOD §2 and STRAND_PLAN).
- **Next:** batch 2 (T021-T040), down his left side to his left peet (image right).

## 2026-11-07 — Session 5: working through the outline batches on my own
- Owner: keep going batch by batch, double-check and fidelity-check each, note
  questions for a bulk review, stop only if something is physically wrong.
  Agents per batch were considered and not used for the outline step (one
  shared curve; batches are review units); suggested for strand tracing later.
- **Found and fixed a half-pixel convention bug** (outline stored with pixel
  centres at whole numbers; everything else uses [col, col+1)). Test added.
  Eye marks still 0 px outside. Batch 1 sheets regenerated; noted as Q1 in
  `docs/OWNER_QUESTIONS.md`.
- Added `tools/review_batch.py` (sheets + measured fidelity: cut / bulge /
  smoothness / eye marks / peet line) with tests that it detects a shrunken or
  swollen outline. Batch 1: all clean.
- **Batch 2 (T021-T040): self-checked.** Found the line wiggling around fur
  tufts at T033-T038. **Cause:** the peet zone was "everything below row 1100",
  which includes the lower furry sides. **Fix:** the peet zone is now everything
  below the approved peet line. **Re-checked:** T031-T040 smooth; peet corner
  hand-off smooth; batch 1 unaffected (far above the line); the left side (same
  cause could apply) will be checked in batch 3/4. Fidelity: 0 cuts; small
  fringe-gap bulges only (T021-23, T028-29, max 5.3 px); eye marks 0 px out;
  peet line inside.
- **Batch 3 (T041-T060): self-checked.** Both peets and the tuft (sensitive).
  Fidelity: 0 cuts, 0 bulges, smoother everywhere; eye marks 0 px out; peet
  line inside. Peets' sides/bottoms followed; wisps below them outside. Checked
  the left-side notch (T059-T060) up close with the gentle/faithful curves and
  the peet line: the hook is the real notch where the peet line starts, outside
  his fur; kept (Q2). Tuft spike tips noted for the fluff step (Q3).

## 2026-11-08 — Session 5 (cont.): body line recalibration, paused for the owner
- **Owner flagged:** the line is consistently too far out; it should follow the
  edge of his body, and the intermediate fur between body and wisps gets its own
  colour. **Cause:** the side line was the 50% level of a blurred coverage map,
  which lands mid-fringe.
- Tried: edge of "solid body" (opening r=9). Measured with a new into-fringe check
  (`tools/review_batch.py`, tested): old line 9,159 px in the fringe over 61/80
  tiles; new 526 px. But it **cut in too far** (e.g. his right side T076-T080 and
  under his right eye, where it hooked inward). **Owner stopped it.**
- Committed: the into-fringe check + test, and the cut check counting only solid
  fur connected to him. NOT committed: the over-tight outline/sheets. Ledger
  T013-T060 reset to todo.
- **Next:** calibration sheet with candidate lines on ~4 spots; owner picks.
- **Owner, looking again:** the recalibrated line is right on his sides; only the
  eye areas cut in ("cutting around the outline of his eye, not his shape";
  "his eyes should already be done"). **Cause:** zone joining by nearest point
  jumped to the wrong part of the line under his right eye (rows 420-460, 14 px).
  **Fix:** approved top of head locked as `data/lines/approved_top_of_head.json`
  (rows < 520, 40 px hand-off; tool refuses a hand-off > 8 px). **Re-checked:**
  top of head within 0.25 px of approved everywhere; both eyes viewed
  (`docs/images/eyes_after_lock.png`); eye marks 0 px out; hand-off 6.2 deg/2 px
  (same as his sides). Test added (12 pass).
- **batch1 (T013-T020) outline: self-checked** on the recalibrated line. Fidelity: no cuts, no bulges, no into-fringe > 6 px, smoother everywhere; eye marks 0 px out; peet line inside.
- **batch2 (T021-T040) outline: self-checked** on the recalibrated line. Fidelity: flags: T030 into-fringe 7.0 px, T031 into-fringe 7.0 px; eye marks 0 px out; peet line inside.
- **batch3 (T041-T060) outline: self-checked** on the recalibrated line. Fidelity: no cuts, no bulges, no into-fringe > 6 px, smoother everywhere; eye marks 0 px out; peet line inside.
- **batch4 (T061-T080) outline: self-checked** on the recalibrated line. Fidelity: no cuts, no bulges, no into-fringe > 6 px, smoother everywhere; eye marks 0 px out; peet line inside.
- **batch5 (T081-T100) outline: self-checked** on the recalibrated line. Fidelity: no cuts, no bulges, no into-fringe > 6 px, smoother everywhere; eye marks 0 px out; peet line inside.
- **batch6 (T101-T108) outline: self-checked** on the recalibrated line. Fidelity: no cuts, no bulges, no into-fringe > 6 px, smoother everywhere; eye marks 0 px out; peet line inside.
- Into-fringe check now skips the eye boxes (the black eye skews coverage, so
  light cheek fur beside it read as fringe; verified by looking: photo values
  180-251, real fur). Line unchanged.
- **Body outline complete for review: T001-T012 approved, T013-T108
  self-checked.** 12 tests pass. **Next:** owner bulk review + questions
  (`docs/OWNER_QUESTIONS.md`, Q1-Q7); then the next part step (Q4).

## 2026-11-08 — Session 5 (cont.): intermediate fur, first pass
- Owner: proceed; intermediate fur first, then split peets and ears along
  the drawn lines; the T019-T020 bulge is his brow ridge (body).
- First outer-edge try (closing/opening envelope) was jagged and followed
  hair clusters; replaced by reach-from-body-line with along-edge averaging.
  Then long straight strands were dragging it out where whiskers fan out
  (T024-T030, T071-T076); fixed by removing them before measuring. Tests: 14 pass.
- **batch1 (T001-T020) intermediate fur: self-checked**, all tiles viewed. 0 tiles in the peet zone (not this class). Outer line smoother than the raw edge everywhere.
- **batch2 (T021-T040) intermediate fur: self-checked**, all tiles viewed. 0 tiles in the peet zone (not this class). Outer line smoother than the raw edge everywhere.
- **batch3 (T041-T060) intermediate fur: self-checked**, all tiles viewed. 19 tiles in the peet zone (not this class). Outer line smoother than the raw edge everywhere.
- **batch4 (T061-T080) intermediate fur: self-checked**, all tiles viewed. 0 tiles in the peet zone (not this class). Wide band (>22 px, checked by eye: long feathery fringe): T070, T071, T072, T073, T074. Outer line smoother than the raw edge everywhere.
- **batch5 (T081-T100) intermediate fur: self-checked**, all tiles viewed. 0 tiles in the peet zone (not this class). Outer line smoother than the raw edge everywhere.
- **batch6 (T101-T108) intermediate fur: self-checked**, all tiles viewed. 0 tiles in the peet zone (not this class). Outer line smoother than the raw edge everywhere.
- Owner: outer edge "in just a tiny bit" → density 0.21 (median ~1 px in; the
  biggest moves, up to 6.6 px, were at the lashes, which are reserved). Ears and
  lashes get their own separate precise step later: 34 tiles at the ears/eyes
  marked reserved in the ledger; 55 self-checked; 19 in the peet zone. Sheets
  regenerated.
- **Peets: dividing lines proposed** (cream peet | tuft | gray peet), from the
  approved peet line down to the body outline. Colour tracing failed (shadows:
  the tuft's on the cream peet, the gray peet's own corner); placed by shape,
  checked at 4x. Saved as PROPOSED; stopped for the owner (Q11) since peets are
  sensitive and these lines decide his stance.
- **Owner flagged:** peet dividers went straight down, cutting the round peets
  off (top connections fine). **Cause:** dividers drawn as near-straight
  splines through 3 points, ignoring the peets' shape. **Fix (v2):** each peet's
  known outline fitted with a rounded-box shape (median error ~1-2 px); the
  divider follows its tuft-side curvature between the kept endpoints. Tried and
  rejected on the way: free fit (curled back and cut the cream peet's bottom
  corner; gray barely bowed and cut its shadowed corner); fit anchored at both
  ends (cream bulged outside the body). **Checked:** both inside the body, smooth,
  never cut in more than v1 (cream +17 px, gray +8 px). Zoom:
  `docs/images/peet_dividers_zoom.png` (red = v1). Awaiting owner (Q12).
- Owner: gray divider fine; cream divider's connection to the purple line still
  cut off part of the peet. **Cause:** the junction (x 433) sat left of the
  peet's widest point (x 453), so the side leaned in toward the top and left a
  wedge of shoulder on the tuft side. **Fix (v3, cream only):** junction moved
  to x 450 on the peet line, shoulder rounded in, lower part unchanged; adds up
  to 10.5 px, cuts none, inside the body, smooth. The 6x zoom showed no sharp
  edge there (cream fades into blue), so it's a judgment line. Awaiting owner.

## 2026-11-09 — Session 5 (cont.): cream peet completed under the tuft fur
- Owner: bluish tuft fur covers part of the cream peet's edge, but the peet
  extends under it; make the whole peet and lay the fur over it later.
  **Cause of the repeated cut-off:** the divider tracked where the peet stops
  being visible. **Fix (v4):** fit the peet's whole visible edge (outer side,
  bottom, rising side up to x 465, peet line on top; median error 1.5 px) and
  complete it under the fur: widest x 464.5 (v3: 453). Starts at v3's junction,
  ends on the outline at the peet's visible side. Two kinks found and removed
  (forced jump at the top, snapped end); final max turn 2.9 deg/px, inside the
  body, never inside v3. New general rule in METHOD §3b; lesson 11 in DECISIONS.
- Owner: gray peet fine; move on. Peet dividers marked approved (gray v2,
  cream v4).
- **Peets split off** (`tools/split_peets.py`, test added, 15 tests pass):
  cream peet 18,826 px², tuft 5,097 px², gray peet 16,918 px²; exact tiling
  (0 gap, 0 overlap). The peet line didn't reach the refined outline at either
  notch; joined (cream: straight 9.8 px into the notch; gray: inferred curve down
  the peet's shadowed side, after a darkest-point trace followed single hairs and
  was discarded). Checked on tinted overlays at 2x and 4x. Added requirements.txt
  (shapely is new).
- **Next:** owner review of the split (Q16); then the ears: propose where each
  ear meets his head, as their own precise step.
- Owner approved the peet split. **Ears: base lines proposed.** Groove filter
  (sigma 4-7) read column by column >10 px inside the outline. Discarded on the
  way: cheapest-path search (followed the dark rim around the ears, lesson 5);
  spline extrapolation past the measured crease (plunged down the head's side);
  straight inner extension (ran along the whole dip). Final: right ear follows
  its crease (median 1.1 px off it) from the dip's rising corner (572.6, 272.3)
  to the outer side (717.6, 307.9); left ear from its outer corner (376.5, 287.1)
  through its faint crease to its step bottom (512.9, 275.8). Ear areas 5,262
  and 7,171 px². Awaiting owner (Q17).
- Owner: ears pixel by pixel like the eyes (notches, kinks, the base on the
  left; asymmetry fine). Measured: the smooth ear line was 0.8 px (median),
  up to 2.7 px off the photo's exact edge and rounded off real notches. **Fix:**
  `tools/ear_edges.py`: exact 50% edge (no blur), whiskers removed, 2 whisker
  roots bridged, smoothing <= 0.25 px RMS (0.19 px median / 0.88 px max from the
  raw edge); spliced over the top of the head with 8 px blends (joints < 8.5 deg
  over 2 px). First splice end sat just under the ear-base hook and kinked; moved
  to where the exact edge meets the old line (0.2 px). Ear bases re-anchored on
  real notches; the left base's v1 "crease" was the ledge's rim, so it now
  mirrors the right ear's measured crease (inferred). Nothing else moved: peet
  parts within 0.1 px², eye marks 0 px out, top batches clean. Tests: 16 pass.
- Owner: both ear bases a tiny bit lower; ears include everything down to the
  flat part. **Measured** the flat part (brightness profile averaged along each
  base; slope map): v2 sat in the groove of the crease; flat begins ~12-16 px
  lower (right ear) and ~14 px lower (left). **v3:** lowered 12 px in the middle,
  cosine ease to 0 at the inner corners (already at the flat dip), outer ends slid
  12 px down the outline. Tried and dropped: nearest-point outer end (left line
  cupped), extending along the line (overshot 26 px onto the head's side).
  Ear areas recomputed. Awaiting owner (Q19).
- Owner: v3's 12 px was too far ("more like 3px"); and the base on the left side
  of the orange ear (image left) wasn't covered. **Cause of the 12 px:** I let a
  brightness measurement override "a tiny bit" (lesson 13, METHOD 8b). **Found the
  uncovered base:** below the hook the outline runs straight at a steady -29 deg
  to (351.5, 311.8), then curves as the head's side; that shaded flare is the
  ear's base, cut off by v2 and v3. **v4:** both bases v2 + 3 px (eased to 0 at
  the inner corners), right ear's outer end 3 px down the outline; orange ear's
  outer part sweeps down the flare to (351.5, 311.8) (first try had a knee and a
  dip from a forced depth; redone as one gentle curve, max 0.9 deg/2 px).

## 2026-11-11 — Session 6: orange ear base v5
- Owner: green ear fine (approved). Orange ear: right side down a tiny bit more,
  left side ~3 px more. **Cause on the right:** v4's 3 px drop eased in over the
  first 30% of the line, so near the inner notch it was only 0-1.6 px below v2.
  **v5:** v4 lowered 3 px along its whole length, eased in over 14 px at the notch
  (6 px gave a 27 deg kink, 10 px 14 deg; 14 px 7.9 deg, like the other joins),
  outer end slid 3 px further down the outline to (348.6, 313.8). Inside the body.
  Awaiting owner (Q21).
- Owner approved the ear bases. Added `tools/split_ears.py` (reproduces the
  approved ear parts to within 0.05 px²) → `data/strands/parts_ears.json`.
- **Fluff step: the underfluff tuft.** The smoothed outline cut across the
  tuft's hanging spikes (5-6 spikes, 5-10 px). `tools/tuft_edge.py` traces the
  exact edge between the peet dividers' bottom ends (0.16 px median from the raw
  edge); spliced into the outline. `splice_precise` now takes the short way
  between the ends (was "the higher way", only right for the top of the head).
  Checked: nothing else moved (<= 0.25 px), peet and ear parts unchanged
  (<= 0.06 px²), dividers still end on the outline (0.14 / 0.46 px), tuft +92 px²;
  the two joins (~20 deg vs 5 before) checked at 16x: real corners, not kinks.
  Faint haze below the spike tips left for the owner (Q22). 16 tests pass.
- Owner: the haze below the tuft is the tuft's fuzz, part of the tuft, not to be
  forgotten when building him. Added `tools/tuft_fuzz.py` → `data/strands/tuft_fuzz.json`:
  band from the tuft's spike edge to where coverage drops below 0.10 (three levels
  tried, middle kept), smoothed (no stair-steps), tapered to zero over 10 px at each
  divider end (first try had a vertical wall at the right end and a jag under the
  hook spike). ~620 px², median 3.9 px deep. Not added to the tuft's solid shape.
  Added a "Build checklist" to PLAN.md and guide #10 to METHOD.

## 2026-11-11 — Session 6 (cont.): wisps, region 1
- Owner approved the tuft fuzz; stressed pixel-by-pixel precision for the wisps.
- Inventory: 129 hair-like pieces outside the body, fur band and tuft fuzz.
- `tools/wisps.py` + `tests/test_wisps.py`: sub-pixel strand tracer (profile fits
  every 1 px; centre within 0.17 px on a known synthetic hair after removing the
  known pixel + sampling blur from width/opacity), crossing-aware seeds from the
  skeleton, duplicate removal, classification. 18 tests pass.
- Region 1 (his left side, ear to cheek): first pass had two real problems found
  by looking at contrast-stretched pixel views: a trace ran along a fringe EDGE
  and jumped to a neighbouring hair (false S-bend), because a step looked like a
  ridge. Fixed with a ridge check (lighter on both sides) and a sharp-turn split.
  Halo along the fur edge (pieces 2, 63) is refused by the tracer (not hair-shaped).
  Result: 5 wisps, 6 whiskers (provisional), 2 lash bits (reserved), 1 fringe tip.
  Saved to `data/strands/wisps.json`; stopped for owner calibration (Q24-Q26).
- Owner: judgment calls make sense; make sure everything gets a classification.
- **Wisp step run over all of him** (`tools/trace_wisps.py`, ~2 min): 63 wisps,
  21 whiskers (provisional), 6 lash bits, 6 fringe tips, 15 blobs, 81 refused
  (halo). Every wisp viewed on contrast-stretched pixel sheets (B1-B5): all on
  real hairs, centred, bases into the fringe. Fixes on the way: tuft fuzz now
  beats the fur band below the peet line ("peet & tuft fringe" for the rest);
  two long faint eyebrow whiskers had been labelled lashes (opacity 0.38 < 0.40)
  → very long straight hairs are whiskers at any opacity; the rogue wisp above
  his right eye had been labelled a lash and was split by a whisker crossing →
  owner-guided join, checked against the pre-bridge outline bump.
- **Accounting:** started at 756 unclassified px (a band of side-by-side
  whiskers in the left fan, hair bases/tips at junctions, a faint fringe halo);
  rules: touching a hair → that hair (recorded per hair); touching the fringe →
  its halo; near a hair (<= 20 px) → nearest. **Now 0 unclassified.**
- **Next:** owner bulk review of wisp sheets; then whiskers (incl. side-by-side
  whiskers in the left fan, crossings, and the 4 borderline wisps, Q27).
- Owner: whiskers are light; dark hairs are probably dark eye fur, not whiskers.
  Measured each traced hair's colour (unmixed from the white background): all
  ~140-210 of 255 (whiskers 142-206, the six borderline 141-196); the spread is
  mostly shadow (his left side) vs light (right side). My earlier "dark" meant
  opacity; corrected. The six stay wisps (no change). Colour cue + shadow caveat
  recorded for the whisker step (METHOD guide #13, lesson 13b).

## 2026-11-11 — Session 6 (cont.): whiskers, part 1 (outside the outline)
- `wisps.fit_multi/extend_whisker/retrace_whisker` (up to 3 side-by-side ridges,
  coasting through crossings), synthetic test (stays on its whisker 3 px from a
  neighbour, through a crossing); `tools/trace_whiskers.py`.
- Found the fan's thick line is 2-3 whiskers sharing a root (darkness doubles at
  B4-S12's tip, rises again at B4-S15's join). Fixes on the way: a join rule first
  joined a whisker's TIP (wrong) → root ends only; first shared fit put all three
  on one line (red halo, too wide) → fit exactly N whiskers with fixed widths;
  then lines swapped/crossed → fixed no-crossing order. Result: fan residual
  0.110 → 0.066 (S12), centres separated, no crossings, bends <= 7 deg.
- 2 fine hairs beside whiskers traced (wisps). Accounting: 0 unclassified.
- All 21 whiskers viewed (full length + root pixel zoom). Questions Q29-Q31.
- **Next:** whiskers part 2: the whiskers lying over his face inside the outline.

## 2026-11-11 — Session 6 (cont.): whiskers, part 2 (over his face)
- Photos used as references of him: `data/photos/anchor_front.webp` (the only one).
- Tried first: a step-by-step tracer from each whisker's root. It returned 0 points
  for every whisker; the cause was its "left the body" stop rule firing at the
  first step (root ends lie just outside the outline). Fixed, it then ran off each
  line where the whisker bends onto his cheek (lesson 15). Dropped it.
- Built `tools/face_whiskers.py`: whole-path search (dynamic programming over
  smooth arcs) on a local-contrast map; acceptance by running contrast with
  hysteresis (3.5 to accept, 2.5 to follow); change-point ends; per-px Gaussian
  fits on the photo + least-squares spline. Fixes on the way: one dark blob (his
  eye mark) pulled a path → per-point contrast capped, eye margin 50 px; paths
  ran along his outline's dark edge → the outline band (12 px) is off limits once
  past the entry; two whiskers ran onto one face line → the stronger keeps it.
  Synthetic tests (`tests/test_face_whiskers.py`): faint curved line on fur-like
  speckle, 0.15-0.25 px along the line, ends within ~2 px; plain fur gives nothing.
- Result: 7 face whiskers (5 continuations, B2-S02 linked by position, FW-01 face
  only), 5997 px marked WHISKER (weight 0) over the body; 7 whiskers with no
  visible face part; 8 fainter lines listed, not classified. Every line viewed at
  full resolution on the contrast-stretched photo with guides either side: each
  sits on its line. The lines are only 5-12 grey levels deep, about the size of
  the photo's compression blocks, so ends and the fainter lines are judgment.
- Tests: 24 passed. `check.py` does not exist yet (PLAN.md: not built), so no
  match is claimed.
- **Next:** owner review of face whiskers (Q32-Q35) and the earlier sheets; then
  the separate precise steps the owner listed (ears' pixel tweaks, lashes/eyes,
  whisker pads, mouth and nose), then the head/undercarriage split.

## 2026-11-13 — Session 6 (cont.): face whiskers, second pass (owner's review)
- Owner: "the inferred whiskers don't go for the full length, and you missed
  several whiskers along the way, but the method is solid".
- Photo used as reference of him: `data/photos/anchor_front.webp` (the only one).
- Causes found: (1) searches only started at his outline or known roots and the
  line had to be visible within 64 px of the outline; (2) a whisker's end was set
  where it fell to half its own typical strength; (3) lines found from inside his
  cheek were followed only the way the search went; (4) when one line was found
  twice, the better-scoring but shorter find won. Lesson 16.
- Fixes (tools/face_whiskers.py): cheek-wide starts (6 x 69 x 2 searches, joined
  through each start); end = change point against 1.17 x the local fur speckle
  (fur on his face only), calibrated on his forehead (plain fur, no whiskers);
  longest find kept; face-only names stable across runs; every face whisker runs
  outline -> nose; a linked whisker keeps its link when a longer find wins.
  Bugs fixed on the way: a zero-length path crashed the line measurement; the
  fur-speckle box took in the dark fur band (FW-01 collapsed to nothing).
- Result: 9 face whiskers (was 7): FW-02, FW-03 new; B4-S02 +23 px, FW-01 +17 px,
  others unchanged or a little longer; no whisker shorter than before. 7746 px
  marked WHISKER (weight 0). 13 faint lines numbered C01-C13 (not classified).
  New lines checked at 5-7x on the photo: each sits on its line.
- **Stopped on "full length" (rule 5).** Tried, on the traced ends: follow on
  while the 24 px running contrast >= 2.5 (0 px gained); let it bend faster (the
  bend was found, but it stays at fur level); follow the faintest evidence with
  no cost (wandered, crossed whiskers, overshot the pad); extend each whisker's
  own arc (curled away or crossed); test against side-by-side copies, and against
  identical searches started 12-30 px beside it (margins 0.01-0.16: noise). The
  continuations are visible to the eye but not separable from fur by these
  measures. Options for the owner in Q36.
- Tests: 24 passed. `check.py` does not exist yet (PLAN.md: not built), so no
  match is claimed.
- **Next:** owner's choice on Q36 (full length) and answers on C01-C13 (Q35).

## 2026-11-13 — Session 6 (cont.): face whiskers, third pass (the line view)
- Owner: "recalibrate the views you're using to try and increase the contrast? Use
  a different method of highlighting them ... I don't wanna leave a single whisker
  unaccounted for." Photo used: `data/photos/anchor_front.webp` (the only one).
- Measured on the 9 traced face whiskers vs the fur beside them: colour channels
  and colour differences do not help (whiskers differ from fur only in
  brightness). Long thin line filters do: 12 scales tried, best 2 px across x 14 px
  along (whisker/fur 2.3 vs ~1.3); restricting to the whisker direction field
  (smoothed from traced whiskers) removes fur streaks crossing them.
- New `tools/whisker_lineview.py` (part 2b, run by face_whiskers.py): the same
  whole-path search in the line view; extensions of traced whiskers; new
  candidates with a side-by-side test and photo fits; one-by-one verdicts (judgment
  calls, in the tool). Test `tests/test_whisker_lineview.py` (finds a faint curved
  whisker, ignores a darker streak crossing the whisker directions).
- Result: 12 face whiskers (was 9), 14044 px WHISKER (weight 0); 6 whiskers longer
  (B5-S17 +125 px); FW-04/05/06 new (= the old faint lines C01/C04/C05, found
  independently); inferred links mostly replaced by seen lines. Earlier parts moved
  median 0.02-0.15 px (up to 1.7 px only at the old, least certain ends). All new
  and extended lines viewed at 3-6x on the photo: each sits on its line.
  7 candidates L01-L07 for the owner (Q35). Lesson 17.
- Tests: 25 passed. `check.py` does not exist yet (PLAN.md: not built), so no
  match is claimed.
- **Next:** owner review (Q32-Q37), especially L01-L07 and any whisker still missing.

## 2026-11-14 — Session 6 (cont.): face whiskers, fourth pass (rigour, colour/contrast)
- Owner: L01-L07 are all whiskers (then: L05 and similar grey areas go to a new class,
  "uncertain: owner sorts manually"); "a lot of them are missing segments ... be more
  rigorous ... look for fainter traces ... try other combinations of color and contrast".
  Photo used: `data/photos/anchor_front.webp` (the only one).
- Colour/contrast tested on every known face whisker vs fur (19 views + best RGB mix):
  colour carries no whisker signal; contrast evened out (12 px) + a longer filter is
  best on the faintest parts; combined view adopted (AUC 0.969 on the faintest quarter).
- New `tools/whisker_fulllength.py` (part 2c) + `tests/test_whisker_fulllength.py`.
  Fixes found on the way: extension pieces were attached without checking they continue
  the whisker's direction (B5-S17 folded back on itself; FW-10 turned sharply) → direction
  and bend checks (also in part 2b); sweep pieces had skipped the side-by-side test →
  same test for all; the test's bar (0.5) and the follow's cost (1.5) were hand-set and
  both too loose (fur passed 10%; 87 px overshoot in a synthetic test) → calibrated on
  plain fur (bar 0.94 = fur's 95th pct; cost 2.5). Lesson 18.
- Result: 18 face whiskers, 18194 px WHISKER (weight 0); confirmed extensions +16/+14/+32
  px. 13 grey areas for the owner (L05, L08-L19), bold cyan on the sheets. A container
  restart killed one run; rerun from the caches, data from the killed run not used.
- Tests: 27 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner sorts L05, L08-L19 (Q35); any whisker still missing (a rough mark is enough).

## 2026-11-14 — Session 6 (cont.): review sheets for the grey areas
- Owner: "help me discern these by showing a few views of each of them, both with this
  view and his base image". Photo used: `data/photos/anchor_front.webp` (the only one).
- New `tools/candidate_sheets.py`: one sheet per uncertain candidate (L05, L08-L19) +
  one PDF (`docs/images/candidates/`). Each: locator, photo as it is, photo with brightness
  stretched in true colour, contrast evened out, line view; unmarked + marked; test result;
  my read (not a decision). All 13 sheets looked at; reads in the tool (READS).
- Fixes found on the way: (1) the stretched-photo panel first invented colour (channels
  stretched separately, then together); now brightness only, true colour added back.
  (2) Lines on their own had been scored with an older side-by-side test that counted
  neighbouring whiskers as "beside" (L11 between B2-S08/B2-S16); every candidate is now
  re-tested the same way; a candidate with no fair comparison is "untestable", not a
  number. Rechecked: L09 +1.52, L10 +1.19 beat the fur bar; L17 +0.89, L19 +0.85
  just under; L11 untestable; L05 +1.81 (edge of the fur band, which the test also
  rewards). Whiskers unchanged (18, 18194 px). Lesson 19.
- Tests: 27 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner sorts L05, L08-L19 with the sheets (Q35).

## 2026-11-14 — Session 6 (cont.): the owner's whisker rule; is this all of them?
- Owner: all the grey areas are whiskers; continuations are part of the same whisker; the
  rule: whiskers come from his whisker pads, point to them, and are straight; faint ones are
  never boosted and never forgotten. Photo used: `data/photos/anchor_front.webp`.
- Applied: L05, L08-L11 -> FW-13..FW-17; L12-L19 joined (matched by where the piece is, not
  by name). Bugs on the way: whisker names shifted between runs (an owner-confirmed piece
  missed its whisker) -> names now stable against the saved data; FW-12's joined piece
  wandered into a dark fur patch (S-bend) -> every owner-joined whisker refitted as one
  gentle arc (photo fits 0.7-1.5 px from the arcs; FW-12 2.7 px).
- 23 face whiskers, 27891 px WHISKER (weight 0), no grey areas left.
- New `tools/whisker_pads.py` (completeness by the rule): pads at (504, 695) and (661, 702);
  a scan of every straight line pointing into a pad finds no untraced line at the normal
  level (the one hit on the left is B5-S17's own arc), 3 + 1 at a fainter level, where
  control lines through the same fur find 20 + 8, so nothing stands out from fur. What is
  still open is parts, not whole whiskers: roots into the pads (Q36), and outside/face parts
  that line up but aren't joined (Q38).
- Tests: 27 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner on Q36 (roots into the pads) and Q38 (joins); then the separate precise
  steps (ears' tweaks, lashes/eyes, whisker pads, mouth and nose).

## 2026-11-14 — Session 6 (cont.): every whisker pad to tip
- Owner: examine the junctions individually (the pictures are hard to read); whiskers don't just
  cut off; trace them to the pads now. Photo used: `data/photos/anchor_front.webp` (the only one).
- Junctions measured one by one (`docs/WHISKER_MAP.md` has every decision and its numbers): one
  arc through both pieces (0.1-0.8 px = same whisker; 2-10 px = not), darkness (a stretch carrying
  two whiskers reads ~2x), direction. New links: FW-03 = B2-S20 + the 'loose' B2-S29 (0.28 px
  across a 45 px invisible stretch); FW-07 = B4-S13 (0.09 px); FW-04's tip = B4-S06; FW-16 =
  W-F01; B4-S01 shares B4-S02's face line; FW-02 shares B5-S17's root stretch (2.8x dark);
  FW-13 shares B2-S02's root stretch (flagged).
- Pads: nose, philtrum and mouth measured from the photo; working pad outline = upper lip under
  each nostril wing, raised to where 90% of the whiskers point (the first, unraised outline made
  most paths funnel into one corner: whiskers point a little above the wing end).
- New `tools/whisker_chains.py` (+ `tests/test_whisker_chains.py`): 28 pad whiskers, each one line
  pad to tip, inferred stretches labelled; inferred paths keep each whisker's own bend (26 of 28
  reach the pad on their own bend); FW-13 and FW-14 flagged (would need more bend than any whisker).
  Bugs on the way: 4 px sampling of pad points made a 15 px reach look like a sharp bend
  (FW-15: 147 px detour) -> follow its own bend to the exact crossing first; a seen end already at
  the pad got a 176 px loop (B5-S17) -> nothing inferred at the pad; sheets cropped B2-S29 off.
  Regression found by diffing runs: the arc refit ran before following ends (FW-12 lost 80 px)
  and renamed FW-12 -> refit last, names follow the owner's L-numbers. Lesson 20.
- Tests: 31 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner review (Q37-Q41); then the separate precise steps (whisker pads, mouth and nose,
  ears' tweaks, lashes/eyes).

## 2026-11-14 — Session 6 (cont.): his pads are the whole raised muzzle
- Owner: the pad outline was too narrow; it should encircle the whole raised "mouf" area from the
  mouth up to the nose; that whole area has whiskers. Photo used: `data/photos/anchor_front.webp`.
- Looked at the muzzle as a shape: shading at bulge scale (6-40 px) shows the raised area and the
  crease where it turns away. Traced it as one closed ring (rays from the middle of the philtrum,
  stays in the shading dip, changes radius smoothly, never through the nose), smoothed to a
  sub-pixel curve; split at the philtrum into the two pads. Synthetic test (follows a crease at
  r 150 to within 4 px median, encloses the nose).
- Whiskers re-traced to it: 25 of 28 reach their pad on their own bend; inferred to-pad stretches
  much shorter; FW-14's doubt resolved (reaches the muzzle in 44 px); FW-13 still flagged.
  Lesson 21. Pads picture: `docs/images/whiskers_full/pads.png`.
- Tests: 32 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner review of the pads (Q39) and the whiskers (Q37, Q40, Q41).

## 2026-11-14 — Session 6 (cont.): pads, third try (follow his mouth around and up)
- Owner: the muzzle outline still didn't follow his pads; then (stopping a colour-saturation
  attempt): "Just follow the edges of his mouth around and up ... look at the big perspective."
- Looked at his whole face at normal size. New outline (`whisker_chains.measure_muzzle`): the lip
  line traced from the middle of his mouth outward until it fades into fur (to x 405 and 709),
  round each side and up to the nostril wing tips, along the bottom of his nose; one smooth
  sub-pixel curve; split at the philtrum. Test: synthetic lip line followed to median < 1.5 px.
- Whiskers re-traced: 19 of 28 reach a pad on their own bend; the upper whiskers bunch at the
  nostril-wing corner (question Q39); FW-13, FW-14 flagged. Lesson 22.
- Tests: 32 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner review of the pads (Q39) and whiskers (Q37, Q40, Q41).

## 2026-11-14 — Session 6 (cont.): whiskers, final cleanup
- Owner: the pad outline is "pretty good"; overview of everything left, clean up, find whiskers that
  are one, show what's uncertain, then move on. Photo used: `data/photos/anchor_front.webp` (the only one).
- Inventory: nothing unaccounted (21 outside pieces, 23 face parts, 4 reclassified outside pieces).
- Checks: no two whiskers' seen parts line up end to end; overlaps are filled-in roots converging near
  the pads, one crossing (FW-16 / B2-S02), and the declared shared lines.
- Fixes: FW-02 / FW-13 end at his outline instead of taking over B5-S17's / B2-S02's outside part
  (darkness tapers, no step; lesson 23); inferred roots may not cross his nose; sign bug in the inward
  continuation of whiskers with hidden face parts (lesson 24, test added); eyebrow whiskers completed to
  his brow; final status for faint lines C01-C13 (C03 fur; C06, C08, C12 for the owner); dead code removed;
  whisker_pads.py's points renamed "convergence_points" (not the pad outline).
- Result: 28 pad whiskers + 8 eyebrow whiskers, each continuous; 21 of 28 reach their pad on their own
  bend. Uncertain items on one page: `docs/images/whiskers_full/unsure.png`.
- Tests: 33 passed. Completeness scan rerun: no untraced line pointing into a pad stands out from fur (the one hit lies across B5-S17's own curve). `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner on Q37, Q40-Q42; then move on (owner's choice of next part).

## 2026-11-14 — Session 6 (cont.): owner's whisker answers applied
- Owner: C06, C08 not whiskers; the rest are; keep the non-whiskers as "Bnuy Perturbances" (BP); bends
  are fine (whiskers bend, less than fur); FW-14 may be two whiskers; didn't understand Q41.
- FW-14: the trace was S-shaped (level, then 25 deg steeper). Split where the two straight parts cross;
  the level part carries on past the joint on its own bend and beats the fur beside it (+1.31 at 80 px,
  measured with copies on the steeper line left out); the steeper part carried back shows nothing
  (-0.42) -> FW-14 (level) + FW-19 (steeper, sharing the outer stretch). A first follow slid onto the
  steeper line (the stronger line pulls a flexible search): measured straight / own-bend instead.
- C12 -> FW-18 (extended on its own bend while it beats the fur beside it). C03/C06/C08 -> BP-01..03.
- 30 pad whiskers + 8 eyebrow whiskers; 23 of 30 reach their pad on their own bend. Close-ups of the
  new and odd ones: `docs/images/whiskers_full/unsure.png`. Q41 re-asked in plain words.
- Tests: 34 passed. `check.py` does not exist yet (PLAN.md: not built); no match claimed.
- **Next:** owner on Q40 follow-up (FW-19) and Q41; then move on.

## 2026-11-14 — Session 6 (cont.): whiskers closed
- Owner: a whisker reaching the edge of his face goes past it, then "either goes backwards or stays with
  the fluff"; FW-19's curve is fine (a consistent curve a whisker could make).
- Checked the eight such whiskers: none carries on straight into the fringe (straight line no darker than
  the fringe beside it), which fits. Outer ends relabelled; build checklist (PLAN.md) updated, including
  the Bnuy Perturbances.
- **Whisker step done:** 30 pad whiskers + 8 eyebrow whiskers, continuous root to tip; BP-01..03 kept.
  Left to later steps: pad roots move with the pad step; eyebrow roots (B1-S07, B5-S06) with the eye step.
- **Next:** the owner picks the next part (open per plan: ears' pixel tweaks, lashes/eyes, whisker pads,
  mouth and nose, head/undercarriage split, then the 3D build).

## 2026-11-15 — Session 6 (cont.): body parts: Head / Intermediate Bnuy / Undercarriage
- Owner chose the head/undercarriage split next, in this session; then: three parts, not two. The head ends
  at "that dark line under his mouth that goes up through his cheeks diagonally to his edge"; the lower
  boundary (the fold under his chin) is the undercarriage's. Photo used: `data/photos/anchor_front.webp`.
- Looked at the whole body first (photo, evened shading, fur roughness, bulge-scale shading). Measured
  profiles: chin bulge y ~900-960, fold below it y ~1030-1050, fur roughness doubles below the fold.
- Head line: a "darkest curve to the outline" search hugged the shaded sides of his face (the darkest-path
  trap, rejected); a step tracer on bulge shading climbed at its slope limit (rejected). A view showing only
  creases slanting up and out from the mouth corners shows the cheek creases; followed from each corner.
  Two bugs on the way: the carried-on part copied a short flat stretch (went level), then a 5 px dip made
  the "diagonal" point downward (crossed the fold) -> seen part = from the lowest point near the corner to
  the highest point the crease reaches; carried on in that diagonal's direction.
- New `tools/body_parts.py` (+ `tests/test_body_parts.py`), proposal pictures `docs/images/body_parts/`.
  Owner review: Q43.
- **Next:** owner on Q43; then the head / intermediate / undercarriage become the approved parts.
- Owner: agrees with three parts (head slick and short, undercarriage thick and rough, intermediate the
  slow transition); move the middle of the head line down under his mouth (it split the lip in two), no
  bump up in the middle; nose, under-nose cheeks and pads all in the head. Done: one gentle line from just
  under each mouth corner (where the dark band under it fades halfway); pads clear it by >= 13 px. Brightness
  profiles show no sharp lower-lip edge; the line sits where the mouth's shadow levels out into chin fur.
- Owner: two small changes. (1) The cheek line "goes up just a tiny, tiny, tiny bit too high on his right
  side - ideally, mirror the line on the left on the right". Read as the picture's right (the higher one,
  meeting his edge at y 647 vs 667); stated to the owner to correct if meant the other way. The
  picture-right cheek line is now the picture-left one mirrored. First try (a plain mirror from the point
  under the right mouth corner) still met his edge 13 px higher (y 654): his face is tipped a few degrees
  in the anchor photo (right nostril wing 16 px, lip corner 22 px higher), so that start point is 28 px
  higher. Now that 28 px is taken up gently along the cheek and the shape is stretched across to his
  edge: both sides meet it at y 666.6. Labelled owner-guided; the legend says so (it was drawn solid
  under a legend saying solid = seen). (2) "His left peet": the undercarriage drifted into the grey peet.
  Cause: the region code used only the approved peet line, which stops at x 785, short of his edge, so
  910 px inside the approved peet parts (`data/strands/parts_peets.json`) were coloured undercarriage.
  Fix: the approved peet parts always count as peets & underfluff, and the peet line is carried on to his
  edge at both ends. Re-checked both peets: 0 px of head / intermediate / undercarriage inside either;
  318 px of peets & underfluff lie just beyond the parts (the carried-on line).
- Same cause, re-checked everywhere it could apply (every approved part against the new map): the
  approved ears (`data/strands/parts_ears.json`) were coloured head, 7878 + 7262 px, out of sight above
  the pictures' crop. Fixed the same way (approved parts win; ears now their own colour, green), plus a
  1 px sliver along the ears' sides (106 px inside his body outline but just outside the ear polygons,
  above the ear bases: the two approved outlines differ by a pixel there) given to the ear it touches.
  The tool now counts every approved part's pixels against the map and stops if any carry another label
  (all 0; recorded in `body_parts.json` checks) + a test for that check. The overview picture now shows
  his whole body, ears included. Pixels now: head 332228, intermediate bnuy 148776, undercarriage 100173,
  peets & underfluff 41248, ears 15256. Pads clear the head line by >= 15.3 px. Tests: 37 passed.
  Checked at full size: both cheek ends on one level guide (2x); both peets close up (photo beside tint,
  3x); both ears' edges pixel by pixel (6x). Photo used: `data/photos/anchor_front.webp`.
- Owner: two more changes, nothing else. (1) Under his mouth the line still rose to the picture's right:
  "keep that flat, and then connect it back to the diagonal, so that his head boundary is symmetrical".
  Now the whole head line is the picture-left half mirrored about one upright line (x 553.7, halfway
  between the two places it meets his edge at y 666.5), level under his mouth at y 895.9; the earlier
  tilt allowance is gone. Mirror mismatch <= 0.6 px; pads clear it by >= 21 px. (2) "Connecting his
  little ears with a tiny strip between them ... kinda like his peets" (owner has a reason, later): the
  top of his head between the ears, his outline's inner 4 px, ear to ear, coloured with the ears (300 px).
  Checked at full size (mouth 2x with axis and level guides; ears 4x, pixel edges). Pixels: head 338816,
  intermediate bnuy 141888, undercarriage 100173, peets & underfluff 41248, ears + strip 15556. Approved
  parts: 0 px leaked. Tests: 37 passed. Photo used: `data/photos/anchor_front.webp`.
- Owner: "just add the peets one to it, so we can have a fully mapped out image of his regions". The
  map now shows each approved peets-step part in its own colour: cream peet red, underfluff tuft teal,
  gray peet yellow (the peets picture's orange/purple/green are already head/undercarriage/ears here);
  grey is only the 318 px of fringe below the peet line beyond the parts. (That edit was interrupted
  by a misclick mid-run; it had been written in full, checked, then finished.)
- **Owner approved the three body parts** (Q43). Saved, frozen: `data/lines/body_parts_lines.json`
  (head line with its seen / inferred / owner-guided stretches, the fold, the ear strip). The tool now
  uses those lines exactly as saved and only compares its own recomputed lines with them (drift 0.01 px
  both); `data/strands/body_parts.json` status OWNER-APPROVED. Labels along the head line now follow
  position along it (they had flickered between seen and inferred where the smoothing strays a pixel).
  Pixels: head 338817, intermediate bnuy 141888, undercarriage 100172, ears + strip 15556, cream peet
  18825, underfluff tuft 5189, gray peet 16916, fringe 318 (1 px moved head/undercarriage: the saved
  points are rounded to 0.01 px). Approved parts: 0 px leaked. Tests: 37 passed. Checked at full size:
  whole map; peets at 2x with the photo above. Photo used: `data/photos/anchor_front.webp`.

## 2026-11-16 — Session 6 (cont.): every bit of him assigned
- Owner: "fix the remaining little grey areas, then once every little bit of him is assigned I can give
  proper advice". The grey (318 px below the peet line, outside the approved parts) was 10 pieces: one
  307 px wedge of dark side fur hanging down beside the gray peet's top-right corner, outside its approved
  edge -> undercarriage (it touches it); 9 single pixels between a peet part's edge and his outline (the
  same 1 px mismatch as at the ears) -> the part they touch (cream peet 7, underfluff tuft 1; one at the
  undercarriage junction -> undercarriage).
- Looking at full size found more of the same cause in another colour: 13 undercarriage pixels in a 1 px
  sliver between the peets and his outline (beside the cream peet, below the notch the peet line starts
  at) -> the peet part they touch (cream 12, gray 1).
- Whole-map check: inside his outline 0 px unassigned, 0 grey (the tool now stops if either is not 0);
  every colour is one piece, except 2 single pixels of underfluff tuft that are inside the approved tuft
  outline, at tips of its spiky lower edge thinner than a pixel. Approved parts: 0 px leaked.
- Pixels: head 338817, intermediate bnuy 141888, undercarriage 100467, ears + strip 15556, cream peet
  18846, underfluff tuft 5190, gray peet 16917. Tests: 37 passed. Checked at full size: the wedge and
  peet edges at 4x and the whole peet area at 2x (hard pixel edges, photo above).
  Photo used: `data/photos/anchor_front.webp`.
- One edit of mine reported success but never reached the file; caught because the result didn't change.
  Since then every edit is confirmed in the file and by its result.
- **Next:** the owner's advice, now that every bit of him is assigned.


## 2026-11-16 — Session 6 (cont.): 3D grounding, steps 1-3 (first pass)
- Owner: ground him in a real 3D space before any sculpting ("previous claude had nothing to anchor him
  in and I think that caused a ton of confusion"); the parts exist so every shape can be traced back
  between shots. The green strip joining his ears = the top of his head seen from above; the tuft between
  his peets = his belly. Logged in DECISIONS. Photo used: `data/photos/anchor_front.webp` (the only one).
- Checked first: one photo, no camera data (no EXIF), background removed (no floor/wall to measure).
- Step 1, the room: new `prince/space.py` (cm; floor y = 0; +X his left, +Y up, +Z his forward; origin on
  the floor under the front of his peets) and a pinhole camera (project, pixel -> ray, floor hits, orbit
  placement with the plan's yaw/pitch words). The unlogged draft `prince/camera.py` was reviewed and not
  used (orbit only, no lens model, no pixel -> ray). 8 tests pin every convention (his left shows on the
  picture's right, up is up, no mirroring, angles round-trip, pixel -> ray -> pixel exact); one caught a
  flipped cross product on the first run. PLAN's old axes (x forward, z up, from the draft) marked
  superseded. `docs/SPACE.md` defines the room.
- Step 2, landmarks (`tools/landmarks.py` -> `data/strands/landmarks.json`): 27, named by HIS side, each
  with part, picture position, how found, how sure, mirror partner, kind (fixed surface point or
  view-dependent). Eyes: an oval fitted to the eyeball's edge measured in 180 directions, robust to lashes
  and fur (his right eye 61% of directions kept, rms 0.68 px; his left 87%, 1.16 px); the top where the
  eyeball meets the lashes has no light-dark edge, so the centres are ±4 px and the eye step will draw the
  eyes properly. The eyes show as ovals (short/long 0.56 and 0.42): a depth clue for step 4. Found and
  fixed on the way: 3 false "peet marks" on his right peet (darker fur along its edge) -> marks must be
  well inside a peet; the gray peet's bottom point at its corner -> middle of its flat bottom; nostril
  wings ±3 px (their dark shape fades out). His left peet's two dark specks are kept as fixed marks.
- Step 3, rays (`tools/scene.py`): the anchor camera placed PROVISIONALLY from three named placeholders
  (26 mm-equivalent lens, his widest outline = 12 cm, nose seen 5 deg below level) -> 8.5 cm up, 15.1 cm
  in front, tipped 3.6 deg down (`data/cameras.json`). Every part as rays (`data/scene/anchor_rays.json`):
  his outline (1628 rays, by part, marked grazing), head line, fold, peet line, ear bases, every approved
  part's outline, every landmark; each ray lands back on its pixel to 0.006 px. Pictures
  `docs/images/space/room_behind.png`, `room_side.png`, `room_top.png` (rays end at one length, so no flat
  cut-out at their far end), and the room in 3D, interactive: `docs/space/room.html` (three.js r159, MIT,
  inlined; tested in headless Chromium: all four views and dragging, no errors; "Camera's view" puts the
  eye where the camera was and every ray shrinks to its pixel).
- Tests: 48 passed (11 new).
- **Next:** owner on Q44 (landmarks; the real numbers for the camera), then step 4 (camera from real
  numbers, how he faces from his symmetry), step 5 (depth lines).

## 2026-11-16 — Session 6 (cont.): the anchor camera, owner's memory; a wrong tilt stopped
- Owner on how the photo was taken: phone settings unknown, no more than six inches away, straight on, a
  touch below his eye level (looking level or very slightly up), background removed afterwards; he sat on
  a soft surface. (Shooting details kept general here: this repo is public.)
- I placed the camera from that with the aim point at the picture's centre: it came out tipped 12 deg
  down. The owner stopped it ("way too much of a down angle ... it is mostly just straight on").
  Cause: the picture was cropped, so its centre is not where the camera aimed (lesson 26); the lens guess
  had the same assumption. Nothing with the wrong tilt was committed: those files were restored to the
  last commit (the committed camera is still the earlier labelled placeholder).
- Kept: `prince/space.py` saves the camera's rotation to 10 decimals (8 left it 4e-9 from a pure
  rotation); the scene test's no-mirroring check allows 1e-7.
- Owner's method for step 4: fix the camera as it was (straight on, ~six inches, a touch below eye level),
  then determine how he is being looked at. Proposed: aim point at his eye height in the picture, lens as
  a range; his turn, tip and nod from his mirror pairs (eyes, nostrils, mouth and lip corners, ear bases,
  peets), head versus peets to tell his head tilting from the phone tilting; shown in the room for review.
- **Next:** owner's go-ahead on that, then step 4.

## 2026-11-16 — Session 6 (cont.): camera as the owner remembers it; how he is being looked at
- Owner: go ahead with the three things proposed (no step numbers: the owner read "step 4" as jumping
  ahead in the broader plan; it only meant these three). Photo used: `data/photos/anchor_front.webp`.
- 1. Camera fixed as remembered (`tools/scene.py`): level, tilted up 1 deg, 13 cm from his nose, his eyes
  0.5 cm above it, aimed at his face: aim point (548, 482) in the picture, not its centre (the picture
  was cropped, lesson 26). Lens: if a 26 mm-equivalent main camera, the smallest 3:4 frame centred on the
  aim point that holds the picture gives 1428 px: the shortest lens that fits (PROVISIONAL). Result:
  camera 6.5 cm above the surface, 12.8 cm in front; his nose 4.4 cm up; widest outline 7.5 cm at his
  nose's distance. Test updated to the owner's memory.
- 2. How he is being looked at (`tools/facing.py` -> `data/scene/facing.json`, `facing.png`): his
  left-right axis from 6 mirror pairs (the one direction in all six camera-pair planes). Head tipped
  5.2 deg, his left side up: solid (4.1-6.0 leaving any pair out; 4.7-5.6 with landmark wobble; 4.8-5.6
  across the owner's ranges). Head turned toward his left: pairs 9.0, eye ovals 5.5, nose right of the
  eyes' middle: direction solid; amount 5-9 deg, not firm (leaving one pair out: 1.6-15.6; mouth, lip
  corners and ear bases fit worst, misfit 2.2-3.6 deg vs eyes/nostrils 0.4). Body from the peets'
  lowest points (rough): 3.3 deg toward his right. Nod: needs depth, later. New test: a made-up head
  turned 7 / tipped 4 comes back exactly, with the right signs.
- 3. Shown in the room: still views rebuilt; the 3D page shows his head (blue) and body (red) directions.
  Found while checking the page at full size: its "Camera's view" and picture plane still assumed the
  camera aimed at the picture's centre (labels landed beside his eyes and ears) -> the page now uses the
  real aim point (off-centre lens); labels land on every feature, and the floor's horizon runs through
  his eyes, as a level camera at eye level should. Tested in headless Chromium: no errors.
- Tests: 49 passed.
- **Next:** owner review; his real size would fix the lens. Then depth lines (rough round shell).

## 2026-11-16 — Session 6 (cont.): his size from six inches
- Owner: "he was roughly 6 inches away from the camera ... you could use that to find his size"; check any
  measurement with "is this the size of a little fluffy rabbit?". Asked which step this was: the 3D
  grounding steps are now listed in `docs/SPACE.md` (1-4 done, 5 depth lines next, 6 new angles).
- Distance alone needs the lens (size = distance x how much of the view he fills, and how much of the
  view a pixel covers depends on the lens and the crop). Tabled his size for lenses from the shortest that
  fits (1428-1437 px) to 2x: only the shortest gives a little fluffy rabbit (12.4 x 10.6 cm at six
  inches); 1.15x already gives 10.3 x 9.2, 1.5x 7.3 x 7.1, 2x 5.2 x 5.4. So: distance 15.24 cm (six inches),
  lens = the shortest that fits (1437 px), no longer marked provisional. Camera 7.7 cm up, 15.0 cm in
  front; his size (rough): 12.3 cm wide, 10.5 cm to the top of his head, ear tips 11.3, eyes 8.2, nose
  5.1 (`his_size_estimate_cm`, new `size_estimate()` in `tools/scene.py`). How he faces is unchanged
  (tipped 5.1, turned 9.1 by the pairs). Docs: SPACE (steps list), DECISIONS (size check as a standing
  test), PRINCE_SPEC (his size), Q44, PLAN. Tests: 49 passed.
- **Next:** step 5 of the 3D grounding, depth lines, on the owner's go.

## 2026-11-16 — Session 6 (cont.): his size floor: an adult Netherland Dwarf
- Owner: 12.3 x 10.5 cm "would make him incredibly small. He's of a small breed, but he's not a juvenile.
  Go off of the measurements for a netherland dwarf as your floor". Looked up (web): adult Netherland Dwarf
  shoulder height 12.7-15.2 cm, length 19-23 cm, 0.9-1.1 kg, ears 5-6.4 cm (dimensions.com, Wikipedia; one
  outlier site's 33-50 cm length disagrees with the rest and was not used). No loafing height or width
  published -> floor: the top of his head >= 12.7 cm.
- At six inches only the camera's height on him and the lens change his size; the lens was already the
  shortest that fits, so the camera sits lower: the smallest drop below his eyes that reaches the floor is
  2.4 cm (between his eye and nose height; ~1.5 cm with a 24 mm lens). `tools/scene.py` now searches for
  it (`ND_FLOOR_TOP_OF_HEAD_CM`; the lens is passed through properly: a default bound at definition time
  had made a 24 mm comparison silently use 26 mm). Camera 7.4 cm up, 15.2 cm in front, lens 1237 px; his
  size (rough): 15.5 cm wide, 12.7 to the top of his head, ear tips 13.6, eyes 9.9, nose 6.0.
- How he faces, re-measured with this camera: head tipped 6.0 deg his left side up (5-7), turned 7.8 deg
  toward his left (eye ovals 5.7; direction solid, amount 5-9); body 3.5 deg toward his right (rough).
- The 3D page's text is now generated from the camera file (it had hand-typed old sizes). Tests: 49 passed.
- **Next:** owner review; then step 5 of the 3D grounding (depth lines) on the owner's go.

## 2026-11-16 — Session 6 (cont.): his size approved; what kind of rabbit he is
- Owner: "those numbers seem to fit him" (15.5 cm wide, 12.7 cm to the top of his head); no tape measure.
  Breed unknown, a dwarf: maybe half Dwarf Hotot, half Netherland Dwarf (or Hotot x Polish). Fluffier and
  rounder than a purebred Dwarf Hotot, less defined hotot eye rings, an even smoother face (the ridge
  between his eyes slopes gently down to his mouth), even less neck, even tinier ears. Recorded as identity
  features in PRINCE_SPEC and DECISIONS; camera file status: size approved.
- **Next:** step 5 of the 3D grounding (depth lines), on the owner's go.

## 2026-11-16 — Session 6 (cont.): he is him, no breed orthodoxy
- Owner: "I don't want you to adhere to breed orthodoxy for anything, or look up a breed and then adhere him
  to it ... just conceptualize him as him ... he is just a little round fluffy guy."
- Cause of the risk: when setting his size floor I had copied a breed's length, weight and ear length into
  the docs; the ear length (5-6.4 cm) is far longer than his tiny ears and could later have pulled him
  toward a breed. Re-checked every mention (docs, tools, tests, data): removed all breed details; the only
  outside number kept is the owner's floor on his overall size (top of his head >= 12.7 cm), named as such
  (`SIZE_FLOOR_TOP_OF_HEAD_CM`). PRINCE_SPEC "He is him" and DECISIONS rewritten to describe him, not a
  breed; METHOD item 24. Earlier PROGRESS entries are history and left as written.

## 2026-11-16 — Session 6 (cont.): step 5 of the 3D grounding, depth lines (first pass)
- Owner: "Begin." Photo used: `data/photos/anchor_front.webp`.
- Rule 1 kept: the shell (`prince/shell.py`) is parametric (two smoothly joined ellipsoids: body sitting
  into the surface, head with the measured turn/tip; 11 numbers) and his outline only measures it
  (`tools/depth_lines.py`: silhouette through the anchor camera vs his outline; ears, peets and tuft not
  scored; nose on the surface at six inches; head ends at his chin).
- Fit history (each looked at on the photo): 80% overlap with nonsense shapes -> cause: a traced hit read
  "on the edge" not "inside" (fixed: read 4 mm past the hit) and zero-start settings never moved (fixed:
  real first steps) -> 94% but a head egg running below the surface -> clip at the surface, head ends at
  his chin -> 91%, shell shifted sideways and unable to reach his chest's bottom -> body may sit into the
  surface (flat underside) -> **97.5%**, nose on the surface (0.03 mm), 4 starts agree. Lesson 27.
  Rough result: body 13.9 cm wide, top of his head 13.4 cm; the head/body join hit its tightest limit
  (0.5 cm): crisp, consistent with almost no neck. ASSUMED: as deep as wide (round).
- Lines: level rings every 1 cm, slices every 1 cm going back, midline, drawn through the anchor camera only
  where it can see them; the surface's 1 cm grid around him. From six inches the camera sees only the front
  ~5 cm of him (the 5 cm slice is at his outline). Views from his side, above, behind his shoulder, with his
  approved parts painted where the camera saw him (hatched grey where it could not); the shell and lines in
  the 3D page (rays now off by default).
- Bugs found on the way, each fixed with a test where it applies: integer start distance in the tracer;
  far views drew no lines (visibility traced only 60 cm); I misread the side view's highest point (checked:
  it is on top of his head, 5 cm behind his nose); an ellipsoid's exact centre read as surface (0/0).
- Tests: 54 passed.
- **Next:** owner review (Q45: how far back he goes; a side photo would measure it).

## 2026-11-16 — Session 6 (cont.): owner: the face is flat; two fixes; still flat in the middle
- Owner: "the resulting shape is very very flat ... you kept the actual part where depth was important flat,
  then just rounded out the back. Determining face depth ... from what we can see, is far more important."
- Cause: the shell was fitted to his outline only (lesson 28). Measured it: lighting the flat shell explains
  only 72% of his fur's brightness (corrected mask: only eyes, eye marks, mouth lines and his pink nose left
  out; his grey-blue chest kept, it had been wrongly dropped as "dark").
- Shell given its own head/body depths and a muzzle (`prince/shell.py`). Fit 1 (outline + shading + nose,
  eyes held out): squashed his body into a 4 cm slab, eye check worse (45/46 deg vs 56/65): not used.
  Fit 2 (outline + both eye directions + shading + nose, no part thinner than 0.9 of its width): outline
  97.3%, nose 0.8 mm, his right eye 55.9 vs 56.2 deg, his left 53.8 vs 64.9, shading 83% (vs 72% flat).
- Measured per feature (cm behind his nose, flat -> new): eyes 1.7-2.0 -> 2.4-2.6, top of head 2.6 -> 4.5;
  but nostril wings 0.3, mouth corners 0.0, chin 0.0, chest 0.2: **still flat in the middle**. Stopped
  (rule 5): from one straight-on photo how far back his chin and chest sit is not settled (a chest further
  back and bigger fits his outline as well; two equally good shading fits disagree about the light's
  direction). Pictures redrawn from fit 2 but not presented as right. Owner's call: Q46.

## 2026-11-16 — Session 6 (cont.): lights from his eyes; owner stopped the shell refits
- Owner: multiple lights (ceiling light, lamps); use albedo, shadows and the lights in his eyes; then: his eyes
  are clearly not flat, measure their actual angle instead of tuning the eye shape to fit the light.
- Done: each eye measured from its own outline as a bulging cap (`eye_geometry`): both the same shape (ball
  radius ~1.4x the opening), facing 62 and 71 deg from the camera. Its catchlight then shows a light per eye:
  two lights, both ~35 deg up, one on each side of him. Lit by those two fixed lights, the shell explains
  ~88% of his fur's brightness (one free light: 83%).
- Not fixed: the middle of his face is still flat (nostril wings, mouth, chin, chest within ~3 mm of his nose)
  in every refit. Cause: the shell's shape (two broad ellipsoids + a small muzzle) cannot make a nose that
  sticks out with the chin and chest set back, whatever it is fitted to. I kept refitting instead of saying
  so; owner: "stop, this is quite silly". `data/scene/shell.json` holds the last (two-light) refit; the
  pictures and 3D page are still from the previous (eye-direction) shell.
- **Next:** the owner's direction.

## 2026-11-16 — Session 6 (cont.): reading the light straight from his fur (owner: keep it simple)
- Owner: "You're making this too hard ... Look at the shading. Look at the albedo. Look at his little eyes.
  Then just narrow down where the light must be coming from." He is white all over, so his fur's brightness
  and colour are the light. Read directly (`docs/images/space/light_reading.png`; 4 x 4 grid over his fur):
  brightest and warmest at the top of his head and down his right side (197-198, red-blue +11); his left
  side's edge mildly warm; the middle of his face, his chest and belly darkest and bluest (109-124, -21 to
  -26).
- Lights: a warm main light above him on his right side (from the side: his face's middle, facing the camera,
  is not in it); a weaker warm light from his left; a dim cool fill lighting what faces the camera or faces
  down. His eyes agree: catchlights high in both eyes (lights above, ~35 deg up), each eye catching the light
  on its own side.
- For his shape: warm = his surface faces up or to a side; cool = faces the camera or down. The cool middle is
  narrow at his forehead and widens into his chest and belly: his front is round and curves under.
- **Next:** owner's call: read his face's depth directly from this (each spot's warm/cool and bright/dark
  says which way it faces; those directions add up into his shape).

## 2026-11-16 — Session 6 (cont.): one soft light, read from his outline (owner)
- Owner: navy blue blanket under him (some of the blue underneath); maybe one light at a shallow angle on his
  right, not two. Measured with no shape assumed: fur brightness (red, least touched by the blanket) just
  inside his outline vs the outline's facing direction: brightest facing up-and-toward-his-right (226),
  darkest facing down-toward-his-left (95, bluest, -13). One soft light from ~33 deg from straight up toward
  his right explains 94.3% (two lights 94.5%): one light. Eyes agree (catchlights high in both). The blue goes
  with the shade (facing down, toward the blanket). Front/back of the light: not from the outline; his face's
  dim middle says overhead and to his right, skimming across his face (owner: "very shallow angle").
- Bug found: the pink-nose filter (red - blue > 15) also dropped warm-lit fur on his right side, so earlier
  shading fits were missing part of his lit side; limit it to around his nose (not yet changed in
  tools/depth_lines.py: the shell refits are stopped).
- **Next:** owner's call: read his face's depth from his fur's brightness under this one light.

## 2026-11-16 — Session 6 (cont.): depth read from the light on his fur (NOT settled)
- `tools/depth_from_light.py`: light calibrated on his outline (one soft light, ~34 deg from straight up toward
  his right, explains 95% of his edge's brightness); depth read over his visible fur so each spot faces the way
  its brightness says; held by his nose at six inches, edge-on outline, smoothness on facing, a loose pull to
  the shell. A measurement, not the model.
- Run 1 overfit (smoothness effectively off; top of head 24 cm back; light solved as from behind): discarded.
- Runs 2-3: real depth in the middle at last (cm behind his nose: chin 1.7, chest 4.0, top of head 7.0; the
  flat shell had ~0, 0.2, 4.5). But lopsided: his right side reads nearer than his nose (right eye 0.75, left
  2.96), i.e. the light from his right is read as his face turning ~25 deg (pairs measured ~8). Holding his
  mirror pairs to the measured turn (run 3) did not fix it. Held-out eye check: fur around his eyes faces 76 /
  69 deg vs 56 / 65 from the ovals. **Not settled**; outputs `data/scene/depth_from_light.json`,
  `docs/images/space/light_depth*.png` are this run, kept for the record.
- Paused here: the owner is explaining why no extra angles of him are offered (the previous attempt).

## 2026-11-16 — Session 6 (cont.): depth approach scrapped (owner)
- Owner (after the reason no extra angles are offered: a rigid numbers method cannot cope with a rabbit that
  moves): "Literally everywhere. It's not a viable method." Shown what exists; then: "I dislike this. Scrap it,
  lemme think of another method."
- Removed (recoverable from git history, commit ac8e35a): `prince/shell.py`, `tools/depth_lines.py`,
  `tools/depth_from_light.py`, `tests/test_shell.py`, `data/scene/shell*.json`, `data/scene/depth_from_light.json`,
  `docs/images/space/depth_*.png`, `light_depth*.png`; the shell taken out of the 3D page. Docs marked scrapped
  (SPACE, PLAN, STRAND_PLAN, METHOD, Q45/Q46 closed, DECISIONS).
- Kept: room + camera (`prince/space.py`, `tools/scene.py`), his size (approved), landmarks, rays, his head's
  tilt/turn (`tools/facing.py`), the light read from his fur (`docs/images/space/light_reading.png`).
- **Next:** the owner's new method.

## 2026-11-16 — Session 6 (cont.): research: depth from one photo
- Owner: research the most objective way to discern depth from a 2D image; first, what is left (shown: the room,
  camera, size, landmarks, rays, his head's tilt/turn, the light from his fur; screenshots of the 3D room).
- Research written up in `docs/DEPTH_RESEARCH.md`: classic shape-from-shading is underconstrained on one photo
  (bas-relief ambiguity: exactly the flat / lopsided faces we got); the field now uses depth models learned
  from millions of real photos (Depth Pro, MoGe-2, Depth Anything 3; surface-direction models). Most
  objective available: several independent models, each put in the room through our camera and checked
  against what they were not told (his nose at six inches, his size, his outline, his head's tilt); agreement
  = measured, disagreement shown for the owner. Measurements only (rule 1). Feasible here on CPU (Hugging
  Face reachable; 4 cores, 15 GB memory).
- **Next:** owner's go to run the models.

## 2026-11-16 — Session 6 (cont.): visible depth from two models (owner's plan: invent nothing)
- Owner's plan: every area of him governed by exactly one photo (other areas from other photos later, no
  overlap); from this photo only what is visible; each ray cut at the measured distance; don't model him.
- `tools/visible_depth.py`: Depth Pro (Apple) and MoGe-2 (Microsoft) on the anchor photo, untouched; one distance
  per pixel of him (637,497 px); saved as `data/scene/visible_depth_<model>.png` (16-bit, 0.01 cm) + `.json`.
- Absolute distances are not trustworthy for this photo (no scale cues: background removed): his nose at 32 cm
  (Depth Pro, lens 2312 px) and 335 cm (MoGe-2, lens 1795 px); owner remembers ~15 cm. Cutting OUR camera's rays
  at a model's own distances would make him 29 cm (or 3 m) wide: each model's distances only fit its own lens.
- His SHAPE, scale-free (cm behind his nose / his width), agrees in the middle of his face: nostrils 0.02 / 0.02,
  chin 0.16 / 0.19, chest 0.29 / 0.29, eyes 0.36 / 0.27; both left-right symmetric. They differ toward his edges
  (widest edge 0.80 / 0.58, belly 0.74 / 0.47, top of head 1.25 / 0.59).
- Scaled to his approved width (15.5 cm), both models put the camera about 25-31 cm from his nose (Depth Pro 31.3,
  MoGe-2 25.0), not ~15 cm: they read weaker perspective than six inches would give. Owner's call.

## 2026-11-17 — Session 6 (cont.): each model's surface placed in the room with its own camera
- Owner, on the models' camera distance (25-30 cm, not six inches): "Maybe I misremembered. Either way I trust
  them." So each model is placed with ITS OWN camera (`tools/visible_depth.py`, now two steps: `--measure` runs
  the models; by default it only places them): its own lens and rays, straight on; one number per model so he
  is 15.5 cm wide (approved), shape untouched; up from the owner's memory (eyes 0.5 cm above the camera); the
  surface through his two peet bottoms, origin under their middle. Every point lies on its own pixel's ray
  (reprojection error ~1e-13 px). Nothing smoothed, filled, removed or merged.
- Caught before showing: (1) lesson 26 again inside the models (they assume the cropped picture's centre is
  straight ahead; "level" on that put the camera at his nose height): up now from the owner's memory (lesson
  29); (2) the new flat side/top chart was a mirror image (lesson 30), fixed; older pictures and the 3D page
  checked: they project through real cameras. (3) A sign slip in the tilt search (hit its limit), fixed.
- Results (cm): Depth Pro: camera 30.4 from his nose, 14.3 up; top of head 18.3, eyes 14.8, nose 11.0, ear tips
  19.7; peets 13.1 behind his nose. MoGe-2: camera 24.5, 12.9 up; top of head 16.7, eyes 13.4, nose 9.5, ear
  tips 18.0; peets 5.7 behind his nose. Peet bottoms level within 0.13 / 0.01 (free check). The cropped
  picture's centre is 5.6 / 7.1 deg below where the camera aimed (six-inch camera: 4.9).
- Seen from the side (`docs/images/space/visible_depth_side_top.png`): MoGe-2 looks like a rabbit sitting up;
  Depth Pro leans his face 13 cm out over his peets and pulls his outermost pixels far back (edge blend).
- **Open (Q47):** his approved width and height cannot both hold with the models' cameras (at 15.5 cm wide the
  top of his head is 16.7-18.3 cm, not 12.7). The 12.7 relied on the six-inch camera's assumption that his
  peets sit right under his face. Owner's call.
- 3D page (`docs/space/room.html`) rebuilt: each model with its own camera, his points coloured as the photo,
  his outermost 4 px on a toggle, camera's view per model (photo hidden), the six-inch camera kept, off by
  default. Tests: 56 passed (7 new, `tests/test_visible_depth.py`). check.py: does not exist (no match claimed).
- **Next:** the owner's answer to Q47 and their look at the two surfaces; then the next photo's areas.

## 2026-11-17 — Session 6 (cont.): the two models compared; MoGe-2 it is (owner)
- Owner: "compare them both. Personally, I think it is very obvious which one looks more like a rabbit."
- Overlaid in the same views (`docs/images/space/visible_depth_compare.png`, from `tools/visible_depth.py`),
  both 15.5 cm wide, cm behind his nose (MoGe-2 / Depth Pro): chin 2.6 / 2.2, chest 3.7 / 4.0 (agree);
  eyes 4.4-4.7 / 5.8-6.1, top of head 8.4 / 14.3, belly 6.1 / 10.3, peets 5.7 / 13.1, ear tip 10.0 / 17.5;
  lowest point -0.1 / -1.1 cm (4 px inside his outline), deepest seen 11.7 / 27.2 cm (edges: 12.3 / 43.7).
  MoGe-2 sits up like a rabbit; Depth Pro is a forward-leaning wedge. **MoGe-2 used from here on**; Depth Pro
  set aside (kept, off by default in the 3D page). Logged in DECISIONS; Q47 (b) answered, (a) open for MoGe-2.
- Tests: 56 passed. check.py: does not exist (no match claimed).
- **Next:** the owner's call on his size (Q47 a): 15.5 cm wide (top of head 16.7) or 12.7 tall (11.8 wide).

## 2026-11-17 — Session 6 (cont.): his size from the model (owner)
- Owner (Q47): "I agree with whatever the model says. If the model says so then I agree."
- MoGe-2 cannot tell his real size from this photo (alone: 2 m wide, 3.35 m away; no background), so his
  approved width stays the one size number; the rest is the model's: **15.5 cm wide, 16.7 cm to the top of his
  head, eyes 13.4, nose 9.5, ear tips 18.0; camera 24.5 cm from his nose, 12.9 cm up**. Above his adult floor
  (12.7). The six-inch camera's size numbers marked superseded (DECISIONS, SPACE, PRINCE_SPEC, PLAN; Q47 closed).
- No code or data changed (the placement already used the approved width). check.py: does not exist.
- **Next (owner's go):** make MoGe-2's camera the room's camera for the anchor photo (`data/cameras.json`), so
  his outline, landmark and part-line rays and how he faces are all worked out from the same camera as his
  surface (today they still come from the six-inch camera).

## 2026-11-17 — Session 6 (cont.): the room's camera for the anchor photo is the depth model's (owner)
- Owner: "Yes" to making MoGe-2's camera the room's camera. `tools/scene.py` now takes `anchor_front` from the
  depth model's placement (`data/scene/visible_depth_moge2.json`); the six-inch camera is kept in
  `data/cameras.json` as `anchor_front_six_inches_superseded`. His outline, landmark and part-line rays
  (`data/scene/anchor_rays.json`, reprojection 0.006 px), the room pictures and how he faces were redone with it,
  so everything for this photo shares one camera. `tools/visible_depth.py` reads his widest row from his outline
  (no camera needed), so the two tools do not feed each other in a loop.
- How he faces, with this camera: tipped about 5 deg, his left side up (solid, 4-6); turned toward his left
  (direction solid; amount 5-13 deg: mirror pairs 12.7, eye ovals 5.3; not settled); body about 4 deg toward
  his right. Its "5-9 deg" summary had been written in by hand: now computed. The facing picture's header was
  cut off at the right: split into lines; its top view widened to show the camera at 30 cm.
- 3D page: one room camera (MoGe-2's) with its outline / landmark / part-line rays and the facing lines (now
  drawn at his measured eyes and peets); Depth Pro set aside, off by default; the six-inch camera off the page.
- His size stored to 2 decimals (top of head 16.65: it had shown as 16.6 on the page and 16.7 in the docs).
- check.py: does not exist (no match claimed).
- **Next:** owner's look. Possible later: read his head's turn and nod from his measured surface (it could
  settle the 5-13 deg).

## 2026-11-18 — Session 6 (cont.): his head's turn and nod, read from his measured surface (owner)
- Owner: "Yes, go ahead" (read his head's turn and nod from the measured 3D points). `tools/facing.py`
  `from_surface()` reads MoGe-2's room points (`tools/visible_depth.py room_points`): mirror pairs in 3D (eyes,
  nostril wings, lip corners; mouth corners and ear bases left out, with reasons), the way each eye faces (a
  plane through its measured surface inside 0.7 x its oval, steady from 0.5 to 0.9), his nose against his eyes
  less what his tip does; landmarks wobbled. Photo-only reading kept as `head_photo_only` (superseded).
- Result: **tipped 4.8 deg** (his left side up; 3D pairs 4.0-5.9, wobble 4.1-5.6; photo alone 4.9: agree).
  **Turned 0.5 deg toward his left** (readings -3.2 to +2.2, wobble 0 to 1.1): square to the camera. The
  photo-only 5-13 deg came from his tip being read as a turn (DECISIONS lesson 31). Body still ~4 deg toward
  his right, so on his body his head turns ~5 deg toward his left. **Nod**, as measured slopes: eyes-to-nose
  line 40 deg below level, nose-to-chin 46, eyes face ~15 deg up (left 17, right 12). A plane through the
  front of his face was tried and not used (round muzzle: depends on the window).
- Caught before showing: the 3D pairs first gave a 19 deg tip (a raw point difference handed to a helper that
  needs a unit direction); fixed; every other caller checked (all unit). The set-aside Depth Pro was looked at
  only as a cross-check (eye facing +4 to +7, eye pair +3.3): not used.
- `docs/images/space/facing.png` and the 3D page redrawn (head axis now the measured one). Tests: 58 passed
  (new: `tests/test_facing.py::test_head_read_from_his_measured_surface`). check.py: does not exist.
- **Next:** owner's look; then whatever the owner picks.

## 2026-11-18 — Session 6 (cont.): where we are; small parts deferred (owner)
- Owner asked where we are: 3D grounding is done for the anchor photo (steps 1-5); step 6 (another angle) waits
  for the owner's next photo. Two stale status lines fixed (SPACE steps 4-5, PLAN 3D grounding).
- Owner: "The remaining parts are very small. I say we save them for when we work on his fur and other delicate
  areas." Recorded (PLAN 2a and build checklist, STRAND_PLAN status, DECISIONS, SPACE): ears' pixel tweaks,
  eyes / lashes / hotot marks, whisker pads, mouth, nose, Bnuy Perturbances, with the precision protocol then.
- Docs only. check.py: does not exist.
- **Next (owner's call):** the next photo, or how his measured surfaces become his parametric model (the later
  plan predates the owner's one-photo-per-area method).

## 2026-11-18 — Session 6 (cont.): the method for more photos (owner)
- Owner: he moves and fluffs differently between photos; previous Claude choked on other angles; make one
  cohesive model from his objective biology, each photo with one master; and "entirely objective ... no
  subjective sculpting": seams and poorly covered areas sorted and covered by rule. A belly-up photo exists
  (mid-roll, awkward angle) for his underside and peet undersides.
- Written up: `docs/MORE_PHOTOS.md` (linked from CLAUDE.md, SPACE step 6, DECISIONS): biology fixed / pose and
  fur per photo; home pose = the anchor's; head first, then rigid parts, then the body (as-rigid-as-possible);
  scale from biology; masters by a quality score (anchor first); seams along least disagreement, fixed blend
  weights; gaps covered by photos; checks on biology only, tolerances fixed in advance. Docs only.
- **Next:** the owner sends the belly-up photo (background removed if it shows the room); before placing it, fix
  the tolerances, seam band and quality-score formula.

## 2026-11-18 — Session 6 (cont.): the old branch's photos, brought in and sorted (owner)
- Owner: get every photo from the old branch (`claude/quirky-hopper-4ag8pj`) and sort them by angle; they won't
  line up perfectly (he moves); some are stylized expressions for rigging his face later; backgrounds are blurred.
- Only its `references/` pictures were taken (none of its docs or tools). In `data/photos/` with
  `data/photos/index.json`: 18 photos sorted by where the camera is around his body (`by_angle/01_front` x8 ...
  `11_front_low`) + the owner's labelled sheet; 12 images made from the front photo (`expressions/`, for his face
  later). The old master is pixel for pixel our anchor. Not copied: the
  old branch's small crops of the sheet and its JSON.
- Sides checked by geometry (nose to the picture's right = the camera on his right): the owner's labels name
  his sides, except "Looking Left/Right" (camera side). CLAUDE.md: a note that only real photos measure him.
- check.py: does not exist.
- **Next:** owner's look at the sorting; then fix the tolerances, seam band and quality score
  (`docs/MORE_PHOTOS.md`) before placing any photo.

## 2026-11-19 — Session 6 (cont.): the photo set settled (owner)
- The project's pictures of him are the anchor, the 18 photos in `data/photos/by_angle/` and the owner's
  expressions (`data/photos/expressions/`, for rigging his face later); nothing else (owner, 2026-11-19).
  `data/photos/index.json`, CLAUDE.md, DECISIONS, MORE_PHOTOS updated. check.py: does not exist.
- **Next:** fix the tolerances, seam band and quality score (`docs/MORE_PHOTOS.md`) before placing any photo.

## 2026-11-19 — Session 6 (cont.): how to be objective about a fluffy creature that moves (owner)
- Owner: "Yes, go ahead. We need to determine how to determine objectivity from a little fluffy creature that
  moves a lot." Principle: he sets the yardstick; his repeat photos (same angle, different moments) measure how
  much a measurement changes when only time changes; that spread (2 SD) is the tolerance.
- `tools/his_variation.py` -> `data/scene/his_variation.json`, `docs/images/space/his_variation_eyes.png`:
  eye spacing (3D, MoGe-2) / an eye's size (oval fit), anchor + 6 front photos (`by_angle/01_front`). Head level
  (anchor, 01, 18): 4.59-4.72, within 1.5%. But raised 5.68, lowered 3.10-3.27: the eye size read flat off the
  picture depends on the viewing angle -> NOT usable (lesson 32). Photo 11's right-eye fit ran into the couch
  (13 px off): rejected (fits > 3 px). Surface bumpiness 0.06 mm over 1 cm: the "no steeper than his bumps" seam
  rule would spread 1 mm over ~8 cm -> dropped; seams now: the less-sure surface bends (ARAP) to meet the
  surer one, the anchor never bends. Score: size of one pixel on his surface. Both marked not usable in the JSON.
- Stopped here rather than stacking fixes (rule 5). Tests: 59 passed. check.py: does not exist.
- **Next:** a pose-proof biology measure from 3D distances between rigid points (eyes to eyes / eyes to nose),
  with his nose found objectively in each photo; the owner's call on how strongly to favour the anchor.

## 2026-11-19 — Session 6 (cont.): the front photo stays the master (owner)
- Owner: "The little front photo is the original. I think it should remain the master unless otherwise
  specified." Recorded (MORE_PHOTOS §4 and §8, DECISIONS): the anchor masters everything it sees (outside its
  outermost 4 px); other photos cover only what it does not see, unless the owner names an area. No factor to
  tune. Docs only. check.py: does not exist.
- **Next:** a pose-proof biology measure (3D distances between rigid points: eyes to eyes, eyes to nose), with his
  nose found objectively in each photo; then the tolerance from his front photos.

## 2026-11-19 — Session 6 (cont.): a pose-proof measure, second try; the burst (owner)
- Second try (`tools/his_variation.py`): eye spacing / eyes to nose, both in 3D; nose = the pink in a rough box
  (CIELAB a*, Otsu). Pass rule set BEFORE running: pose-proof if the spread over every pose is <= 2x the spread of
  the anchor, 01 and 18. Result: failed (17.5% vs 5.4%); looking at what it latched onto: with his head lowered
  (13, 14) the nose hides and the "piece" was faint fur; and in every photo the pink runs down the stem of his
  upper lip past the box, so the nose point depended on the box I drew (lesson 33). Added: a nose piece that runs
  into its box is "not found" (added after seeing the failure; it only rejects detections) -> all six not found.
  Stopped here (rule 5): no measure is usable yet; the JSON says so and offers no tolerance.
- Owner (interrupting): the anchor, 01_front and 18_staring_at_boss are ONE moment, three shots in quick
  succession; "It may be wiser to replace them both with other angles when running these tests." Recorded in
  `data/photos/index.json`, the tool (their spread = the measuring's own repeatability), MORE_PHOTOS §8,
  DECISIONS (lesson 33). Other moments showing both eyes and his nose: only 11, 12, 17 (13, 14: nose hides; turned
  and 3/4 views: an eye hides).
- Tests: 60 passed. check.py: does not exist.
- **Next (owner's call):** see the proposal in the session: rigid measures cannot change between moments, so
  their tolerance is the measuring's repeatability (the burst measures exactly that) and other-moment photos only
  test pose-proofness; needs a nose point that does not move when its box is grown.

## 2026-11-19 — Session 6 (cont.): his eye outline (owner flagged)
- Owner: "the eye shape, especially on the master, is wrong. It doesn't encompass his whole eye." Cause found
  (DECISIONS lesson 34): the oval was fitted only where dark eye meets light fur; at the top his eye meets dark
  lashes (no edge), so the oval stopped short. Same cause in every use of that fit (anchor eye landmarks, eye
  facing, photo-only eye check, his_variation's eye sizes).
- Tried `measure_whole_eye` (tools/landmarks.py): the dark eye cut from lash clumps at their necks (watershed on
  distance). Reaches the top of both eyes (his right eye: clearly better); his left eye also takes in the
  lower-lash fringe and a tail, box-dependent. Texture does not separate eye from lashes (the glossy eye reflects
  them). NOT adopted; landmarks and everything downstream unchanged. Comparison shown to the owner.
- Tests: 60 passed. check.py: does not exist.
- **Next (owner's call):** how to settle the eye boundary where it meets dark lashes; then the nose point that
  does not depend on its box (owner said yes).

## 2026-11-19 — Session 6 (cont.): his eye, fixed on the front photo (owner)
- Owner: the whole-eye outline "go[es] around his little eye ring too, the little black marking"; and "you keep
  relying on hard data without taking a step back and thinking 'do rabbit eyes look like this?'" Both causes
  named and logged (DECISIONS lesson 34; METHOD item 26: step back, ask what the thing is).
- Looked at his eyes where clearest (head-lowered photos 13, 14): a smooth glossy almond; his black ring = dark
  lid edge + lashes, bunched at the top and the lower corner. So his eye = a smooth oval fitted to the eye's own
  edges, passing exactly through the point where it meets his lash line (`lash_line_point`,
  `fit_ellipse_through`, tools/landmarks.py). Front photo: the same to 0.01 px with the box grown 20 or 40 px;
  his two eyes now the same size (43.5 / 43.7 px long semi-axis; the old: 35.3 / 41.8). Eye centres moved:
  his right 5.7 px up, his left 0.9 px.
- Rerun of everything using his eyes: landmarks, camera placement (camera 24.5 cm, 12.95 cm up; top of head
  16.64), the room's rays, how he faces (tipped 4.5, turned 0.5; eyes face 47.1 / 47.0 deg to the sides), the 3D
  page, his_variation.
- Not yet right elsewhere: on 01 and 18 his right eye's fit goes wrong (lash point in the dark couch; box cutting
  off his lashes), recorded in tools/his_variation.py; that measure was already marked not usable.
- Tests: 60 passed. check.py: does not exist.
- **Next:** the owner's look at his eyes; then the his_variation eye boxes and the nose point (owner said yes).

## 2026-11-24 — Session 6 (cont.): the top of his eye (owner)
- Owner: "the new one is almost perfect. Just the top portion is bad." At 8x: the oval bulged past his eye near
  the top, because his eye narrows to a tip at his lash line. Fix (tools/landmarks.py measure_eye): in the top
  half his eye may not reach past the dark region cut at his lash line; and his eye is convex (no dents from
  reflections or his ring's fringe). The oval stays everywhere else. Box grown by 40 px: identical. Eye centres:
  his right [338.34, 469.18], his left [698.5, 444.72]; the outline is stored (landmarks.json outline_px).
- Rerun: placement (camera 24.5 cm, 12.95 cm up; top of head 16.64), rays, facing (turned 0.5, tipped 4.6; eyes
  face 47.1 / 46.9 deg to the sides), 3D page, his_variation. DECISIONS lesson 34 updated.
- Tests: 60 passed. check.py: does not exist.
- **Next:** the owner's look at his eyes; then the his_variation eye boxes and the nose point.

## 2026-11-24 — Session 6 (cont.): the top of his eye is hidden where his marking touches (owner)
- Owner: the top still "bulges up"; "the little part of his eye marking directly touches his eye ... eyes don't
  have corners and bends like that." Tried a smoothing spline (by cross-validation: wiggly; smoothness capped
  at an oval's sharpest bend: his right eye's top too low, an inward bend on the left eye) and smooth Fourier
  outlines (cut inside his eye's edges or bend sharply). The photo has no boundary where his marking touches his
  eye. Stopped (rule 5); per the precision protocol this hidden boundary is owner-guided.
- `docs/images/space/eye_top_choices.png`: one smooth oval fitted to each eye's measured sides, its top at
  A (old oval, too short) / B / C / D (forced through his marking). His right eye: tops y 437.5 / 433.7 / 429.8 /
  426.0; his left eye: 405.2 / 404.5 / 403.7 / 403.0 (2 px apart: any will do).
- The landmarks still hold the flagged version (top cut by the dark region) until the owner picks. Docs only.
- **Next:** the owner's pick; then set it, rerun everything using his eyes, and mark it owner-guided.

## 2026-11-24 — Session 6 (cont.): his eyes, owner-guided top and fringe (owner)
- Owner: "It is between B and C ... On the right one, they're all decent. except for a little strip of fur that
  accidentally got captured too" (by picture side: his right eye between B and C; his left eye fine but for a
  strip of fur along its upper picture-left side, a soft fringe of lashes and fur).
- Set in tools/landmarks.py (EYE_OWNER, OWNER-GUIDED): each eye a smooth oval fitted to its measured edge, its top
  halfway between the plain oval's top and the dark edge of his marking; his left eye's fringe points left out
  (down the picture-left side from the top, before the edge first steps inward by > 1 px: 29 points). Box +40 px:
  identical. Eye centres: his right [338.11, 469.74] (semi-axes 38.1 x 19.6), his left [699.26, 446.41] (40.8 x
  17.8). Other photos: the plain oval. The lash-line / dark-region / convex code removed. Tried and dropped: edge
  sharpness (follows the light) and "first edge out" (reflections are edges too). Picture:
  docs/images/space/eyes_owner_guided.png.
- Rerun: placement (camera 24.5 cm, 12.93 cm up; top of head 16.64), rays, facing (turned 0.5, tipped 4.5; eyes
  face 46.9 / 46.3 deg to the sides; eyes-to-nose 40 deg below level; eyes 16 deg up), 3D page, his_variation.
- Tests: 60 passed. check.py: does not exist.
- **Next:** owner's look; then the his_variation eye boxes and the nose point (owner said yes).

## 2026-12-03 — Session 6 (cont.): the yardstick, measured (owner: eyes approved, "Proceed")
- Owner approved the eyes ("These are good"). Nose point: the pinkest spot of his nose (CIELAB a*, smoothed 4 px):
  growing its box by 40 px moves it on no photo; smoothing 4 lands on the anchor's nose landmark (0.5 px). Found if
  >= 7.5 pinker than its box (visible 10.5-18.8, head lowered 3.3-4.7).
- tools/his_variation.py rewritten around the approved method (rigid measures; the anchor, 01, 18 = one moment =
  the measuring's wobble; tolerance = 2x; other moments test pose-proofness; fewer than 3 = weak). Eyes: plain
  ovals on every photo. Photo 11's right eye: rejected (fit ran into the couch; its centre moves 10 px with the
  box). 17: eyes only slivers.
- Result: same-moment ratios 0.958 / 0.925 / 0.870, wobble 4.9% (flat on the picture 0.6%: the depth model is the
  wobbly part) -> tolerance 9.7%. 12 (head raised): 0.911, inside (flat ratio doubles, 3D holds: the 3D measure
  removes his pose there), but its right eye is partly hidden. 13, 14 (head lowered): 1.109 (+21%), 1.305 (+42%),
  far outside; the pinkness rule called them "nose hidden" but 13's point is on his nose (lesson 35): shown, not
  hidden. NOT yet pose-proof. Tests: 63 passed. check.py: does not exist.
- **Next (owner's call):** find out whether the nose point or the depth model makes the head-lowered jump (e.g.
  the second depth model on 13/14, a close look at 14's point), or accept the yardstick for level/raised poses.

## 2026-12-04 — Session 6 (cont.): perspective and his moving parts, accounted for (owner)
- Owner: the head-up/down jump is perspective, or him sniffing (13 definitely sniffing); normal, but account for
  it "to avoid the problem of this process breaking every time he does a thing".
- Measured (tools/his_variation.py, `perspective` in data/scene/his_variation.json): the depth model wobbles 0.081
  eye spacings toward the camera vs 0.005 across the picture (17x), from the three same-moment shots. Each photo's
  expected wobble from its own geometry: head raised (11, 12): the eyes-to-nose line points 95% at the camera ->
  7-8% expected, both within. Head lowered (13, 14): 19-26% -> 2.9% expected, actual +21% / +42%: him (nose
  sniffing, eyes turning), not the measuring. Perspective accounted for; the lowered jump is his moving parts.
- Policy written into MORE_PHOTOS §7 and DECISIONS: tolerance = 2x each check's own geometry-based expected
  wobble; beyond it: flagged with the part named, shown to the owner, never a stop; moving parts (his nose) are
  not fixed checks and carry their own measured give. Tests: see the commit. check.py: does not exist.
- **Next:** the owner's look; then place the next photo with this method (the belly-up one, or another angle).

## 2026-12-04 — Session 6 (cont.): the belly-up photo, measured (MORE_PHOTOS §9 steps 2-3; owner: "Go ahead")
- Photo: `data/photos/by_angle/10_underneath/10_bottom_up.webp` (belly up, mid-roll). Compared against: the
  anchor, and `11_front_low/17_from_below_da_boss.webp` (for what it shares).
- New `tools/photo_measure.py` -> `data/scene/photos/10_bottom_up.json` + `10_bottom_up_moge2.png` (distances
  of him); pictures `docs/images/space/photo_10_bottom_up_{outline,edges,quality,surface}.png`. MoGe-2's raw
  output is cached in `.cache/` (ignored by git; 88 s to rerun on this CPU).
- His outline, for MEASURING only (rule 1), by the anchor's furry-sides rule (50% coverage against the fur and the
  background next to it; narrower than 9 px removed; 2 px RMS). First try: a single brightness threshold cut 30 px
  into his shadowed fur between his hind peets (seen in the 3x crops; lesson 36); fixed by measuring the
  background (brightest blanket next to him: 65). Every edge checked in 3x crops: chin/top of head, both sides,
  between and around his hind peets.
- His surface (MoGe-2): round across his belly, his peets standing out toward the camera, his chin farthest away
  (the camera was down by his hind peets). Its size is its own guess (no size cues: it thinks he is ~90 cm
  wide); his size comes from his biology when placed. 96% of him seen (the rest: his outermost 4 px, edge-on).
- Shared with the anchor: only his nose (pinkest spot, on the middle of the Y; box +40 px: no move). Not
  visible: his eyes (slivers), ears; his front peets are seen from the other side; his hind peets are not in the
  anchor. So MORE_PHOTOS §3 (place by shared head points) cannot place it directly: OWNER_QUESTIONS Q48
  (recommended: place 17_from_below_da_boss first, then the belly photo against it).
- Tests: 68 passed (new tests/test_photo_measure.py: a shadowed disk; the belly outline reaches his shadowed fur;
  the nose point; what it cannot see). check.py: does not exist.
- **Next:** the owner's answer to Q48; then placing (17 first if (a)).

## 2026-12-04 — Session 6 (cont.): chain decided; what the first link can stand on
- Owner (Q48): "Sounds good, chain it"; no other belly-up photo can or will be asked for ("Rabbits don't like
  being belly up ... I also don't wanna make the little guy uncomfortable"). Recorded: DECISIONS, MORE_PHOTOS §3
  and §6, OWNER_QUESTIONS Q48.
- Photos looked at: the anchor, `11_front_low/17_from_below_da_boss`, `10_underneath/10_bottom_up`,
  `01_front/12_looking_up_more`. MoGe-2 run on 17 (cached in .cache/).
- **Correction to what I told the owner:** 17 does not share both eyes. His left eye fits (plain oval, 2.4 px RMS,
  same with the box grown 20 px); his right eye is seen too edge-on to fit (as on the belly photo).
- Muzzle points, the same rule on all three photos (anchor, 17, belly):
  - the middle of his nose's Y (the pinkest spot): found on all three, box-independent;
  - the ends of the Y's arms: they fade, so their ends move ~20 px with the level chosen: NOT usable as points;
  - where his mouth splits (the darkest point straight down the philtrum): on the anchor 6 px from the
    philtrum_bottom landmark, on the belly photo on the split; on 17 his mouth is a little open and the point
    lands in the gap, ~12 px off the split. A moving part: a check, not something to place by.
- So no link stands on points alone (anchor-17: left eye + nose; 17-belly: nose only). Plan (MORE_PHOTOS §3
  and §5: overlaps place photos): fix the nose point, size from biology (17: eye to nose; belly: front peet width,
  checked against the nose-mouth length), and turn the photo until its face surface lies on the placed photo's
  face surface; eyes and the mouth split are checks. Not yet built.
- check.py: does not exist.
- **Next:** build that placement for anchor -> 17 and show the owner the overlap agreement.

## 2026-12-04 — Session 6 (cont.): chain link 1 (anchor -> 17), FIRST PASS, NOT TRUSTWORTHY
- Owner: "go ahead". New `tools/place_photo.py` -> `data/scene/placed/17_from_below_da_boss.json`, pictures
  `docs/images/space/placed_17_from_below_da_boss_{agreement,room,points}.png`. Photos: the anchor and
  `11_front_low/17_from_below_da_boss`.
- Method tried: pinned at his nose, sized by his left eye to his nose (3D), turned until 17's face lies on the
  anchor's head surface (iterative closest points). Surfaces alone slid 74 deg (17's camera at his side, his eye
  75 mm off: the eye check caught it), so his left eye's direction was added to the fit; then the mouth split was
  4.6 mm off and 17's camera low in front of him looking up 29 deg (as the photo was taken).
- Agreement, compared fairly (along 17's own lines of sight, only anchor head points 17 can see: facing it, not
  hidden behind his muzzle, not in 17's silhouette band found from depth jumps): middle -0.9 mm, typical 5.7 mm,
  expected wobble 6.6 mm, 74% within the 13 mm tolerance; flagged: his outer left cheek (+20 mm) and lower right
  jowl (-20 mm). Two unfair comparisons were tried and dropped on the way (non-coverage counted as disagreement;
  17's chest counted as his face; his forehead hidden behind his muzzle counted as seen).
- **Then the zoomed points picture showed the flaw:** on 17 his left eye, seen from below, is a narrow slit that
  runs into his dark marking and lashes; the plain oval (2.4 px RMS, "fine" by its score: rule 8) fitted the
  marking, ~35 px from his eyeball. That point was used to place 17, so the placement is NOT trustworthy (marked
  in the JSON). Rule 7 re-check of every yardstick eye fit at 3x: anchor, 01, 18 and both of 12's eyes sit on the
  eyeball; 11's right was already rejected; on 13 and 14 (head lowered) the ovals may take in a little of the
  lighter rim at the bottom of the eye (not yet measured).
- The light-wall photo also showed the brightness outline rule only works on a dark background (not patched).
- Owner interrupted: "Can I propose a new method?" -> waiting for it.
- Tests: not run for this step (no tests added yet). check.py: does not exist.


## 2026-12-04 — Session 6 (cont.): the owner's new method built: box, pixel models, one master, seam optimizer (FIRST PASS, NOT YET VERIFIED)
- Owner: "Yes, I agree to all your points, make the optimizer". Method: docs/MORE_PHOTOS.md §0, DECISIONS (NEW
  METHOD). New: `tools/pixel_models.py` (steps 1-3), `tools/seam_optimizer.py` (step 4),
  `tests/test_pixel_models.py` (9 synthetic tests), outputs `data/scene/overlay/{overlay,optimized}.json`,
  pictures `docs/images/overlay/`.
- Photos used: the anchor, 17_from_below_da_boss, 08_front_3q_left, 03_right_profile, 07_left_profile, 09_top_down,
  10_bottom_up, 04_back_3q_right, 06_back_3q_left, 05_back. Held out: 02 (label says his right, picture shows his
  left cheek: owner to decide). The other front photos add nothing the anchor does not see.
- **His box:** 15.5 wide, 16.65 to the top of his head (approved), **18.47 cm long** (03: 18.73, 07: 18.21; each
  profile's length / height x 16.65; ears off by an opening 12% of his width, 8% kept the ears, 16% agrees to 1.5%).
- **His pixels in each photo:** colour + depth (BiRefNet was blocked, so not used). Full-resolution edge crops of all
  nine (top, sides, bottom): they follow his dense fur, whiskers and wisps outside. 17 runs off the frame (bottom,
  right): its uncut outline is fitted to the box (lesson 38).
- **Placement:** turned to the labelled angle, extent fitted to the box's ellipsoid from that angle, then moved
  along the line of sight onto the box's near side. The first version put each outline at the box's middle: seams
  36 mm (lesson 37); now 10.9 mm before optimizing.
- **One master per point** (0.25 deg grid from the box centre; seen = not in the outer 4 px, not over 80 deg
  edge-on). Shares of his surface: anchor 41%, 09 15%, 03 14%, 10 10%, 08 9%, 07 6%, 06 2%, 17 2%, 04 2%, 05 0.03%;
  gaps 0.6%. The back photos own little: by the rank rule his back goes first to the side, top and underneath
  photos (even at a 60 deg limit 05 owns 1%).
- **Optimizer, stage A** (one small move + white balance per photo, paid for by size; anchor fixed): disagreement
  in the overlap near its seams, median mm before -> after (move): 17 13.1 -> 4.4 (10.7 mm, 2.5 deg), 08 3.0 -> 2.5,
  03 4.0 -> 3.9, 07 1.9 -> 1.3, 04 6.8 -> 4.2, 06 8.5 -> 5.6, 05 6.6 -> 1.9 (6.6 mm, 2.5 deg); **09 20.1 -> 18.2 and
  10 22.3 -> 19.5: not fixable by moving** (09: lying flat; 10: belly up mid-roll: his pose).
- **Stage B** (fur-only blend within 13 mm, lower side only): the first run smeared dark marks and background into
  his fur and pulled flaps out by 44 mm while the seam score fell to 0.5 mm (lesson 39, rule 8); fixed and tested.
- **Seam score** (jump across seams; same-master neighbours: 0.07 mm, dE 0.8): median 10.9 mm / dE 10.4 (rough) ->
  8.8 / 9.6 (A) -> **3.3 mm / dE 5.5 (B)**; mean 18.7 -> 12.9 mm (pose differences flagged, not blended: 4241 seam
  cells on 09, 282 on 10). Largest move in B 13 mm; colour change median 1-13 dE, none on his identity pixels.
- **Rule 6, full-resolution crops with the seams outlined** (`optimized_seam_crops.png`, `optimized_*_seams.png`;
  my first crops had render holes, fixed): still wrong:
  1. extra ears: each photo's ears in its own pose stand behind the anchor's;
  2. 10's peets (in the air while he rolled) hang below the floor;
  3. his shadowed underside differs between photos (baked-in light): patchy;
  4. grazing pixels smear into streaks near the floor;
  5. the anchor owns its sides up to 80 deg edge-on, where it is 6x blurred (his eye smears seen from the side);
  6. ties (03/07/09/10) are decided cell by cell: speckled masters near his ears.
- Tests: 77 passed. check.py: does not exist.
- **Next (owner to choose):** ears and peets out of the body overlay, each as its own part (the agreed part order);
  a stricter "sees" limit (e.g. 60 deg); ties decided by area, not cell by cell; 02's side.

## 2026-12-08 — Session 7: the master rule (owner, 2026-12-07) — FIRST PASS, NOT YET VERIFIED BY THE OWNER
- Owner: "It should never change a photo that is higher in priority, only make the one next to it conform to it
  ... the master is simply *how he looks* from the front ... from the right angle, it should be indistinguishable
  whether you are looking at the model or a PNG"; ears and peets "an extension of this rule", and "bake it in that
  any anatomy must connect to any other anatomy". Lesson 40 (cause), lesson 41 (two leaks found while building).
- Photos used: the anchor (the master), 17_from_below_da_boss, 08_front_3q_left, 03_right_profile, 07_left_profile,
  09_top_down, 10_bottom_up, 04_back_3q_right, 06_back_3q_left, 05_back. Held out: 02 (its side: owner to decide).
- Fresh machine (the platform reclaimed the old one): MoGe-2 and its weights reinstalled, all ten depth caches
  rebuilt. MoGe-2's lens (K) is now kept per photo; checked: every photo's own points land back on their own pixels
  (within 0.0002 px), so a photo's camera can now judge the other photos.
- **Built** (MORE_PHOTOS §0, "The master rule"): the master keeps every pixel of him (outer 4 px on their own lines
  of sight); each lower photo conforms to every photo above it (inside his outline from that camera, behind the
  master's surface, above the floor; 13 mm pulled in, more left out); every final point tested exactly (33 moved in,
  2 mm at most); nothing floats (grid, then 3D at 1 mm: 314 specks removed). Tests: conform, floating (grid, wrap,
  3D), the master check on a synthetic sphere (incl. ties and a point in front), a lower photo's outline, the exact
  check.
- **Master check** (render from the master's exact camera vs the PNG, every pixel): his pixels 637,497; identical
  637,497; differing 0; largest difference 0; model showing outside his outline 0; his pixels left empty 0. Rule 6
  crops at full size, each pixel 2x2 (`docs/images/overlay/master_check_{ears,peets,his_left_side,his_right_side}.png`:
  photo | model | differences tinted on the photo): no differing pixel anywhere.
- **Still different from the PNG:** outside his approved body outline the photo has his whiskers, wisps and furry
  fringe (24,967 pixels within 60 px of the outline, 3.9% of his pixel count); the model's edge is the body outline,
  so it looks cut out. These are the later parts (fluff tufts, wisps, whiskers), but the owner should know.
- **Independent 3D re-check:** the whole model is one piece at 1 mm (1,236,851 points).
- **Worse than before (to fix):**
  1. Holes: 0.56% of his surface (rough placement) -> 1.76%; underneath 10.1% (was 3.3%), back 3.6% (was 0.3%).
     Cause: a lower photo more than 13 mm past a higher one's limit is left out, and 10 (belly up, mid-roll; 21 mm
     off after stage A) and 09 lose pieces nobody else sees.
  2. From the side, the master's edge is a pale rim with a small lip where 08 takes over: its outermost pixels are
     part fur, part white background (right from the front, a pale line from anywhere else).
  3. The master now owns his sides up to 90 deg edge-on (45% of his surface): from the side and from below its
     pixels are stretched into streaks (his chest from below, his cheeks from the side).
- **Unchanged:** baked-in light (patchy; the agreed relighting step is next); two ear pieces seen from the side and
  the master's ears seen from behind (ears are single surfaces: their own parts later); grazing streaks near the
  floor.
- Seam score after stage B: median 0.62 mm / dE 3.4 (was 3.3 / 5.5). Not an improvement to trust (rule 8):
  conforming pulls lower photos onto the higher photo's limit by construction, and the rim in 2 is not measured.
- Stage A (same as before, now against the full master): 17 13.0 -> 4.0 mm, 05 7.7 -> 1.6 mm (11.6 mm, 4.5 deg),
  09 20.0 -> 18.3, 10 22.3 -> 21.1 (pose).
- Tests: 83 passed. check.py: does not exist.
- **Next (owner to choose):** (a) holes: pull his fur onto the limit however far, instead of leaving it out (ears
  and peets that do not fit are still left out: their own parts); (b) the pale rim: separate each edge pixel into
  fur and white background (how much of the pixel is fur), so from the front it is still exactly the PNG and from
  the side it is a thin, soft edge; (c) the stretched sides: fine detail from the side photos, held so that from the
  front each strip still averages to exactly the master's pixel; (d) the agreed relighting step.

## 2026-12-08 — Session 7 (cont.): the light plan written, FOR OWNER REVIEW
- Owner's idea, the "Fullbright Bnuy": his true colour with no light in it (the master included), each photo's
  light kept separately; under the anchor's light, from its camera, the model must be the PNG pixel for pixel, and
  that match must also test how right the light is. Lighting comes before the holes, the rim and the stretched
  sides (consistent texture first). Recorded in DECISIONS; my line "the master itself is never relit" withdrawn.
- Plan: `docs/LIGHT_PLAN.md`. Checked for it: all ten photos are sRGB, none is clipped (his brightest fur is below
  pure white in every photo).
- Next: the owner reviews the plan (two decisions in it), then L1-L6.

## 2026-12-08 — Session 7 (cont.): light step L0, FIRST PASS, NOT YET VERIFIED BY THE OWNER
- Photos used: `data/photos/anchor_front.webp` (his elements, his white) and, each on its own, `by_angle` 17, 08,
  03, 07, 09, 10, 04, 06, 05 (their own flat maps, their own white). 02 is held out of the model (no placement yet).
  The expression edits are never used. Tool: `python tools/light.py l0` -> `data/scene/light/l0.json`,
  `docs/images/light/l0_*.png`.
- **His elements on the anchor** (pixels): fur 562,359; eyes 4,572; eye shine 569; eye rings and lashes 4,181;
  nose 3,767; mouth 958; whiskers and wisps 27,503; edge 12,166; his form 20,238; flagged darker 540, brighter 644.
  - Mouth: was only its darkest core (281 px). Now its core joined to the philtrum (nose to lips), its edge half way
    between the core and the fur around it.
  - His form (the neck seam): the +-12 px band around the approved head line is withdrawn (lesson 43). Measured: the
    seam is darkest under his mouth, 20-70 px above the line, 12.7-16.7 L* deep (about 7.5 mm across at 54 px/cm);
    up the flanks it is weak (4-5 L*) and patchy; along the fold line, nothing deeper than plain fur gives by chance
    (95%: 4.1 L*).
  - Flags: his left peet's two dark marks (exactly at landmarks peet_mark_his_left_1/2), the shaded hair tips
    between his peets, a few bright pixels by his lashes. No ear insides from the front (warm off-white fur).
- **Flat maps, one per photo** (owner's correction mid-step, lesson 42: the first map was built from the combined
  model and carried its holes and seams; withdrawn). Each photo's own pixels on one shared grid (0.125 deg), with
  its elements and how head-on it saw each cell. Share of all directions (of that, head-on): anchor 40.5% (55.9%),
  17 22.6 (56.1), 08 28.0 (58.0), 03 30.9 (77.1), 07 29.7 (76.2), 09 35.6 (52.5), 10 31.9 (64.5), 04 24.5 (52.6),
  06 25.6 (60.8), 05 21.9 (55.5). Round maps (equal-area, from the photo's own points): top from 09 and the anchor;
  underneath from 10, 17 and the anchor. The first round maps (resampled from the world map) had a starburst at the
  pole; drawing them from the points removed it. Each sheet's context photo shows only him (never the room).
- **His white:** sRGB (220, 211, 203) `#dcd3cb`, L*a*b* (85.0, 1.9, 5.0): a warm off-white, from 20,686 pixels on top
  of his head, between his ears and on his upper right cheek (lit from above toward his right, as measured before).
  Its bluest tenth is (215, 208, 205). The same measurement in the other photos: (216-227, 201-220, 190-213), their
  light and camera. The lavender-blue shows mostly in his shade, which faces the navy blanket: his colour or the
  blanket's light is what L2-L3 decide (seen in several photos -> his colour).
- Docs: DECISIONS (lessons 42, 43; the per-photo decision), LIGHT_PLAN (L0 rewritten; L1: surface directions over
  about 1 cm, each photo's own surface; the combined filled shape withdrawn).
- Tests: 92 passed (9 new, `tests/test_light.py`). check.py: does not exist.
- Not done in L0 yet: the other photos' own element maps beyond colour flags (their eyes, nose, mouth, ear insides:
  03 and 07 show his ear insides from the side).
- **Next:** the owner reviews L0 (the seam on his flanks, ear insides from the side, the pink inside his nose's V,
  his left peet's marks, his white). Then L1.

## 2026-12-08 — Session 7 (cont.): L0 after the owner's answers, FIRST PASS
- Owner's answers recorded (DECISIONS, LIGHT_PLAN): the neck seam follows the actual colour (kept as measured); the
  furry parts of his ears are fur; his white (220, 211, 203) approved; the dark marks on his peets (probably his
  hocks): "Err on the side of caution. Don't mess with them"; the pale pink at his nose must keep "its' pinkish nose
  identity".
- **Peet marks, not touched:** compact dark spots at least 12 px inside a peet, each edge half way to the fur
  around it: 7 found (1,836 px with their soft edge). The two landmarked marks on his left peet (682, 1219) and
  (769, 1222); a faint one on his right peet (312, 1212); and four in the inner corners where each peet tucks
  under the underfluff (his right peet (435, 1186), (446, 1208), (408, 1220); his left (592, 1224)), which look like
  shade in the crevice. All kept untouched for now (caution); the owner decides on those four.
  `docs/images/light/l0_anchor_peets.png`, `l0_hock_marks.png` (one square per pixel).
- **The pink fur around his nose:** its own element (fur: light out; its pink kept, never blended or smoothed into
  his white; LIGHT_PLAN L4, L5 check 7): a* above 4.78 (99.9% of his head fur away from his nose), joined to his
  nose: 23,188 px, median a* 6.4; from the pale pink bridge above his nose, through the V, down to his mouth.
  `docs/images/light/l0_anchor_pink_nose_fur.png`.
- Other photos: their peets' marks and nose pink get the same treatment when their own element maps are built.
- Tests: 93 passed (10 in tests/test_light.py). check.py: does not exist.
- **Next:** the owner looks at the peets; then the other photos' element maps (eyes, nose, ear insides from the
  side, peet marks), then L1.

## 2026-12-08 — Session 7 (cont.): L0, the other photos' own element maps, FIRST PASS, NOT YET VERIFIED BY THE OWNER
- Owner: "Everything seems fine with how you classified it. Proceed." (the anchor's seven peet marks and its pink
  nose fur stand as shown; recorded in DECISIONS).
- Photos used, each on its own: `by_angle` 17, 08, 03, 07, 09, 10, 04, 06, 05 (02 still has no placement). The
  expression edits are never used. Tool: `python tools/light.py l0`.
- **Case by case:** for each photo, search boxes (and for a mouth, a philtrum bottom and lip corners) chosen by
  looking at full-resolution crops (`PHOTO_FEATURES`); inside them the anchor's measured rules, now shared functions
  (the anchor's element map is bit-for-bit unchanged: 0 px differ, all measurements equal).
- **What each photo shows** (pixels, with soft edges): `docs/images/light/l0_features_<photo>.png` (outlines at full
  resolution, only him).
  - Eyes (17 both, 08, 03, 07, 09 both, 04): eye with its shine, ring and lashes as one not-touched element. Darkness
    alone does not split eye from ring (tested on the anchor: overlap 0.3-0.8) nor his glints from pale gaps between
    lashes. Known gap: the big glint in 17's right eye (seen almost edge-on) opens onto the fur through a pale gap
    and stays flagged "brighter" (about 50 px, in 17's right eye only), for the owner. (Corrected the same day: this
    first said "19 px; 5 px in 09's right eye". 09's glint is inside his eye; the 19 px counted only part of 17's.)
  - Nose and mouth (17, 08, 10; 09 from above: the top of his cleft): the anchor's nose rule; the mouth joined along
    the philtrum and each lip line to its corner (lesson 45). 03 and 07 see his nose only edge-on at their outline.
  - Pink fur around his nose (17: 11,518; 08: 16,254; 10: 4,259; 09: 854), each photo's own threshold (a* 6.79,
    4.63, 4.92, 5.17: their light and camera differ).
  - Ear skin (03: 7,687; 07: 5,593; 04: 6,009; 08: 2,199; 06: 301; none in 05 or 09): core a* over 10 (no ear showing
    no skin reaches it), edge half way to the ear fur, the brighter hairs over it left as fur (lesson 44). Limit:
    colour in these photos is stored in 8-16 px blocks, so the skin's edge is known to about one block; in 03 sparse
    fine hairs over the skin are inside the mark.
  - Peet marks, not touched (caution, as on the anchor): 08: 7 (two dark spots on its right-hand peet, a brownish
    patch under the left one, and one spot where its left peet meets his body, which looks like shade in the
    crevice); 03: 2 (a smudge on the sole; one where its two peets meet, likely shade); 10: 41 small brownish marks
    on his four paw soles (between the toes and in the middle); 07: none.
  - Flags (for the owner): the darker grey-brown fur on the backs of his ears (03, 04, 05, 06) and the shade along his
    underside; whiskers in the other photos (only the anchor's are traced).
- His white, other photos: now measured from each photo's own plain fur (its element map), not by colour alone.
- **Found and reported:** his white is sRGB (221, 211, 203), one step redder than the (220, 211, 203) the owner
  approved. It moved in the previous commit, when the pink fur around his nose became its own part (about 965 of
  its pixels left the fur his white is measured from); Delta E 0.38, below what an eye can see. Not reported then.
- Docs: DECISIONS (lessons 44, 45; the note on his white), LIGHT_PLAN (L0: the other photos' element maps).
- Tests: 96 passed (13 in tests/test_light.py, 3 new). check.py: does not exist.
- **Next:** the owner reviews the nine feature sheets (especially the ear skin in 03, the crevice spots in 08 and
  03, the 41 paw marks in 10, the glint in 17's right eye). Then L1 (each photo's own surface directions).

## 2026-12-08 — Session 7 (cont.): one review sheet for the owner; boxes that cut parts off (lesson 46), FIRST PASS
- Owner: "Can you compile a sheet of everything you want me to look at more specifically, in the future, so that I
  don't need to dig for it?" -> `docs/images/review/2026-12-08_L0_other_photos_1.png` and `_2.png`, built by
  `python tools/light.py review` with the new `tools/review_sheet.py`. Seven numbered items, each with what each
  answer does; per place: where it is on him, the close-up outlined on the photo, and the same without lines. Now
  standing practice (METHOD §8, DECISIONS). Split into two pages: the chat shrank the first, 10,488 px tall copy to
  8,000 px, which loses the close-ups' detail.
- Photos used: `by_angle` 17, 08, 03, 07, 09, 10, 04, 06, 05 (each on its own). Expression edits never used.
- Checking the sheet at full size: 06's ear skin ran into its search box's edge. Every photo's rules run again with
  every box 40 px bigger found 9 boxes that cut a part in two (lesson 46). Fixed and made permanent:
  - `cut_off_by_boxes` runs in every L0 run (l0.json: `cut_off_by_its_box_px`); a new test fails on any cut that is
    not named;
  - bigger boxes where the same thing carried on: 04's ear (skin 6,009 -> 6,502 px), 08's left peet (its crevice
    spot now whole), 10's first paw (41 -> 45 marks: cores near the old box edge were not found before);
  - named for the owner, box kept until they answer (sheet item 7): 06's ear (a dark slit at its base), 03's ear (a
    parting below the skin), the folds by 03's and 07's eyes, the streak above 09's lashes;
  - his nose and mouth stay stopped by their boxes on purpose (as the anchor's nose by its 70 px circle, which also
    stops 45 px of the same pink); 09's mouth box is narrow to keep off his outline.
- Corrected: the glint left out of 17's right eye is about 50 px; 09's is inside his eye (an earlier line said 5 px
  in 09).
- His white still sRGB (221, 211, 203) (sheet item 6 asks to keep it).
- Tests: see the commit (tests/test_light.py: 15, 2 new). check.py: does not exist.
- **Next:** the owner answers the sheet's seven items; apply them; then L1 (each photo's own surface directions).

## 2026-12-09 — Session 7 (cont.): the owner's answers applied; his peets and eyes spot by spot (Sensitive Bnuy Areas), FIRST PASS, NOT YET VERIFIED BY THE OWNER
- The owner answered the L0 sheet and named his eyes, ears and peets (and nose, mouth, whisker pads) "Sensitive Bnuy
  Areas": spot by spot, every mark reasoned through, when unsure not touched. Recorded first (commit f2f584a):
  CLAUDE.md, METHOD §3, DECISIONS (answers; lessons 47, 48), LIGHT_PLAN.
- Photos used, each on its own: `by_angle` 08, 03, 07, 10 (peets), 17, 08, 03, 07, 09, 04 (eyes), 06, 03, 07, 09
  (item 7). Expression edits never used.
- **Every spot decided one by one** in the new `tools/light_spots.py` (decision + reason per spot; the rules in
  `tools/light.py` only find candidates; a spot takes the entry nearest its centre within 8 px):
  - Gaps in his outline where the blanket shows through (lesson 48, `outline_gaps`): only where the background
    beside him is dark; on his eyes, ears and peets each listed and decided, elsewhere the background by rule.
  - Peets: 08 21 spots (9 not touched: toe crease, brownish patch, dark dot, lighter patch, faint spot, toe
    parting; the rest his hair tips with the blanket between them, part background, including the owner's spot);
    03 3 (2 not touched, the owner's real things; the black wedge where his peet tucks in is the blanket);
    07 8 (4 not touched: two toe/nail spots beside a shaded pocket, two toe partings; the rest his fringe
    with the blanket between; one pixel of the pocket, found as an outline gap, not touched too); 10: all 45 paw
    marks not touched (owner). Outline gaps on these parts: 08 5 (all the blanket, including the owner's spot), 03 3
    (the owner's real thing not touched, the wedge the blanket), 07 1. 07's peet now looks near its edges too.
  - Eyes: 17's right-eye glint (52 px) now part of his eye (owner: "That's physics for you"). The same rule found
    pale bits inside other eyes' shapes (17's other eye, 08, 03, 07, 09, 04): looked at each, pale fur between
    lashes and along rims, not glints: they stay fur. Only 17's right eye changed.
  - Item 7 (left to me): by "when unsure, not touched" the five boxes grew and the parts stay not touched (06's ear
    slit, 03's ear parting, the folds by 03's and 07's eyes, the streak above 09's lashes).
- **Strict box check:** each photo's rules re-run with every box 40 px bigger; any pixel that carries on past a box
  or changes inside it counts. Eyes, ears and peets must be 0 unless named: the ears (the ear rule measures "the
  fur around it" over its whole box; to fix in the ears' pass) and 08's left peet (22 px: his outline runs up his
  side there; where his peet ends was chosen by looking). 07's peet, named at first, cuts nothing since the fix below.
- **Found while checking the sheet at full size (lesson 49):** on 07's peet the toe marks' region reached up his
  dark front fringe and covered three spots decided background; the sheet listed them as background while the map
  had them not touched. Fixed at the cause: each pixel belongs to the mark whose core is nearest (`dark_marks`, a
  test); all photos re-run (08 and 10 re-split, every 08 decision held, the anchor unchanged; 07 re-decided). Also
  corrected: my reason "dark as the blanket" (the fringe is L* 30-50, the blanket 6-14); one pixel of 07's pocket I
  had called the blanket measures as his fur in shade, now not touched. A colour test (his fur in shade vs his hair
  tips over the blanket, mixed in linear light) confirms the navy pieces and the warm marks; for the lighter fringe
  it cannot tell, so those stay decided by looking.
- For the owner: the darkest bit of the 08 spot they called the blanket measures like his own fur in deep shade
  (b* +2.9; his fur that dark +2.7; hair tips over the blanket +0.7). At that darkness, beside his fur, colour cannot
  settle it; their decision is kept.
- His white stays sRGB (221, 211, 203) (item 6 unanswered).
- Review sheet: `docs/images/review/2026-12-09_spots_peets_eyes.png` (numbered spots, one number per place, labels
  never overlapping, a dot on each spot). `tools/review_sheet.py`: number labels placed clear of each other.
- Tests: 101 passed (tests/test_light.py: 18; new: every spot decided, nearest decision wins, marks never share a pixel). check.py: does not exist.
- **Next:** the ears' pass (a Sensitive Bnuy Area): the ear rule to measure the fur around the skin, not its box; the
  brown on his ears as a marking, not touched (the owner's answer, my reading of "that little brown spot"); the skin
  decided case by case. Then L1.

## 2026-12-10 — Session 8: his ears spot by spot (Sensitive Bnuy Area), FIRST PASS, NOT YET VERIFIED BY THE OWNER
- The owner: "You did good. Proceed" -> the ears' pass named last time.
- Photos used, each on its own: `by_angle` 08, 03, 07, 04, 06 (his ear skin), 03, 07, 04, 06, 05 (his ears' darker
  zones), and the anchor's ears (nothing found there). Expression edits never used.
- **His ear skin no longer depends on its box (lesson 50).** Its edge is half way to the ear fur in a ring 20-40 px
  around the skin's core (was: the fur over the whole box); the core is whole wherever it runs. His white fur's pink
  is measured over all of him (was: away from the boxes). That ear fur is a little pink itself (a* 4.1-4.9, his
  body's 2.3-2.9: his thin skin glowing through), so the skin's edge came in a little (08: 2199 -> 1538 px) and the
  paler pink at its soft edge is now found too ("ear faint pink"), each piece decided: all his skin seen through
  the hairs, not touched. Honest note, on the sheet: the hair-over-skin line moved with the ear fur's lightness, so
  331 px kept before are now hairs over the skin (fur, the owner's rule; 08: 150, 03: 149, 04: 32; 0.6 L* past
  the line on average). I first wrote "nothing kept is now fur" before checking; checked, it was wrong, corrected.
- **His ears' darker grey-brown marking** (the owner's "little brown spot"): new element `EAR_MARK` (not touched),
  found on each ear by the peets' half-way rule outside the skin, every zone decided in `tools/light_spots.py`:
  36 zones kept (the cupping fur and tip spot in 03, the rim band in 05, the brownish fold inside 06's near ear,
  creases and dark hairs at the ear bases, the grey back of his other ear in 04, ...); his white hair tips over the
  dark brown background at his outline left out like his edge (03: 4 pieces; 06: 2 places), each seen up close.
  Anchor: none (darkest zone 8 L* below the fur around it, the rule needs 10).
- **Strict box check:** every ear box now changes nothing (the five ear entries in `BOX_CUTS_NAMED` removed; only
  08's left peet stays named). To get there, darker zones that ran on past the bottom of four ear boxes were looked
  at up close and found to be the same things, so those boxes grew: 03 (bottom 373 -> 385), 07 (405 -> 417, left
  555 -> 545), 06 near ear (325 -> 352: brings in the pink spot at its base, joined to its skin by bits between the
  hairs, only flagged "darker" before, now his ear skin), 06 far ear (305 -> 332: grey at the base of its back).
- Catalogue: 45 -> 119 entries (74 for his ears); `ear skin`, `ear faint pink`, `ear mark` kinds; the test that every spot is decided
  now covers his ears (and the small bits, decided per photo). New test: ear skin is the same whatever its box.
- Review sheet (2 pages): `docs/images/review/2026-12-10_ears_1.png`, `_2.png`: 1) his ear skin, faint pink and the
  hairs over it, numbered; 2) his ears' darker zones, numbered; 3) a question: should his ears' fur keep its own
  colour (darker in most photos and a little pinker than the head fur right beside it, a* +3.4 to +5.0 against +2.1
  to +3.4), like his nose's pink fur? My recommendation: yes. `python tools/light.py ears` rebuilds it.
- Tests: 102 passed. check.py: does not exist.
- **Owner's answer (same day):** item 3, "Yes, I think the ear fur should be answered differently": his ears' fur
  becomes its own part, light out, its own colour kept (like the pink fur around his nose). Items 1 and 2 stand.
- **Next:** his ears' fur as its own part: first a line at each ear's base (where his ear fur ends), drawn by looking
  and shown to the owner before it is used; then L1 (each photo's own surface directions).

## 2026-12-12 — Session 9: where his ears end (one line at each ear's base), FIRST PASS, NOT YET VERIFIED BY THE OWNER
- The owner: "alright" -> the Next step named last time: a line at each ear's base, drawn by looking, shown first.
- Photos used: `by_angle` 08, 03, 07, 04, 06, 05, 09 (every photo that shows an ear; 17 and 10 show none), and the
  anchor's approved ear part for comparison. Expression edits never used.
- New `tools/ear_lines.py`: smooth curves (sub-pixel, Catmull-Rom) drawn by looking at full-resolution close-ups with
  the lightness contrast-stretched, following the owner's rule for the front photo ("cut it off right as you get to
  the flat part", "down to where the outline turns into the head's side"). Each ear is the part of him the curves cut
  off, found from a point on it; a curve that does not close is caught (an ear would be over 12% of him). 12 ears in
  7 photos: 08 (both; the one on the left of the photo was never searched), 03, 07, 04 (both), 06 (both), 05 (both),
  09 (both, lying back inside his outline: closed loops). STATUS inferred; used for nothing until approved.
- Checked on every photo at 3-4x, outlined on the photo and with contrast. Caught before showing (lesson 51): 06's
  near ear and 09's ear on the right of the photo first took in head fur; moved to the notch in his outline and to
  where the shading and the fur's flow change. The others re-checked for the same cause: no change.
- Review sheet (2 pages): `docs/images/review/2026-12-12_ear_bases_1.png`, `_2.png` (`python tools/ear_lines.py`):
  1) from the front and sides (08, 03, 07, with the approved front-photo ears); 2) from behind (04, 06, 05); 3) from
  above (09); 4) 07's lobe behind his ear: part of this ear (counted so), his other ear's tip, or his head?
  5) 05, between his ears: two ear backs meeting at a crease (counted so), or the back of his head?
- New tests/test_ear_lines.py (5): a curve cuts off just its cap; a curve that does not close is caught; every
  photo's ears hold their points, only him, never share a pixel, every open curve ends off him or across another.
- Tests: 107 passed. check.py: does not exist.
- **Next:** the owner's answers to the sheet (lines to move, 07's lobe, the middle of 05). Then, with the lines
  approved: his ears' fur as its own part (light out, its own colour kept), and the spot-by-spot pass for the ears
  never searched (08's right ear, 04's far ear outside its old box, both ears in 09). Then L1.

## 2026-12-13 — Session 10: his ears end at the notch (the owner's answer), FIRST PASS OF THE FIX, NOT YET VERIFIED
- The owner, of the ear-base sheet: "everything seems sensible except 4 and 5, both of which you made his ears extend
  down into parts of his anatomy they shouldn't be". Recorded in DECISIONS, with the cause (lesson 52).
- Photos used: `by_angle` 07, 05, 03, 06, 04 (and every ear line's photo for the re-check: 08, 03, 07, 04, 06, 05).
- Fixed: 07 stops at the notch behind his ear (676,369), cut along where the ear's streaky fur ends down to the
  approved base: the lobe behind is out (29152 -> 25977 px). 05: each ear's inner edge from the notch beside the V
  ((513,181), (606,183)) straight down to its base, along where the ear's coarser fur ends (measured: lightness
  texture rises at about x 595-600 and 515-520); the back of his head between them (21575/22278 -> 18019/16854 px).
- Same cause, re-checked at every place a line meets his outline (16 places, 4-6x, with contrast): 03's bump in front
  of its ear is the same shape and fur as 07's lobe: cut at its notch (681,266) (32877 -> 32157 px), shown to the
  owner as a change to a line they had passed. Five small flares past a notch (06 near and far, 05 both outer bases,
  04 far ear) are the ear's own shaded fur running on, like the front photo's approved flare: kept, shown. The rest
  meet his outline at the corner where the ear's edge turns into his head.
- `tools/ear_lines.py`: `FIRST_DRAWN` (the lines as first shown), `CUT_AT_NOTCH`, `KEPT_FLARES`; `ear_regions` takes
  curves; `python tools/ear_lines.py` builds `docs/images/review/2026-12-13_ear_bases_fixed*.png`. Tests: the lines
  pass through their notches, the lobe and the back of his head are not ear, the kept flares are ear.
- Review sheet: `docs/images/review/2026-12-13_ear_bases_fixed.png` (1 page): 1) 07 fixed; 2) 05 fixed; 3) 03 fixed
  by the same cause: keep the cut?; 4) five flares checked and kept: should any go?
- Tests: 109 passed. check.py: does not exist.
- **Next:** the owner's answers (3 and 4). With the lines approved: his ears' fur as its own part (light out, its own
  colour kept), and the spot-by-spot pass for the ears never searched (08's right ear, 04's far ear outside its old
  box, both ears in 09). Then L1.

## 2026-12-13 — Session 11: the light starts (L1, L2 and the anchor's light test), FIRST PASS, NOT YET VERIFIED BY THE OWNER
- The owner: "I think we've beaten around the bush enough, and I am getting antsy to start this thing". Taken as: the
  ear-base fix sheet's recommendations stand (03's bump cut, the five flares kept), L0 is closed, the light starts;
  ask only what is genuinely the owner's (DECISIONS, "Enough review rounds: start the light").
- Photos used: the anchor and `by_angle` 17, 08, 03, 07, 09, 10, 04, 06, 05 (the ten the 3D work uses). Not 01 or
  18 (the anchor's own moment), not 11-16 or 02 (not placed in the room yet).
- **His ears' fur, its own element** (`EAR_FUR` in `tools/light.py`, 18): inside each ear's line, fur that is not skin
  or marking. Its light will come out with its own colour kept, never pulled to his white. Anchor 13324 px; 08 15754,
  03 22141, 07 18394, 09 35951, 04 12139, 06 22798, 05 32089 (17 and 10 show no ears). L0 re-run (3.5 min).
  - His white changed slightly: it had taken 2312 px from his ears; now it is all head fur: sRGB [220,210,203],
    Lab [84.9,1.9,4.8] (was [221,211,203], [85.1,1.9,5.0]).
- **L1, his shape for light** (`tools/light_fit.py`): each photo's own MoGe-2 surface, placed as approved, smoothed
  with a 0.5 cm Gaussian; directions face its camera. Checked: no fitted pixel's direction points into his body; the
  odd directions at the very edge are outside him and never used.
- **L2, each photo's light** (12 numbers: main light direction, softness and colour; fill from above; fill from
  below), robust fit on his white fur only (no peets, ears, nose fur, form, flags, whiskers, edge, or more than 80
  deg edge-on). Down-weighting edge-on pixels was tried on the anchor: 1-2 deg, no change in error, not used.

  | photo | fur px fitted | overfitting (tested/fitted) | explained (px / half cm) | dE median / p95 | light overall: deg from up toward his right / toward his forward |
  |---|---|---|---|---|---|
  | anchor | 480769 | 1.078 | 0.872 / 0.926 | 4.57 / 11.24 | 31.7 / -32.4 |
  | 17 | 936245 | 1.004 | 0.799 / 0.873 | 4.70 / 12.77 | 22.4 / -37.9 |
  | 08 | 429579 | 1.011 | 0.808 / 0.896 | 3.77 / 11.84 | 39.7 / -0.7 |
  | 03 | 528350 | 1.016 | 0.856 / 0.941 | 3.56 / 10.41 | -7.6 / -25.8 |
  | 07 | 488966 | 1.065 | 0.821 / 0.907 | 4.05 / 11.07 | -5.0 / 25.4 |
  | 09 | 606145 | 1.202 | 0.811 / 0.923 | 2.34 / 8.41 | 44.9 / -31.9 |
  | 10 | 443702 | 1.204 | 0.713 / 0.803 | 4.17 / 15.02 | 108.6 / 52.3 (he is belly up: "up" for him is down) |
  | 04 | 538739 | 1.014 | 0.902 / 0.963 | 4.13 / 10.49 | -29.1 / -10.0 |
  | 06 | 523401 | 1.104 | 0.926 / 0.971 | 3.05 / 8.60 | -4.6 / 41.4 |
  | 05 | 555558 | 0.951 | 0.931 / 0.971 | 3.53 / 9.10 | -26.3 / 27.4 |

  Each photo's light is in his own frame, and he sat differently to the room's lamps each time, so they differ.
- **Cross-check:** the anchor's light as a whole is 31.7 deg from up toward his right, against the earlier 33: it
  agrees. The fitted main light alone said 75 deg; the fill from above had taken the "from above" part (lesson 53).
- **The light test** (L5 check 1, the anchor): his white in one colour under the fitted light, against the photo.
  Explained 0.872 pixel by pixel, 0.926 over half a cm; dE median 4.57, p95 11.24, worst 45.3; left-over lightness
  over half a cm median 2.2, p95 7.3 L*. `docs/images/light/l2_light_test_anchor.png` (photo | his white under the
  light | left over: red where the model is brighter, blue darker), and full-resolution crops of his face, both
  sides, top and ears, and peets (`l2_light_test_anchor_crops.png`), all viewed at full resolution.
- **Stopped, per the plan** ("the light test leaves big patches that no plausible light explains"). Mean left-over
  L* by zone (+: the model brighter than the photo): top of his head and forehead -4.8; cheeks +3.2, +4.6; his left
  side by the neck seam -6.4; lower chest between his peets +5.6; his right peet -4.9. The most general distant light
  (27 numbers) leaves the same: -4.9, +2.6, +5.1, -5.7, +6.1, -5.8 (`python tools/light_fit.py distant`). So no
  light that depends only on which way his fur faces explains them. Likely causes, not yet told apart:
  - **His own body shading himself:** his chest sits under his head and between his peets, so less of the room's
    light reaches it; the top of his head sees all of it. Matches the chest (+) and the top (-).
  - **His shape:** by the neck seam on his left, the surface dips into a crease (directions pointing well down),
    deeper than his fur looks; the model darkens it, the photo does not.
  - **Light from nearby:** the floor's warm bounce on his peets.
  - **His colour:** a greyer chest or whiter crown would look the same in one photo.
  - Why it matters for L3: its rule ("a broad leftover in the same place in two or more photos is his colour") cannot
    tell his own shading from his colour, because his head shades his chest in every photo. Left as is, that shade
    would be painted into his fur and doubled when he is lit again.
- Tests: `tests/test_light_fit.py` (5): directions are his; a known light is found again; stray hairs cannot pull
  it; the checkerboard; the general light reproduces the 12-number one. Full suite: 114 passed. check.py: does not exist.
- **Next (withdrawn 2026-12-13, lesson 54):** add his own shading to the light: how much of the room each spot of him can see, from his shape (the
  chest under his head, between his peets), then the light test again. If the chest and crown patches shrink, that
  was the cause; what is left by the neck seam is his shape's crease, checked against the other photos. Then the
  deferred ear spot pass (08's right ear, 04's far ear, 09's ears), then L3.

## 2026-12-13 — Session 11 (cont.): the owner's answer; a first look at the Fullbright Bnuy, FIRST PASS, NOT YET VERIFIED
- The owner: "The reason the fur down there is darker is because he's standing on the navy. Remember? ... You just
  smoothed out everything. ... It should be just as detailed and identical to the normal image when put in the same
  lighting, just that it is normally just his fur texture, light independent." Recorded in DECISIONS ("The Fullbright
  Bnuy keeps every hair; only the environment comes out"), with the cause (lesson 54): I reasoned from the numbers
  without re-reading the recorded facts (the navy blanket), proposed taking his own shade out against the owner's
  2026-12-08 decision (withdrawn), and sent the light test (smooth by design) instead of his true colour.
- Photos used: the anchor.
- **First look at his true colour** (`python tools/light_fit.py fullbright`): the photo divided by the fitted light,
  pixel by pixel, on his fur (white, ears', nose's, form, flagged); not touched, whiskers and edge kept as the photo.
  Relit with the same light: 637,497 of 637,497 pixels identical to the photo. 19,951 of 566,276 true-colour pixels
  pass 1.0 (where the light is too dark). Pictures `docs/images/light/l3_first_look_anchor.png` (photo | light alone |
  true colour | relit) and `_crops.png` (face; chest and peets), viewed at full resolution.
  - Kept: every hair, his greys, the seam from his mouth, his pink nose fur.
  - Still wrong: a little navy grey-blue left in the middle of his lower chest; too warm and bright under his chin and
    on his peets; what is kept as the photo (mouth, eye rings, peet marks, whiskers, wisps, the 4 px edge) still
    carries the photo's light, so it looks darker against his brightened fur.
- Tests: full suite 114 passed. check.py: does not exist.
- **Next** (replaces the one above, which went against the owner's 2026-12-08 decision): the navy blanket as a
  surface under him, its glow on each spot by how much of it the spot faces and how close it is; then the true colour
  and the light test again.

## 2026-12-13 — Session 11 (cont. 2): fixing the Fullbright Bnuy (owner first), FIRST PASS, NOT YET VERIFIED
- The owner: "Pin that navy step somewhere. First comes fixing the Fullbright bnuy ... tons of areas look weird,
  jagged, or unaffected ... he has some weird unnatural luminous quality ... way brighter than he should be ...
  without changing the pixel identical effects of relighting him." Navy step pinned (LIGHT_PLAN, "Pinned").
- Photos used: the anchor.
- What was wrong, measured:
  - Unaffected: 71,221 of his pixels kept as the photo (whiskers and wisps 27,503; fur with no surface direction
    15,669, my bug; the 4 px rim 12,166; eyes, rings, nose, mouth, peet marks). Each meets brightened fur with a hard
    edge: the jagged look.
  - Luminous: his true colour sat at his most directly lit white everywhere (L* 85 against the photo's 63), plus hot
    spots where the light was too dark (52,656 px far brighter than his white, 19,951 blown out).
  - Re-measuring his white where the fitted light falls most directly (a plan step I had skipped) moved it only 3%:
    [217,207,199] against [220,210,203]. Not the cause.
- Tried and rejected: taking every broad leftover out as light (per channel, 1 cm). It removed the hot spots but
  flattened his coat (owner: "all three look really flat ... Not just monochrome"; a* variety 0.78 -> 0.20). Lesson 55.
- Owner's answers (sheets: kept parts, three whites): "Yes, all of them" (the same smooth light out of every part of
  him); his true colour "how he really looks, minus the shadow". DECISIONS updated.
- Now (`python tools/light_fit.py fullbright`):
  - one smooth light over all of him, read off his fur's surface directions only, carried over everything else (holes,
    his form, his ears, the parts that are not fur), smoothed over 1 cm;
  - the same light out of every pixel of him;
  - his white: his head's fur as it looks in the anchor (approved head region), sRGB [179,175,178];
  - no blanket correction.
- Results (anchor): relit 637,497 of 637,497 pixels identical; none of his fur past full white; variety (check 8)
  photo -> true colour: a* layers 0.78 -> 0.82, b* 6.0 -> 3.7, L* 13.4 -> 4.5 (the shadow out), single hairs kept.
  Viewed at full resolution: face, both sides, top and ears, peets (`docs/images/light/l3_first_look_anchor_crops.png`).
  - His neck seam under his mouth: had come out bright yellow with a jagged edge (its light came from the dip in the
    surface); now a soft darker greyish band, as in the photo.
  - His ears (Sensitive Bnuy Area): his right ear looks greyer than in the photo because his whole right side was
    the most lit; traced down through it, ear and head keep the photo's relation (L* 86 vs 84-85 in the photo, 72.6
    vs 72-73 in his true colour). His ears take the light of his head around them (careful choice; no measurable
    difference).
  - Still showing: some of the navy's lavender-blue on his lower chest (pinned step); a faint warm spot by the fold on
    his left side; his right side 1-3 L* darker than his left.
- Tests: 9 in `tests/test_light_fit.py` (new: a flattened coat is caught; the smooth fill). Full suite 116 passed.
  check.py: does not exist.
- **Next:** the owner's look at the fixed Fullbright Bnuy. Then the pinned navy step.

## 2026-12-14 — Session 12: the lavender out, his detail back (owner's request), FIRST PASS, NOT YET VERIFIED
- The owner: "Remove the lavender without making him any flatter. Try to re add detail that was smoothed out via any
  means without messing up the Fulbright Bnuy." Recorded in DECISIONS ("The lavender comes out, his detail comes
  back, nothing flatter"), with the causes (lesson 56).
- Photos used: the anchor (his true colour); all 10 measuring photos (anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05)
  for his white's hue.
- What the lavender was, measured:
  - his white's hue (the anchor head's fur, b* -1.2: the anchor's cool light) tinting all of him;
  - the navy blanket's blue growing down his face and chest (photo b*: forehead +1, cheeks -3.6, muzzle -5.1, chest
    -11 to -12.6). No light from far away gives it: the 12-number light, a 15-number one (a front fill), a blue
    channel from any distant light, and any distant light (27 numbers) all leave his lower face about 5 b* bluer
    than his forehead; the blue-channel ones also made a cream streak down his forehead (b* 6.4 against 2.8 beside
    it; photo 1.9 against 1.0). Not used.
- Now (`python tools/light_fit.py fullbright`):
  - his white: the anchor head's lightness, its hue from every photo (`his_white`, `his_white_hue`): sRGB
    [182,174,173], Lab (71.8, 2.6, 1.5);
  - the blanket's blue read off his white fur over 2 cm, along the blanket's colour only, counted from his up-facing
    fur, only bluer comes out (`blanket_read`). A first version took every colour leftover out; it cost his peets
    2.7 b* of cream and his ears 1.5 of peach and halved his pink's variety at 1-3 cm (lesson 55's cause again), so
    it was narrowed before anything was shown;
  - the light's brightness over 2 cm (was 1 cm), its colour over 1 cm. Tried and not used: brightness over 3 cm
    (more of his broad shade left in, 43% more hot spots); sizing the light band by band to what the photo shows
    (kept nothing more); by depth into him (unstable).
- Results (anchor; `data/scene/light/l3_first_look.json`):
  - relit, 637,497 of 637,497 pixels identical;
  - b* photo -> true colour: forehead +1.0 -> +3.3, muzzle -5.1 -> +1.0, cheeks -3.6 -> +0.3, middle of chest
    -12.6 -> 0.0, his right side +4.6 -> +3.8; peets -0.8 -> +9.1 (their cream, kept); ears' fur +5.2 -> +4.8;
  - detail by size (`by_size`, new; check 8): L* at 1-3 cm 3.43 in the photo, 2.27 last time, 2.50 now; every band
    finer than 1 cm at least the photo's; his pink's variety kept (a* layers 0.78 -> 0.77);
  - far brighter than his white 30,253 -> 35,613 px; past full white 0 -> 40 px;
  - his ears against the fur beside them: photo L* -2.9, a* +0.8, b* 0.0; now -3.7, +0.7, -0.9 (as last time);
  - the pink by his nose (check 7): above the white fur around it +2.81 in the photo, +3.09 now; above his white
    4.13 in the photo, 3.94 now (his white's a* rose 2.3 -> 2.64): 0.19 toward his white, for the owner.
- Viewed at full resolution: face, both sides, top and ears, peets (`docs/images/light/l3_first_look_anchor_crops.png`),
  the 3x edge of his left side, and before/after (`docs/images/light/l3_before_after_anchor.png`). Lavender gone from
  his face, sides and top; every hair kept; the grey bands by his nose kept. Still showing: his left side beige (a
  warm leftover of the light model, left for L3's rule across photos); his lower chest darker (the pinned navy step,
  its darkening only now).
- Correction: my last entry said 9 light tests; there were 7. Now 9 (new: only the blanket's blue comes out, his
  hairs and warmth stay; detail by size).

## 2026-12-14 — Session 12, continued: his white fixed, evened, more detail (owner's request), FIRST PASS, NOT YET VERIFIED
- The owner: "Fix his white, make it more detailed, and fix the weird artifacts of the original lighting in the form
  of how his color changes a lot". Asked what was off about his white: "All of these, to an extent. It is just
  slightly off in many ways. Generally, his white in the photo is just his white. Like, there are some areas
  affected by the lighting but the issue is that his actual, true, natural white is being affected by something and
  pulled towards beige." Recorded in DECISIONS ("His white is the photo's white"), cause in lesson 57.
- Photos used: the anchor (his true colour); all 10 measuring photos for the hue cross-check.
- Now (`python tools/light_fit.py fullbright`):
  - his white: his forehead as the photo shows it, sRGB [204,198,197], Lab (80.4, 2.0, 1.1). The second pass had his
    forehead beiger and darker than the photo (b* +3.3 vs +1.0, L* 77.1 vs 81.2);
  - his white fur's colour evened over 1 cm, all of him at once (`colour_evened`); his brightness untouched;
  - the light's brightness over 3 cm (was 2 cm);
  - no glow brighter than his white (`brighter_than_his_white`, over 0.5 cm): his right peet only.
- Tried and not used:
  - evening each part on its own: a seam on the peet line, b* jumps of up to 9.5. Over all of him at once: at most
    2.8, mean 1.0;
  - also evening his brightness over 6 or 10 cm: more hot spots (12,028-15,382 px far brighter), and his shade
    under his chin is his (2026-12-08);
  - colour over 2 cm: it smeared the chest's blue across the peet line (peets b* 5.0, chest -2.0).
- Results (anchor; `data/scene/light/l3_first_look.json`):
  - relit, 637,497 of 637,497 pixels identical;
  - b* photo -> true colour: forehead +1.0 -> +1.2, muzzle -5.1 -> +1.4, cheeks -3.6 -> +0.3, top of chest -11.2 ->
    +1.5, middle of chest -12.6 -> +0.3, his right side +4.6 -> +1.3, his left side -2.5 -> +1.1, peets -0.8 -> +2.7,
    ears' fur +5.2 -> +1.7. Second pass: from 0.0 to 9.1;
  - detail, L* by size (photo / second pass / now): 1-3 cm 3.43 / 2.50 / 2.81; finer bands 1.82, 0.97, 1.79, all
    above the photo's;
  - past full white 40 -> 0 px; 4,137 px of single hairs more than 7 L* above his white (35,613 before, against the
    darker white);
  - his right peet: the fitted light puts it in shade, so it glowed (L* 95-99). Now taken down to his white (9,004
    px, at most 1.48x); its fluff and toe marks show again.
- Not met, shown to the owner:
  - check 8: his colour at 3-10 mm is below the photo's (a* 0.17 vs 0.22, b* 0.60 vs 0.89), and colour layers
    measure like lesson 55's flat version (a* 0.21, b* 0.88). His greys stay (L* layers 6.3) and so does each
    hair's colour;
  - check 7: the pink by his nose is +2.80 against the fur around it (photo +2.81, exact), but 3.03 above his
    white, against 4.41 in the photo. The 1.4 is the muzzle's violet tint, which came off the fur around it too.
- Viewed at full resolution, photo | second pass | now:
  - face, both sides, top and ears, peets (`docs/images/light/l3_before_after_anchor.png`);
  - 2x: his eyes, nose and mouth, chin, ears, both peets, and the peet line.
  - Beige gone; no seam on the peet line or at his chin; his eyes, rings, nose, mouth and marks keep their look
    against the fur around them.
  - Still showing: a small warm spot in the dip on his left side (finer than 1 cm); a narrow cream band along the
    bottom of his left peet (finer than 1 cm, close to the photo's look); his chest darker under his chin (his own
    shade, and the pinned step's darkening).
- Tests: 12 in `tests/test_light_fit.py`. New: his white evened but his hairs, greys and marks stay, with no seam;
  the smooth fill refuses to run with nothing known (per-part runs had hung); a glow brighter than his white goes
  into the light and nothing else does. Full suite: 121 passed. check.py: does not exist.
- **Next:** the owner's look at the third pass (his white, his ears' colour, checks 7 and 8). Then the pinned navy
  step (its darkening).

## 2026-12-14 — Session 12, continued: the relight test (owner's request), FIRST PASS
- The owner on the third pass: "I like it. No notes." Then: "It looks entirely like him when the light is applied
  now, right? Test both the light from the photo plus other lighting perspectives. Let's make sure that he looks
  sensical and normal from all lighting conditions, so that we haven't just madfe something weird specifically for
  this." Recorded in DECISIONS ("He must look like himself under any light"), LIGHT_PLAN L5b ("Relight test").
- Photos used: the anchor (his true colour, lit again); all 10 photos' fitted lights; photo 10's own true colour
  for his chest; photo 17 looked at and not used as evidence (its light is from above too).
- New (`python tools/light_fit.py relight`):
  - `gentle_light` (the light-building step, taken out of `true_colour`; his true colour is unchanged:
    `true_colour_same_as_the_fullbright` true);
  - `relight`, `relight_checks`, `photo_light_left_in`, `STUDIO`;
  - `data/scene/light/l5b_relight.json`;
  - pictures in `docs/images/light/`: `l5b_relight_photo_light.png` (photo | relit | difference x50 | the 12-number
    light alone), `l5b_relight_other_photos.png` (each photo next to him under its light), `l5b_relight_studio.png`,
    `l5b_relight_crops.png` (full resolution: from his left, from his right, from below, a warm lamp).
- Results (anchor):
  - the photo's light: 637,497 of 637,497 identical (by construction; not the test);
  - 17 other lights: 16 sensible, his zones following the light 0.81-0.98; at most 119 px past full white; no glow
    or seam at full resolution (face, sides, top and ears, peets). Under photos 03-06's lights his front is
    lavender: the room's cool fill, with the lamp behind him;
  - the one thing: his chest under his chin, 14-19 L* below his white in his true colour, stays dark when lit from
    below (photo 10's light: 0.12) or the front;
  - photo 10, where light falls straight on his chest, with its own light out (`true_colour("10", reference=None)`;
    relit 669,485 of 669,485 identical; boxes x 400-520 and 640-760 by y 230-320 beside his nose, x 480-700 by y
    400-500 under his mouth, x 470-670 by y 500-620 between his front peets): chest 88-91 L* against his face 83. So
    the anchor's dark chest is the anchor's light, not his colour;
  - the photo's light still in his true colour: broader than 3 cm correlation 0.92 but small (L* spread 10.7 -> 3.4:
    mostly his chest); 1-3 cm 0.57 (photo 0.79: his layers and tufts, by design).
- Tests: 13 in `tests/test_light_fit.py` (new: relit, he is bright where a new light falls). Full suite: 122 passed.
  check.py: does not exist.
- **Next:** the owner's call on the shade his head casts on his chest (DECISIONS, 2026-12-08 vs this test); then the
  pinned navy step (its darkening), which this test shows is needed.

## 2026-12-15 — Session 12, continued: the Fullbright Bnuy, fourth pass: only the light comes out, FIRST PASS
- The owner on the third pass: he is "still... flat"; "you sorta mistook "fullbright bnuy" for "let's average out
  his color and brush it over his whole little round body."" They want "a purely subtractive thing- figure out how
  the light affects the color, where it affects it, and subtract it, leaving the true color. We don't change his
  color or smooth out actual differences". Their examples:
  - "Cream peet is actually cream. Like, his peets are lighter";
  - "you smoothed all the variations";
  - "his little pink nose and black eye markings are less vibrant, even his mouth looks less dark, you equally
    brightened everything".
  Recorded in DECISIONS ("Only the light comes out; nothing else"), lesson 58, and LIGHT_PLAN (his white, the
  fourth pass, the navy step, L5b's second run).
- Photos used: the anchor only (its true colour and its relight; the other 9 photos' fitted lights for the relight
  test).
- **Cause (lesson 58):** three things came out of him that were not light:
  - his colour evened over 1 cm;
  - a cap at his forehead's brightness;
  - the light on his forehead, his most brightly lit spot, set to 1, so taking the light out could only brighten
    him (528,399 of 637,497 pixels lighter than the photo, his marks with them).
  Behind it:
  - my 2026-12-14 question listed his real variation as a fault;
  - lesson 55's cause again: broad colour read as light without evidence;
  - I reported check 8's warning instead of stopping.
- **Changed (`tools/light_fit.py`):**
  - Only the fitted 12-number light comes out, on his shape, brightness over 3 cm and colour over 1 cm. Removed:
    `colour_evened`, `brighter_than_his_white`, `blanket_read` and their helpers (`colour_left_over`,
    `blanket_blue_measured`, `BLANKET_BLUE`, `UP_FACING`).
  - New `light_scale` / `BRIGHTNESS`: the light's colour on his forehead is white (his hue, lesson 57). Its
    brightness averages 1 over his white fur ("the photo's"), so it comes off both ways. "his forehead's" is the
    other choice, shown to the owner.
  - New `marks_lab`: his Sensitive Bnuy Areas and peets, photo against true colour, in the report.
  - The relight test now counts pixels relit by the photo's own 12 numbers. It measures the light alone on its own
    scale; the old measure clipped with the new brightness, see LIGHT_PLAN.
- **Results (anchor, `data/scene/light/l3_first_look.json`, `l5b_relight.json`):**
  - Relit: 637,497 of 637,497 identical. Also by the photo's 12 numbers as the model carries them: 637,497 of
    637,497. That is new: the third pass's corrections were never carried.
  - The light out both ways: 300,524 px lighter, 317,910 darker. Past full white 0. His white (forehead) L* 66.9,
    sRGB [167,162,161]. At his forehead's brightness: L* 80.4, with 528,399 lighter.
  - His own colours back:
    - his right peet L* 69.4, b* +8.5 (cream, lighter than the rest);
    - his left peet 52.3, +3.4;
    - the rest of his white fur 62.8, -0.2. Third pass: 82.3, +2.8 / 63.5, +2.6 / 75.6, +0.9.
    - Colour layers a* 0.71, b* 3.27. Photo 0.78, 6.01; third pass 0.21, 0.88.
  - Marks, photo -> third pass -> now (L*, chroma):
    - eyes 14.0, 2.6 -> 14.4, 2.2 -> 10.2, 1.8;
    - eye rings 43.7, 3.6 -> 45.0, 2.7 -> 36.5, 2.4;
    - nose 30.1, 14.8 -> 36.9, 12.5 -> 29.5, 12.0;
    - mouth 16.8, 9.4 -> 24.3, 4.6 -> 18.6, 4.4;
    - pink fur by his nose 53.4, 13.4 -> 64.1, 5.6 -> 52.9, 6.7;
    - peet marks 29.9, 2.7 -> 45.7, 3.3 -> 37.1, 4.5.
    Against the fur around them, all within 5 L* of the photo's.
  - Detail by size: L* 1.56 / 0.85 / 1.62 / 2.50 / 2.90 (finer than 1 mm ... broader than 3 cm). Photo: 1.43 /
    0.84 / 1.63 / 3.43 / 10.71. The finer bands are kept. The 1-3 cm band reads lower than the third pass's 2.81
    only because he is darker overall: the same light.
  - Relight, 17 other lights: 16 follow the light, 0.82-0.98; photo 10's 0.12 (his chest, as before). Past full
    white: his right peet under the even light (1,261 px) and from below (2,945); 2,349 under photo 10's light; 986
    of red on his forehead under a warm lamp. That is exposure; the third pass's cap held his peet down.
- **Not met / not decided, for the owner:**
  - His marks' violet is weaker (nose b* -7.5 -> -3.6, mouth -7.8 -> -1.8, pink fur -11.8 -> -3.4). The cause is
    the fitted light's navy fill from below on his lower face. Blanket or his own violet: the pinned navy step or L3
    decides.
  - Blue low on his chest (b* -4.2) and lavender on his lower face (-3.5) stay. It is the navy's blue a light from
    far away cannot give, or his own; the same steps decide.
  - His left peet darker than his right.
  - His eyes and eye rings come out darker than in the photo (the light on his upper face is above his average).
  - His brightness: the photo's (default) or his forehead's. Shown side by side.
- Viewed at full resolution: face and eyes, nose and mouth (2x), peets, lower face, chest and sides. Photo | third
  pass | now | his forehead's brightness (`docs/images/light/l3_fourth_pass_compare.png`); where he came out
  lighter or darker, on top of the photo (`l3_fourth_pass_lighter_darker.png`); the relight sheets and crops. No
  seam, no glow.
- Tests: 11 in `tests/test_light_fit.py`. The three for the evening, the cap and the blanket read are removed. New:
  only the light comes out, both ways. Full suite: 120 passed. check.py: does not exist.
- **Next:** the owner's look, and their choice of brightness. Then the pinned navy step: the blanket as a real
  surface, for its blue and its darkening.

## 2026-12-15 — Session 12, continued: the Fullbright Bnuy, fifth pass: the light follows his shape, FIRST PASS
- The owner on the fourth pass: "It looks good, just, not enough. Do whatever you did but more". Read as: he is still
  flatter and paler than the real him, so keep more of him and take out only the light. The brightness question
  (the photo's or his forehead's) was not answered; the photo's stays the default. Recorded in DECISIONS ("More: the
  light follows his shape") and LIGHT_PLAN (fifth pass, L5b's third run).
- Photos used: the anchor only (its true colour and its relight). The other 9 photos' fitted lights for the
  relight (03, 04, 05, 06, 07, 08, 09, 10, 17). No expression edits.
- **Changed (`tools/light_fit.py`):** the light's directions come from his surface smoothed over 2 cm (new
  `shape_normals`, `SHAPE_CM = 2`). Its brightness and colour are carried over 2 cm along him (`BRIGHT_CM` 3 -> 2,
  `COLOUR_CM` 1 -> 2). Before: worked out on his 0.5 cm surface and blurred across the picture, which mixes the
  light of parts that face different ways and sit side by side in the photo. Still only the fitted 12-number light;
  nothing is read off his colour. `photo_light_left_in` still measures against the raw photo light (0.5 cm, no
  smoothing).
- Tried and not taken (anchor, all with 2 cm normals unless said):
  - brightness over 1 cm: more light out of his chest (top 56.2), but his mouth and nose lighter (22.8, 32.1). The
    light follows the shade inside his mouth, which is his (2026-12-08).
  - colour over 3 cm: more violet in his mouth (b* -5.5) but more of the navy's blue on his chest (-6.0).
  - normals over 3-4 cm: the light back in (left in, broader than 3 cm: 0.92-0.96).
  - brightness over 5 cm (with the old blur): his chest and left peet darker, the photo's shade back.
- **Results (anchor, `data/scene/light/l3_first_look.json`):**
  - Relit 637,497 of 637,497 identical; past full white 0. 305,635 px lighter, 314,457 darker than the photo. His
    white (forehead) L* 65.7, sRGB [164,159,158].
  - Fourth -> fifth: median 1.4 Delta E; 26% of him changes by more than 2, 0.5% by more than 5. Mostly lighter just
    under his mouth and on his chin, a little darker on his upper head. A small step.
  - More light out: broadest L* spread 2.90 -> 2.16 (photo 10.71); chest top/middle L* 51.4/55.1 -> 53.2/57.3.
    Light left in: 1-3 cm 0.57 -> 0.42, broader 0.92 -> 0.85.
  - More of him: b* layers 3.27 -> 3.80 (photo 6.01). Marks, b* and chroma, photo -> fourth -> fifth:
    - mouth -7.8, 9.4 -> -1.8, 4.4 -> -4.6, 6.4;
    - pink fur by his nose -11.8, 13.4 -> -3.4, 6.7 -> -5.9, 8.0;
    - nose -7.5, 14.8 -> -3.6, 12.0 -> -4.2, 12.6.
  - Marks, L*, photo -> fifth: eyes 14.0 -> 10.0, rings 43.7 -> 36.0, nose 30.1 -> 30.4, mouth 16.8 -> 20.1 (fourth
    18.6), pink fur 53.4 -> 54.3, peet marks 29.9 -> 37.7.
  - Peets: right L* 70.3 b* +10.6, left 53.4 +4.5, the rest 62.3 0.0.
  - His neck seam is kept: down his middle, 14 L* below the chin fur above it (fourth 14, photo 15).
  - Costs: his mouth 1.5 L* lighter than the fourth pass; the top of his chest bluer (b* -1.2 -> -4.9), the navy's
    blue for the pinned step.
- **Relight (`data/scene/light/l5b_relight.json`):** by the photo's 12 numbers as carried, 637,497 of 637,497
  identical. Every light follows his shape better: photo 10's 0.12 -> 0.39, from the front 0.84 -> 0.90, from below
  0.82 -> 0.93, the rest 0.91-0.99. Past full white, the same places and somewhat more: his right peet under the even
  light (2,295) and from below (3,694), photo 10's light (3,270), red on his forehead and ears under the warm lamp
  (1,781). Exposure.
- Viewed at full resolution: face and eyes, nose and mouth (2x), peets, lower face and chest, the chin and neck seam
  (1x), the relight sheets and crops. Photo | fourth pass | fifth | fifth at his forehead's brightness
  (`docs/images/light/l3_fifth_pass_compare.png`); lighter or darker than the photo, plus the change from the fourth
  pass (`l3_fifth_pass_lighter_darker.png`). No seam, no glow.
- Tests: `tests/test_light_fit.py` 12. New: the light follows the way each part faces (a ridge: the side facing the
  light lit, the other not, right up to the ridge; bumps finer than 2 cm do not change the light). The relight test's
  surface now has positions. Full suite: 121 passed. check.py: does not exist.
- **Next:** the owner's look. If "more" means a bigger change than this: the biggest piece of light still in him is
  the navy blanket's shade and blue on his chest. That is the pinned navy step, which the owner pinned for after
  the Fullbright Bnuy. Their brightness choice is still open.

## 2026-12-15 — Session 12, continued: the Fullbright Bnuy approved; his forehead's brightness
- The owner on the fifth pass: "okay, I like this. Take his forehead's brightness as the fullbright bnuy one, going
  forward, when it comes to Fullbright Bnuy, since that's the one where he is actually fullbright. I especially love
  the soft, cool daylight. That literally looks like the original photo, just without him being on the lavender
  blanket. Way to go, I love it." Recorded in DECISIONS ("More: the light follows his shape", approved; "The
  Fullbright Bnuy's brightness is his forehead's") and LIGHT_PLAN ("His white for the true colour", fifth pass).
- Photos used: the anchor (its true colour); the other 9 photos' fitted lights for the relight.
- **Changed:** `BRIGHTNESS = "his forehead's"` in `tools/light_fit.py` (was "the photo's"); statuses say
  approved. A test pins the owner's choice. Nothing else changed: the light, its sizes and the relight are the
  fifth pass's.
- **Results (anchor, `data/scene/light/l3_first_look.json`):**
  - Relit 637,497 of 637,497 identical.
  - His white (forehead) L* 80.4, sRGB [204,198,197]; the rest of his white fur 76.4. 527,144 px lighter than the
    photo, 90,415 darker.
  - Marks, L* (against the fur around them; photo's in brackets):
    - eyes 14.7 (-59.7; -56.0);
    - eye rings 45.3 (-27.6; -25.6);
    - nose 38.7 (-34.8; -33.0);
    - mouth 26.5 (-9.4; -6.9);
    - pink fur 66.9 (-7.5; -7.3);
    - peet marks 47.4 (-19.2; -12.9).
  - Peets: right 85.8, b* +12.0; left 65.8, +5.3.
  - Past full white in his true colour: 3,723 px of his fur, nearly all the middle of his right peet (his lightest
    fur). Kept as is, not clipped (lesson 58); only pictures clip it, and there its very middle looks a little
    washed out. Whether that brightness is his or the light near the blanket is for the L3 test across photos.
- **Relight (`data/scene/light/l5b_relight.json`):** identical to the fifth pass's run, every number and every
  picture. He is exposed like a camera, so the brightness number cancels. The soft cool daylight the owner loved is
  unchanged.
- Tests: 12 in `tests/test_light_fit.py`; full suite 121 passed. check.py: does not exist.
- **Next:** the pinned navy step (the owner, 2026-12-13: "Pin that navy step somewhere. First comes fixing the
  Fullbright bnuy"; the Fullbright Bnuy is now approved). After it, L3: his true colour from the other photos, and
  the across-photos test that decides what is his and what is light (his right peet's brightness, the lavender on
  his lower face, the violet by his nose).

## 2026-12-15 — Session 12, continued: the navy blanket step, its surface measured by depth rays (FIRST PASS)
- The owner: "Do the navy blanket step. Make it so the little Bnuy exists on a cozy little navy blanket in his
  little world". Then, of my first try (a flat blanket with made-up folds, never committed): "What if instead of
  doing this, you used the same depth technique you did for the Bnuy himself? You send out rays to the blanket, and
  you meticulously recreate the surface the little bun is standing on". The owner also sent the photo the anchor was
  cut from, and said the photo I had first used (01_front) is a different moment from the anchor (DECISIONS, "The
  anchor and 01_front are different moments"; index.json not changed, asked).
- **Photos used:** the anchor (his fur, for the light test; his pixels in his world); the photo the anchor was cut
  from (the owner's, in the session; NOT in the repo, it shows their home): the depth run, the blanket's points and
  its brightness. Only the blanket's shape and summary numbers are committed. 01_front: looked at, then dropped.
- **New: `tools/blanket.py`** (replaces the flat blanket); `tests/test_blanket.py` (6 tests).
  - `measure`: MoGe-2 (now at microsoft/moge-2-vitl-normal, same weights; `tools/visible_depth.py` MODELS updated)
    on the original photo. It is placed by `visible_depth.place` (new optional `frame`), from the pixels of him only:
    lens 1164.3 px, scale 0.2284, camera 11.86 cm up, 13.26 cm from his nose (the owner remembered about 15.2), top
    of his head 15.64 cm.
  - Blanket pixels: dark and blue, at least 6 px from his outline: 374,463.
  - Heights per 0.5 cm: 758 cells measured (median 315 rays each; spread within a cell 0.09 cm, p90 0.32). The rest
    inferred and marked: under him flat at 0; elsewhere filled smoothly, settling to 1.0 cm over 4 cm.
    `data/scene/blanket_surface.json` (shape only), `data/scene/blanket.json` (colour numbers, its light on him).
- **The surface (first pass, `docs/images/world/blanket_surface.png`).** He sits in a shallow dip.
  - In front of him 1.06 cm (p10-p90 0.46-1.48).
  - Beside his right side 0.07 (-0.51-0.53); beside his left 1.42 (0.53-2.31).
  - Out on his right 3.0 (up to 3.8); out on his left 5.7 (up to 7.9), right under the owner's hand. That rise may
    be the blanket bunched up, or something else dark blue there: the owner to say.
  - Checked against the photo at full resolution (scratch only, never committed): heights drawn as 1 cm contours over
    the original, crops of both sides and the front. The contours follow the blanket's folds; whiskers over the
    blanket leave thin streaks, which the per-cell median ignores.
- **Its light on him (`python tools/blanket.py light`).** 93,517 spots of him, 64 rays each, against the measured
  surface and its measured brightness. His own body is never in the way (2026-12-08).
  - The blanket fills 67-78% of what his chest faces, 70% for his peets, 42-47% for his sides, 3% for his ears.
  - Fits on L2's fur:
    - the photo's 12 numbers: median error 0.0286, overfit 1.07;
    - the measured blanket (lamp, room light where the blanket leaves it open, the blanket's glow): 0.0293, overfit
      1.05;
    - plus a free fill from below: 0.0288, and that fill comes out [0, 0, 0.051], blue only.
  - The glow's strength, as his fur's reflectance: 8.9 (6.4 with the free fill). White fur is at most 1, so the
    blanket's glow is about a ninth of what the fit wants from below. The blanket is nearly black: it reflects 1-2%.
  - Middle of his chest, left over (log brightness, b*): 12 numbers -0.079, -3.0; measured blanket -0.118, -5.5.
    Worse. So the blue from below and the darker lower chest are not the blanket's light. Asked the owner. His true
    colour is unchanged.
- **His world (`python tools/blanket.py world`, `docs/images/world/world_*.png`, `world_sheet.png`).**
  - Him on the measured blanket, seen by the depth run's own camera: the original photo has the anchor's exact
    pixels, so the blanket lands where the photo shows it.
  - Six lights: the photo's own and five of the relight lights in his world (their fill from below = the blanket's
    glow).
  - The blanket is lit by its measured slope, shaded by his rough round body (inferred ellipsoid) and its own folds.
    The wall behind is a placeholder.
  - Under the photo's own light, every pixel of him from 10 px in is the photo, unchanged.
  - **His edge:** at 4x the first render showed white dots along his sides against the navy: the cut-out's pure white
    background between his hair tips, up to 9 px in. Now un-mixed in the pictures only (DECISIONS). His ears and
    peets are not touched (plain fade).
- **Room viewer:** the measured surface every 1 cm, navy, shaded by its folds, pale where inferred (Playwright: no
  errors).
- Tests: `tests/test_blanket.py` 6; full suite 127 passed. check.py: does not exist.
- **For the owner:**
  1. Look at the surface and his world.
  2. Is the rise under your hand the blanket?
  3. The blanket's light cannot be the darker, bluer lower chest: what should it be (a window's light from the
     front, the phone, his head's own shade)?
  4. May index.json say the anchor and 01_front are different moments, and is 18 a third?
- **Next:** the owner's answers. If they agree, test a low, soft light from his front (a window) in place of the
  fill from below.

## 2026-12-15 — Session 12, continued: 01_front is another moment; the lighting pinned; on to the other angles
- The owner: "Yes" (index.json may say the anchor and 01_front are different moments). "After that, begin the other
  angles. We can finish the lighting once he himself is done. Is that alright? Pin it and we can come back to the
  possibility of windows and some such."
- **`data/photos/index.json`** (with the owner's OK): 01_front `same_moment_as_anchor: false`, the anchor's record
  lists it as "another moment of the same stare". 18 stays the anchor's moment (2026-11-19); whether it is another
  moment too is asked.
- **Every place the old record reached (rule 7):**
  - `tools/his_variation.py` read its same-moment set from a hard-coded list: now from index.json. `--regroup`
    recomputes from the saved measurements (the depth runs do not depend on the grouping). The yardstick on the
    anchor and 18: wobble 6.8% (was 4.9% on three), tolerance 13.6% (was 9.7%); depth wobble 0.113 eye spacings (was
    0.081). 01_front, now another moment, is inside it (+1.3%); 12 inside; 13 and 14 still 5-10x outside.
  - The build's tolerance (13 mm; `tools/pixel_models.py`, `seam_optimizer.py`) was set from the three-shot 0.081.
    **Kept for now, and marked:** the anchor and 18 alone would make it 18 mm. Two shots are too thin a base to
    switch on, and if 18 is another moment too there is no same-moment pair left to measure it from.
  - `tools/place_photo.py`'s text now says where its number comes from; its one output (17, chain link 1, a
    superseded first pass) is left as it was run.
  - Tests: `tests/test_his_variation.py` now follows the owner's moments (anchor and 18; 01_front another moment).
  - DECISIONS ("The yardstick, measured", "The anchor and 01_front are different moments", "He himself first"),
    MORE_PHOTOS §8.
- **Pinned** (LIGHT_PLAN, "Pinned: the rest of the lighting"): the light from below (a window's light to try), the
  rise under the owner's hand, L3 from the other photos and the across-photos test. The approved Fullbright Bnuy
  stands; the other photos keep their own light for now.
- Tests: full suite 127 passed. check.py: does not exist.
- **Next:** the other angles (MORE_PHOTOS), where Session 7 left them (2026-12-08): holes 1.76%, the master's pale
  rim from the side, its stretched sides.

## 2026-12-15 — Session 12, continued: the other angles, fix 1: the master's pale rim — FIRST PASS, NOT YET VERIFIED BY THE OWNER
- Photos used: the anchor (`data/photos/anchor_front.webp`, the master: its edge separated) and, for the build,
  `by_angle` 17, 08, 03, 07, 09, 10, 04, 06, 05 (02 held out, as before). The photo the anchor was cut from (the
  owner's, in scratch, never committed) only measured what lay just outside his outline. Expressions: not used.
- **Where the build stood** (re-run first): `pixel_models.py` and `seam_optimizer.py --reuse-a` gave outputs
  byte-identical to the committed 12-08 ones; master check 637,497 of 637,497. Sound to build on.
- **The fix** (`pixel_models.edge_cover`): each of the master's outer 10 px on his head, middle and undercarriage is
  hair of his fur's colour over the cut-out's pure white. It now carries how much of it is him (cover) and his
  hair's own colour (linear light; fur colour read 10-16 px in; cover fitted on all three channels at once).
  - 13,695 pixels had some white taken out. Laid back over the white, every one is the photo's pixel exactly.
  - The renderer lays each point over what is behind it (`draw(..., cover)`). The master check uses it.
  - Seen from elsewhere and on the grid (the seam references), the master shows the hair.
  - **New conform rule:** no lower photo behind a partly white master pixel, extending the old 1 px rule.
- **Sensitive areas, spot by spot (precision protocol; pictures checked at 5x):**
  - His right eye's lashes reach his outline (the ring 4 px from it). Separating them would have tinted the lash
    tips brown. So nothing within 10 px of any not-touched mark is separated (eye rings, lashes, hocks).
  - His underfluff tuft: separated from white, its edge turned near-black navy. Cause: in the owner's photo the tuft
    sat beside near-black shadow (L* 3 just outside; his sides L* 27-39), and the cut-out's colour of the tuft's edge
    carries some of it. So the tuft, his ears and peets, and 10 px around them are left as they were. Whiskers and
    wisps are left too (2 px around).
  - Not his fur's colour once separated (unsure, left): 75 pixels (yellow from the photo's colour noise at a 5% hair
    share).
- **Checked at full size:** `docs/images/overlay/rim_before_after.png` shows each side from the side, 3x.
  - The pale rim is gone on both seams.
  - Left: a faint warm line on his left seam (about 2 dE of colour noise at his outermost pixel); a few specks
    (mostly whiskers and wisps, as they must stay, and the 75 unsure); the hair's fine texture within the 10 px
    (it comes out at the fur's average brightness).
  - Edge pixels still more than 10 L* paler than the fur inside them: 6,722 -> 2,519. Of those, 1,814 are on his
    ears, peets and tuft (their own parts), 382 near a mark, 120 whiskers, 203 left as unsure or within 10 px of a
    part.
- **Same cause, world pictures (rule 7):** their edge un-mixing had darkened his tuft's edge by a median 14 L* and
  made it bluer (a grey-teal ring against the navy). The tuft now keeps the plain fade, as his peets do (its white
  reaches only 1-4 px). Re-rendered: only the tuft changed (1,041 px). See
  `docs/images/world/tuft_edge_before_after.png`. Un-mixed pixels 21,348 -> 19,943.
- **Results** (`data/scene/overlay/optimized.json`; stage A re-fitted, because the master's colours at its seams
  changed):
  - Master check: 637,497 of 637,497 identical, 0 differing, 0 outside his outline, 0 empty.
  - Colour across seams: rough 8.17 -> 7.88 dE; after stage B 3.38 -> 3.21.
  - Distance across seams after stage B: median 0.62 -> 0.75 mm. **Worse.** Isolated with the old stage A moves,
    the new conform rule alone gives 0.77 mm: lower photos are pulled further in near his edge.
  - Holes: 1.76% -> 1.75%. A few new hairline see-through gaps in the side views (under his left ear where his
    head meets 07; beside an existing gap seen from above).
- Tests: three new ones (`tests/test_pixel_models.py`: exact separation; marks and sensitive parts never
  separated; a partly white pixel laid over what is behind it, and the limit). Full suite: 130 passed. check.py:
  does not exist.
- **Next:** the holes (Session 7 item 1, now with these hairline gaps): pull his fur onto the limit however far,
  instead of leaving it out (ears and peets that do not fit: their own parts). Then the stretched sides.
  Still asked: is 18 the anchor's moment (the build's 13 mm or 18 mm)?
- The owner, asked whether 18 is the anchor's moment: "I think so". Recorded (DECISIONS); index.json already says so,
  unchanged. The build's tolerance goes from 13 to 18 mm (the anchor and 18's wobble, 0.113) as part of the holes
  step, since it decides what is pulled in and what is left out.

## 2026-12-15 — Session 12, continued: corrected: the Fullbright Bnuy for every other photo is next
- The owner: "I thought we would be doing the Fullbright Bnuy to the other parts?" I had misread "begin the other
  angles ... finish the lighting once he himself is done" and pinned the other photos' Fullbright with the room's
  light (lesson 59). Corrected: LIGHT_PLAN ("Pinned: the room's light"), DECISIONS ("He himself first", lesson 59).
  The edge fix stands (the master's edge needed it either way); the holes and the 18 mm switch wait behind it.
- Checked: `light_fit.true_colour` already runs on the other photos (08: every pixel relit identical). Its white
  ("his forehead") is the anchor's only; with "his white" 08's fur comes out (187, 178, 175), the anchor's approved
  Fullbright (192, 187, 188): not yet matched.
- **Next:** L3 for 17, 08, 03, 07, 09, 10, 04, 06, 05, as the anchor's approved fifth pass (only the light comes
  out, following his shape at 2 cm, every hair kept), each photo's white matched to the approved Fullbright where it
  sees the same part of him (in the build's order, through the photos done before it); then the across-photos test.

## 2026-12-15 — Session 12, continued: the Fullbright Bnuy on every other photo, and which photo lights each part most directly — FIRST PASS
- **Photos used:** the anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05 (`data/photos/index.json`). Expressions: not used.
- **The owner:** "Use the exact same fullbright method for everything, but don't flatten detail. Keep every piece of
  advice I told you before for this. I would also say that you should colorize things based on their color in the
  photo where that area is the most directly colorized ... If they are, then recolorize other shots of them to match
  it". Recorded in DECISIONS ("Each part's colour from the photo that lights it most directly").
- **The Fullbright Bnuy on all nine** (`python tools/light_fit.py others` -> `data/scene/light/l3_other_photos.json`,
  `docs/images/light/l3_{key}.png` and `l3_{key}_crops.png`): the anchor's approved fifth pass, unchanged. Each
  photo's white is where its light on him is brightest (top 5% of his white fur, seen at most 60 deg off head-on), as
  his forehead is on the anchor.
  - Relit with its own light, every photo gives back its photo exactly: 17 1,038,336 of 1,038,336 px; 08 545,592;
    03 604,965; 07 559,992; 09 681,644; 10 669,485; 04 603,388; 06 575,475; 05 615,609.
  - First try (killed, my own run): the white at the place with the most *direct* light. 08 came out darker than its
    photo, because that place has little fill. Replaced by the brightest-lit place.
  - **Detail** ("don't flatten detail"), photo -> Fullbright, against the anchor's approved pass:
    - finer than 1 mm, L*: up in all nine (e.g. 08 1.84 -> 2.36, 03 2.72 -> 3.24; anchor 1.43 -> 1.86);
    - single-hair variety, L*: up in all nine (e.g. 06 2.42 -> 2.94; anchor 2.42 -> 2.99);
    - broad shading ("L* layers", 0.5 cm): down 20-56% (17 11.33 -> 9.05, 10 10.38 -> 7.85, 08 12.17 -> 6.54,
      09 8.50 -> 3.75; the anchor's approved pass 13.37 -> 5.82, 56%). That is the light coming out, as approved.
  - **Checked at full size, all nine crop sheets.** Every hair kept; his eyes, nose, mouth, ears' pink and peets
    untouched in look. Left in, for the recolouring:
    - the lavender under him in the photos from the front, sides and back (lighter, not gone);
    - warm bands along his outline. These are in the photos themselves: the outer 45 px b* +2 to +8 against the
      middle's -4 to +1. Only the fitted light comes out, so the difference stays;
    - the back views' cool shadow side turns cream, like their lit side.
  - **His marks against the fur around them** (L*, photo -> Fullbright; after the fix below): every mark keeps or
    deepens its contrast. His eyes with their rings: 17 -27.2 -> -29.7, 08 -57.1 -> -60.0, 03 -62.3 -> -71.4,
    07 -66.5 -> -67.9, 09 -39.3 -> -46.7, 04 -55.9 -> -58.8. Nose: 08 -30.1 -> -32.1, 10 -32.3 -> -33.9. Mouth:
    10 -25.9 -> -26.5. Ears' marks: 03 -28.4 -> -29.2, 04 -30.0 -> -31.4, 06 -23.5 -> -24.1. Inside his ears:
    07 -28.6 -> -28.9, 06 -38.0 -> -37.3.
  - **His peets, spot by spot (Sensitive Bnuy Area; `docs/images/light/l3_peets_by_photo.png`, 4x).** His peet
    marks: 03 chroma 6.4 -> 18.9. Looked at: in 03 the whole shaded peet turns from grey to strong yellow-cream.
    Peet fur within 40 px of the marks, photo -> Fullbright b*:
    - 10 +7.8 -> +9.0 (light taken out 0.80, neutral: blue/red 1.02). The best-lit view: his peets are cream, about
      3 b* creamier than 10's own white (+6.0);
    - 08 +2.0 -> +9.1 and 07 +8.5 -> +11.2: agree with 10;
    - 03 +0.4 -> +13.9: about 5 b* too yellow. Its peet sits in dim light from below (0.37) that the fit makes very
      blue (blue/red 1.45), and taking it out over-corrects. Lesson 57's failure (dividing by a light whose colour is
      wrong warms him), here in one photo's deep shade.
    The owner's rule (colour his peets from 10) fixes exactly this. Nothing changed until then.
- **Found and fixed (rule 7): the marks check left out the other photos' eyes.** Cause: in the other photos each eye
  is one mark with its ring, lashes and shine (EYE_AND_RING, not split there), and the check only knew the anchor's
  separate EYE and RING. It printed NaN for every photo's eyes. Same cause, checked: his ears' insides and ear marks
  were not in the check either. All three added; a mark a photo does not show is skipped. Re-run (results below).
- **Which photo lights each part most directly** (`python tools/most_direct_light.py` ->
  `data/scene/light/most_direct_light.json`, `docs/images/light/most_direct_light_map.png`): per spot, the main
  light's share of all its light, among photos seeing it at most 60 deg off head-on.
  - Underneath 10 (99%): the owner's example holds. Top 09 (92%). Back 05 56%, 04 36%. Left side 07 73%, 06 27%.
    Right side 03. Face and chest from the front: the anchor 63%, 17 14%, 07 9%, 08 7%, 03 6%.
  - Median direct share on him: anchor 0.12 (88% soft daylight), 17 and 08 0.00, 03 0.27, 07 0.28, 09 0.40,
    10 0.77, 04 0.15, 06 0.18, 05 0.09.
  - **Fixed in the picture:** spots no photo sees within 60 deg were left out, and the view showed through them.
    They are drawn grey now. The blue (09) patches left inside the underneath view are the inside of his top seen
    through holes: **9.8% of his underneath (within 45 deg of straight down) has no surface yet**, against 1.75%
    of him overall. For the holes step.
- **Found, for the recolouring:** in every photo the direct light is a warm lamp (R > G > B) and the soft light is
  cool daylight. Each best-lit photo's white is warmer than the approved forehead: b* 03 +3.2, 05 +4.3, 07 +4.3,
  09 +4.4, 10 +6.0, against +1.2.
  - I first read 10 as about 2 b* warmer than the anchor on the same fur, from lesson 57's numbers. Those were the
    third pass's, since replaced. Caught before sending. The approved fifth pass has the muzzle at -2.8, the cheeks
    at -2.5, the chest at -5.7 (the navy blue, the owner's open question) and the forehead at +1.0.
  - So the photos cannot be matched to the anchor on the fur they share: matching on the chest would carry its blue
    into 10.
- **Asked the owner** (sheet `docs/images/review/2026-12-15_most_direct_light_1.png` and `_2.png`, checked at full
  size):
  1) His head from the front: keep the anchor's approved colour (suggested), or the rule there too. That would
     mean the outer sides of his face from 03 and 07; a strip along the top of his forehead and around the top of his
     left eye from 09; a band under his mouth from 17. His lower chest and front peets go to 10 either way.
  2) His white: the same all over (suggested), with each best-lit photo's brightest white set to the approved
     forehead and everything relative to it kept; or creamier underneath, on top and behind, as those photos show it.
  - Fixed on the sheet before sending: my first wording said "his cheeks" and "a band of his chest". The outlines
    show the outer sides of his face and a band under his mouth. 09's spots were missing from the outlines.
- Re-run of all nine after the marks fix: every number and picture identical to the first run.
- Tests: three new ones in `tests/test_light_fit.py`: how direct the light is; the brightest-lit place, never a
  grazing view (my first version of the test had ties in its own picture; fixed in the test); the marks check finds
  another photo's eyes and skips absent marks. `review_sheet.py` can now show a finished picture. check.py: does
  not exist.
- **Next:** with the owner's answers, the recolouring:
  - a smooth colour field over him from each part's best-lit photo, only colour broader than about 2 cm;
  - each photo's broad colour matched to it, every hair kept, its light taking the difference (relit, each photo is
    still itself; the anchor exact from its camera);
  - then the across-photos test, L4, the rebuild with true colours, and the holes (9.8% of his underneath).

## 2026-12-15 — Session 12, continued: his front coloured by the most directly lit photos — FIRST PASS, for comparison
- **Photos used:** the anchor (recoloured), 17, 08, 03, 07, 09, 10, 04, 06, 05 (their Fullbright colours).
  Expressions: not used.
- **The owner's answers** (DECISIONS): his white is a narrow range with a natural gradient. The test is a consistent,
  cohesive colour scheme with no harsh banding. On his face: "send me a version where you do that to his front, then
  send me the original, and let me compare".
- **How** (`python tools/recolour.py front`, new):
  - each photo's Fullbright colour (his white fur, seen at most 60 deg off head-on; the front photo: all its fur, as
    it is what gets recoloured) goes onto the build's direction grid, then is smoothed over his surface (2 cm) into
    that photo's broad colour;
  - each spot takes the most directly lit photo's broad colour, handed over between photos over 1 cm;
  - his front's Fullbright x (that colour / the front photo's own broad colour), scaled so only colour moves.
- **Fixed on the way:**
  - My first run moved brightness too: up to 2.1x (99th percentile), lifting the front photo's darker places, his
    own shade under his chin among them. Cause: a ratio of two photos' Fullbright colours carries their different
    brightness (each set by its own brightest place) and the shade his body casts. Now colour only (DECISIONS).
  - My banding measure first read 25 dE per cm on the original. Cause: it rounded to 8-bit before Lab, so every
    one-level step counted. Now unrounded.
- **Results** (`data/scene/light/recolour_front.json`):
  - Who colours his front: the anchor 41%, 10 18% (lower chest, front peets), 07 15% and 03 14% (his sides),
    09 5% (top of his head, ears), 17 4% (under his mouth), 08 3%.
  - Lightness unchanged (99% of him within 0.3%). Relit by the front photo's light with the recolouring taken back:
    637,497 of 637,497 px identical.
  - Colour moves (Lab b*, original -> rule): middle of chest -5.7 -> -2.0 (10 takes out most of the navy's blue);
    forehead +1.0 -> +1.8; cheeks -2.5 -> -1.6; his right side +3.1 -> +4.2, left +4.6 -> +5.1; muzzle unchanged.
  - Banding: the recolouring alone changes his colour by at most 4.1 dE per cm (95% of him: 2.4). His own colour
    changes by 15.4 dE per cm at the 95th percentile, the same with the rule (15.4) as without (15.5). At full size
    no band is visible.
  - His marks: eyes, rings, nose, mouth, peet marks keep their lightness and contrast exactly; their tint follows
    the fur (eye rings b* +0.8 -> +2.1, peet marks +6.2 -> +7.8). His ears: b* +4.1 -> +4.5.
  - **Not right yet:** his lower sides (beside his front peets, both sides) get bluer, by up to about 5.8 b*. They
    take 03's and 07's colour (41% and 42% there), and those photos' lower bodies still carry some of the lavender
    light from below that their Fullbright did not fully take out. That is their leftover light, not him.
- Tests: `tests/test_recolour.py` (sampling wraps round him; only colour moves; the smoothing). Full suite: 136
  passed. check.py: does not exist.
- **Next:** the owner compares the two pictures (his face: the rule or the approved colour). Then the lower sides'
  leftover lavender (03, 07), and the same recolouring for every other photo.

## 2026-12-15 — Session 12, continued: one colour shared by every photo — FIRST PASS, NOT TO BE USED YET (the photos don't line up)
- **Photos used:** all ten real photos: the anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05 (each recoloured, each a
  source). Expressions: not used.
- **The owner:** chose the rule on his face ("Yeah, I like the new one"), then: "have this apply to all of them.
  Ensure color banding never happens by actually making it such that photos influence his color variation in other
  photos, such that there is never a harsh break. Even for stuff like his peets being creamier, there would be a
  transition to that".
- **How** (`python tools/recolour.py all`, new; the `front` command kept as the approved history):
  - spot by spot on the build's grid, the photos that see the spot within 60 deg vote for their Fullbright colour
    there, each by (its direct share)^4; the spot's whole vote fades below 15% direct light;
  - the votes are spread over his surface (2 cm), and where few spots round a spot are lit directly, its colour is
    gathered from further (4 cm);
  - every photo's Fullbright x (the shared colour / its own broad colour), colour only.
- **Fixed on the way:**
  - First weighting: 10's very direct light outweighed the photos round it, so 10 took 41% of his front (18% in the
    approved version). Now each spot has one vote, shared among its photos.
  - First mixing smoothed each photo before mixing, so 03's blue from its unlit fur still reached the lower sides.
    Now the spots are mixed first, then smoothed.
  - `fill_coarse` made up zeros (lesson 61): dark patches on 10's back peet. Fixed, with a test.
- **Results** (`data/scene/light/recolour_all.json`):
  - Every photo relit with its light over the same factor gives back its photo, every pixel (10 of 10).
  - No banding: the recolouring alone changes his colour by at most 2.1-3.1 dE per cm in every photo; his own
    colour change (95th percentile) is the same before and after in each.
  - Where two photos see the same spot, their colour differs by 0.64 dE (median; 95%: 2.03), before 2.87 (6.50).
  - His front: muzzle b* -2.8 (approved) -> +0.1, cheeks -1.5 -> +0.4, forehead +1.7 -> +2.8, top of chest
    -5.1 -> -2.1; his lower right side (the flaw) +5.7 in the Fullbright -> +3.6 (approved +3.1), now from 10 and
    the front photo, with 03's unlit colour out; his far left side +6.7 -> +3.4, from 07, which lights it directly.
  - His peets' fur (b*): 10 +9.0 -> +8.4, 08 +9.1 -> +8.9, front +8.1 -> +10.0, 07 +11.2 -> +6.9, 03 +13.9 -> +16.0.
    Not agreeing yet: the colour is shared at 2 cm, the size of a peet.
  - Full-size crops of every photo (`docs/images/light/recolour_all_*_crops.png`) checked: gradual, no edges; eyes,
    ear marks and peet marks keep their contrast.
- **The finding that stops it** (`python tools/registration_check.py`, new, measuring only): the photos are not
  placed on the model well enough to match spots between them. His nose and eyes, against the front photo's: 17
  1.5-2.1 cm, 03 1.8 cm, 04 2.5 cm, 07 2.7 cm; 08 6.4 cm (37 deg), 09 9.0 cm (44 deg), 10 6.8 cm (47 deg). 05 and 06
  show neither. Lesson 60.
- **Asked the owner** (`docs/images/review/2026-12-15_shared_colour.png`): line the photos up first (moving each
  photo's placement until its nose, eyes and ear bases land on the front photo's), then redo the shared colour.
- Tests: `tests/test_recolour.py` (8: votes, no jumps, borrowing from lit spots, every photo the same colour, no
  made-up values). Full suite: 141 passed. check.py: does not exist.
- **Next:** the owner's answer. If yes: "Other angles fix 3", the photos lined up by his nose, eyes and ear bases;
  then most_direct_light.py and `recolour.py all` again (both read the placements).


## 2026-12-16 — Session 12, continued: the photos lined up by his marks (built, NOT APPLIED: it emptied his underside) and what is wrong with his peets — FIRST PASS
- **Photos used:** all ten real photos: the anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05. Expressions: not used.
- **The owner:** "Line them up and show me what is wrong with the peets".
- **The line-up** (`tools/lineup.py`, new -> `data/scene/overlay/lineup.json`, `docs/images/overlay/lineup.png`):
  - each photo fitted to his box as before, then one rigid move (a turn about his box centre and a shift; his size
    kept) puts its nose, mouth and eyes on the front photo's; the photos with fewer face marks also by his ear bases,
    measured on the photos lined up by his face (08, 09);
  - kept only if its surface then lies on the photos placed before it at least as closely as at its box fit;
  - every tool now places a photo through `pixel_models.place` (light.py, light_fit.py, pixel_models.build,
    seam_optimizer.py); it uses the line-up only once lineup.json says `"applied": true`. It does not.
- **Results** (marks off the front photo's, cm; body gap to the photos placed before, mm):

  | Photo | Turn deg / shift mm | Marks: box fit -> lined up (cm) | Body gap (mm) | |
  |---|---|---|---|---|
  | 17 | 20.1 / 15.3 | nose 2.29->0.64, mouth 2.0->0.62, eyes 1.76->0.75, 1.7->1.15 | 12.9 -> 25.2 | not kept (his head) |
  | 08 | 35.9 / 18.6 | nose 6.29->0.09, mouth 5.84->0.42, left eye 3.82->0.65 | 15.5 -> 1.3 | kept |
  | 09 | 47.3 / 56.5 | nose 9.37->1.6, mouth 10.63->2.42, eyes 4.73->2.44, 5.23->2.65 | 25.7 -> 8.0 | kept |
  | 10 | 49.4 / 17.0 | nose 7.2->0.32, mouth 6.17->0.52 | 18.9 -> 10.2 | kept |
  | 03 | 26.5 / 5.9 | right eye 1.8->0.23, right ear base 3.08->0.3 | 11.2 -> 8.5 | kept |
  | 07 | 20.8 / 7.7 | left eye 2.85->0.76, left ear base 2.6->1.15 | 10.5 -> 6.5 | kept |
  | 04 | 42.5 / 21.1 | right eye 2.75->1.27, ear bases 2.09->1.44, 4.67->3.03 | 8.9 -> 7.8 | kept |
  | 06 | 20.6 / 16.2 | ear bases 2.68->0.32, 3.16->0.51 | 17.6 -> 12.5 | kept |
  | 05 | 29.5 / 6.1 | ear bases 3.6->0.26, 3.06->0.61 | 15.0 -> 11.5 | kept |

  - Uncertain: his ear bases from 08 and 09 disagree by 4.8 cm (left) and 6.3 cm (right); 09's eyes come out 4.0 cm
    apart (5.8 in the front photo: from above only their tops show); 04's right ear is 167 px.
  - Tried first and dropped: the marks also resizing him (17 -7%, 09 dragged 5 cm: lesson 62); turning only the
    labelled angle and re-fitting his outline (worse for every photo).
- **The build on it** (`seam_optimizer.py`, run in full): the front photo's check stayed exact (637,497 of 637,497
  pixels); at the seams the colour improved (median dE 3.21 -> 2.90, mean 8.13 -> 5.93), the distance stayed the
  same (median 0.75 -> 0.74 mm). **But 15.95% of his surface was left uncovered (1.75% before): his underside 59%,
  his back 22%.** 81% of those holes had no photo on them even before the build trims anything: lined up by its face,
  10 turns 49 deg and its belly and both peet soles leave his underside (he is mid-roll in 10), and 04, 06 and 05,
  placed by the uncertain ear bases, leave parts of his back. Picture: `docs/images/overlay/lineup_underneath_compare.png`.
  Lesson 63.
- **Put back:** lineup.json `"applied": false`; the build re-run from the committed placements (stage A's moves
  reused) came out identical to the commit (no change in `optimized.json` or any picture). So the Fullbright, the
  most-directly-lit map and the shared colour were not re-run: nothing they read has changed.
- **His peets** (`tools/peets_colour.py`, new, measuring only -> `data/scene/light/peets_colour.json`,
  `docs/images/light/peets_colour.png`; on the committed placements). How cream (b*): his peets | his white 1.5-3 cm
  from them | creamier by:

  | Photo | In the photo | Fullbright | Shared colour | Light taken out at his peets (of the brightest; blue/red) |
  |---|---|---|---|---|
  | front | -1.0 / -9.5 / +8.4 | +9.1 / -1.7 / +10.8 | +9.7 / +1.2 / +8.5 | 0.43; 1.28 (next to them 1.41) |
  | 08 | +0.4 / -6.7 / +7.1 | +8.9 / -0.5 / +9.3 | +7.7 / +0.2 / +7.5 | 0.40; 1.31 (1.30) |
  | 03 | -1.6 / -10.2 / +8.6 | +10.4 / -3.1 / +13.5 | +11.6 / -0.3 / +11.9 | 0.37; 1.45 (1.36) |
  | 07 | +7.3 / +1.0 / +6.3 | +9.7 / +2.0 / +7.7 | +6.1 / +1.4 / +4.7 | 0.69; 1.03 (1.01) |
  | 10 (soles) | +6.9 / +3.5 / +3.4 | +7.9 / +4.1 / +3.7 | +7.1 / +2.2 / +4.9 | 0.80; 1.02 (1.02) |

  - Right: in every photo that sees them from the front or side, his peets are creamier than his white next to them
    by about the same, 6.3-8.6 (10 sees his soles: 3.4, next to a belly that is itself cream). The Fullbright also
    brings the photos' peets together: +7.9 to +10.4, against -1.6 to +7.3 in the photos.
  - **Wrong 1, taking the light out spreads the photos apart, 03 most:** the photos agree on how much creamier his
    peets are (+6.3 to +8.6); their Fullbrights do not (+7.7 to +13.5). 03 is the odd one out, +13.5 against +8.6
    in its photo: the light its fit takes out is bluer on his peets (1.45) than right next to them (1.36), so taking
    it out adds cream exactly on his peets. Which Fullbright is closest to him I cannot tell from the numbers: light
    bouncing off what he sits on can make a photo's peets look bluer than they are (the front photo's approved
    Fullbright: +10.8, against +8.4 in the photo).
  - **Wrong 2, the shared colour takes every photo's peets from 10:** 67-86% of their colour, in all five. 10 sees
    his soles, a different part of his peets from the toes the others see, and with the current placements 10's soles
    land where the others' toes do (10's face is 7 cm off).
  - **Wrong 3, a peet is the size the colour is shared at (2 cm):** each photo's own peet-against-white difference
    stays, so they still disagree after sharing (+4.7 to +11.9).
- **Asked the owner** (`docs/images/review/2026-12-16_lineup_peets.png`): line up only 08, 09, 03 and 07, keeping 17,
  10 and the back photos placed by their bodies? And which photo's Fullbright peets look most like his real peets?
- Tests: `tests/test_lineup.py` (7), `tests/test_peets_colour.py` (3). Full suite: 151 passed. check.py: does not
  exist.
- The other tools that place photos were checked for this change: L0's flat maps (light.py) are review pictures
  from an earlier step that nothing reads; with the line-up not applied, nothing changed for them.
- **Next:** the owner's answer on the line-up: line up only the photos whose face and body agree and that keep
  covering what only they see (08, 09, 03, 07; checked by the build's holes before it is used), and keep 17, 10 and
  the back photos placed by their bodies. Then the Fullbright's light round his peets (wrong 1), then the shared
  colour again.

## 2026-12-21 — Session 12, continued: his peets kept at the photo's distance from his forehead (built, NOT APPLIED: it does not help his underside) — FIRST PASS

- **Asked** (owner, 2026-12-18): "Measure the RGB difference between his shiny peets from his front angle, and
  another angle in direct illumination- his forehead, or something, from the same immutable anchor bnuy image ...
  apply that to the too shiny area of his peets in the Fullbright Bnuy version ... Then, see if that helps his
  underside angle." Plan said first (lesson 59): measure on the front photo, shift the Fullbright's peets so the same
  difference holds, keep every hair, then compare with the photo from underneath.
- **Photos used:** the front photo (`data/photos/anchor_front.webp`) for the shift; 10 (from underneath), 07, 08
  and 03 to compare his peets. Only real photos.
- **Built:** `tools/peets_shift.py` -> `data/scene/light/peets_shift.json`, `docs/images/light/peets_shift.png`,
  `.cache/l3_anchor_peets_shifted.npz` (the shifted Fullbright and its light, kept apart). The approved Fullbright
  (`.cache/l3_first_look_anchor.npz`) is unchanged and nothing reads the shifted one.
  - Each peet on its own: the mean colour (sRGB, per channel) of its white fur minus his forehead's, in the photo and
    in the Fullbright. Their difference is added to every pixel of the peet: its fur, the marks on it, its outermost
    4 px, its flagged pixels. So the peet is exactly the photo's distance from his forehead, and every hair and mark
    keeps its exact distance to every other. Spot-by-spot reasons are in DECISIONS.
  - The Fullbright is carried past white for this: his right peet has 3,875 px past full white, and clipping them
    would lose their hairs.
  - The shift fades out beyond the peet over 0.3 cm. 0.15 cm was tried first and left a hard dark line along the top
    of his left peet (looked at 2x).
  - Checks: his forehead is unchanged, and every pixel beyond the fade is unchanged. Relit, he is the photo exactly
    (637,497 of 637,497 px). 342 px would go below black and are set just above it (the darkest gaps between hairs,
    the marks' cores, and gaps at the underfluff tuft).

  | Against his forehead (R/G/B, sRGB levels) | Photo | Fullbright now | Added | With the shift |
  |---|---|---|---|---|
  | his right peet | -50 / -50 / -55 | +10 / +6 / -13 | -60 / -56 / -42 | -50 / -50 / -55 |
  | his left peet | -113 / -104 / -96 | -44 / -41 / -50 | -69 / -63 / -46 | -113 / -104 / -96 |

  | Against the fur within 1 cm of it | Photo | Fullbright now | With the shift |
  |---|---|---|---|
  | his right peet | +20 / +17 / +6 | +25 / +21 / +6 | -15 / -16 / -22 |
  | his left peet | +3 / +2 / -9 | +8 / +4 / -11 | -38 / -38 / -41 |

  - **What that means:** the Fullbright did not brighten his peets more than the fur around them. It brightened his
    whole lower half (the light there is 0.38-0.43 of his forehead's). Brought back to the photo's distance from his
    forehead, his peets come out darker than the fur around them, where the photo has them lighter. At full size:
    his right peet looks like the photo's but with a dark smudge toward the underfluff tuft. His left peet turns
    blue-grey (b* -5.7 against his forehead: the blanket's blue comes back with the per-channel difference), with
    a dark band along its top.
- **His underside (10):** each photo's peets against its own white (the front: his forehead; the others: where their
  light on him is brightest), L* and b*:

  | | Photo | Fullbright |
  |---|---|---|
  | front, right peet | -18.6, +2.7 | +2.1, +9.8 (with the shift -18.6, +2.7) |
  | front, left peet | -40.4, -5.7 | -15.5, +4.6 (with the shift -40.4, -5.7) |
  | 10 (his soles, light 0.80) | -15.7, +1.5 | -9.8, +2.7 |
  | 07 | -10.2, +3.7 | +1.0, +6.4 |
  | 08 | -24.2, -0.9 | +0.3, +7.3 |
  | 03 | -33.4, -5.0 | -6.9, +7.0 |

  - Front against underneath, both peets together: 7 levels apart now (L* +3.6), 49 with the shift (L* -18.9). His
    right peet alone: 29 -> 24, but from too bright (L* +11.9) to too dark (-8.8). His left peet: 17 -> 77.
    **It does not help his underside angle.**
  - What 10 does say: where his peets are most directly lit, they are L* 9.8 below his white. The front photos'
    Fullbrights put them at his white or above (front right peet +2.1, 08 +0.3, 07 +1.0), and the shiny spot is the
    3,875 px past white on his right peet. 10 sees his soles and the front photo his toes, so they may really differ.
- **Noticed, not part of this step:** photo 10's mask of him has a sawtooth edge that takes in dark pixels from
  the blanket (seen in the full-size crop of his peet from underneath). Masks only measure, but those pixels reach
  10's colour at his very edge. For the holes / edges step.
- **Asked the owner** (`docs/images/review/2026-12-21_peets_shift.png`): (a) keep the Fullbright as approved, (b) use
  the shift, or (c) not built yet: put the front's peets where 10 has them against his white (right peet down about
  12 L*, its past-white spot with it; left peet up about 6).
- Tests: `tests/test_peets_shift.py` (6). Full suite: 157 passed. check.py: does not exist.
- **Next:** the owner's choice for his peets; the line-up question from 2026-12-16 is still open.

## 2026-12-21 — Session 12, continued: his front peets matched to the underside (built, NOT APPLIED) — FIRST PASS

- **Asked** (owner, 2026-12-21): "Match the underside", option (c) of the sheet above. Plan said first (lesson 59):
  give each front peet the same colour difference from his forehead (L*, a*, b*) that 10's peets have from its own
  white in its Fullbright, with the same shift (every hair kept, 0.3 cm fade), kept apart from the approved
  Fullbright.
- **Photos used:** the front photo (`data/photos/anchor_front.webp`) and 10 (`data/photos/by_angle/10_underneath/`).
- **Built:** `python tools/peets_shift.py underside` -> `data/scene/light/peets_underside.json`,
  `docs/images/light/peets_underside.png`, `.cache/l3_anchor_peets_underside.npz`. Not read by anything; the
  approved Fullbright is unchanged. `tools/peets_shift.py` gained `toward()` (the Lab target) and the two modes.
  Re-running the first mode gave the same numbers (its json only gained a* and the mode's name).
- **10's peets against its white** (its Fullbright): L* -9.8, a* +0.6, b* +2.7.

  | | Added (R/G/B) | Against his forehead L*, a*, b* | Past white | Against the fur within 1 cm |
  |---|---|---|---|---|
  | right peet, now | | +2.1, -, +9.8 | 3,875 | +25 / +21 / +6 (photo +20 / +17 / +6) |
  | right peet, matched | -34 / -34 / -19 | -9.8, +0.6, +2.6 | 49 | +3 / -1 / -7 |
  | right peet, both moved together | -8 / -11 / -1 | -1.5, +1.1, +5.2 | 2,199 | +20 / +13 / +5 |
  | left peet, now | | -15.5, -, +4.6 | 142 | +8 / +4 / -11 (photo +3 / +2 / -9) |
  | left peet, matched | +21 / +13 / +19 | -9.8, +0.6, +2.6 | 214 | +21 / +13 / +1 |
  | left peet, both moved together | -8 / -11 / -1 | -19.3, +0.1, -0.3 | 128 | +2 / -4 / -12 |

  - Matched, both peets agree with 10 (0.3 levels apart; they were 29 and 17). His right peet's glow is gone. Relit,
    he is the photo exactly (637,497 of 637,497 px); nothing goes below black; his forehead and everything beyond
    the fade are unchanged. The fade reaches 39,677 px of his undercarriage and underfluff tuft.
  - **What it costs** (looked at full size and 2x):
    - Both peets now share one mean colour: the difference between his cream peet and his grey peet is gone (each
      keeps its own detail).
    - Against his belly they swap: his right peet is no longer lighter than it, and his left peet now is.
    - A faint lavender-pink comes in above his left peet where the shift fades out (within 0.3 cm, a* 0.1 -> 3.2,
      b* -1.9 -> -3.5; his forehead is a* 2.1).
    - 214 px of his left peet's bottom rim are past white.
  - **Beside it for comparison, both peets moved together:** one offset for both, so the two together are where
    10's are. It keeps the difference between them and their place against his belly, but his right peet keeps
    most of its glow.
- **Asked the owner** (`docs/images/review/2026-12-21_peets_underside.png`): use the match as it is, or move both
  peets together?
- Tests: `tests/test_peets_shift.py` (7). Full suite: 158 passed. check.py: does not exist.
- **Next:** the owner's choice. Nothing uses either result until then; the line-up question (2026-12-16) is still
  open.

## 2026-12-22 — Session 12, continued: the peet match applied to the Fullbright Bnuy (owner: "Use the match"), and what it does under the photo's own light

- **Asked** (owner, 2026-12-22): "Use the match". Plan said first (lesson 59): make the match part of the front
  photo's Fullbright itself, so every tool that reads his true colour gets it, with his light updated so relit he
  is still the photo exactly; then rerun what reads it.
- **Photos used:** the front photo; 10 (from underneath) through the target measured on 2026-12-21.
- **Done:** `light_fit.true_colour("anchor")` now ends with `peets_shift.matched_to_the_underside()`
  (`peets=PEETS_MATCH`; `peets=None` is the Fullbright with only the light taken out, which `peets_shift.py` starts
  from). The target comes from `data/scene/light/peets_underside.json`.
  - Checked: with `peets=None` it equals the old Fullbright exactly. With the match it equals the result the owner
    chose (to 2e-7). 75,420 px changed, the light unchanged everywhere else, his forehead's white unchanged
    (sRGB 204, 198, 197). Relit with the Fullbright's own light: 637,497 of 637,497 px are the photo.
  - Fullbright report: fur past full white 3,723 -> 2 px; fur far brighter than his white 11,028 -> 3,965 px. His
    right peet L* 85.8 -> 74.0, b* 12.0 -> 5.6; his left peet L* 65.8 -> 71.5, b* 5.3 -> 3.3; the rest of his
    white fur unchanged (L* 76.3).
  - **The marks on his peets stand out more:** L* -23.9 against the fur around them (before -19.2, the photo
    -12.9). Each keeps its exact sRGB distance to its fur, but a darker peet in sRGB deepens its marks in L*.
  - Rerun on it: `light_fit.py fullbright`, `light_fit.py relight` (L5b), `blanket.py world`, `recolour.py all`
    (the shared colour, still not to be used), `peets_colour.py`, and both `peets_shift.py` modes (same numbers;
    their pictures now say "only the light taken out" for the Fullbright they start from).
- **Found after applying (lesson 64):** lit by the front photo's own light as the model carries it (its 12
  numbers), his peets no longer look like the photo. Before the match, all 637,497 px did; now 576,732 do, and
  53,445 are off by more than 2 levels (at most 26).
  - His right peet comes out lavender-grey instead of the photo's cream (mean sRGB 130/124/128 against
    155/149/143; L* -9.3, b* -5.2).
  - His left peet comes out lighter and bluer (104/103/115 against 92/95/102; L* +3.8).
  - Picture: `docs/images/light/peets_match_relit.png`. This breaks the Fullbright's first rule (owner, 2026-12-08:
    "when the lighting conditions of the photo are recreated, it looks the same as it does in the normal anchor").
  - What the match says about the photo's light (`peets_colour.py`, the Fullbright's own light): at his peets it
    is 0.67 of his forehead's and nearly white (blue/red 1.06), where the light fit says 0.43 and blue (1.28). How
    much creamier his peets are than the white next to them: 6.5 in the Fullbright (10.8 before; the photo 8.4),
    3.4 in the shared colour (8.5 before).
  - A bug of mine on the way: splitting `peets_shift.py` into a reusable part left one name undefined, and its
    reruns failed; fixed and rerun.
- **Asked the owner** (`docs/images/review/2026-12-22_peets_match_relit.png`): how the light at his peets should be
  carried. (a) The front photo's light keeps a correction at his peets (the photo over the matched colour, which the
  Fullbright already has), so recreating the photo's light gives the photo exactly; other lights use the matched
  colour as it is. (b) Leave it: under the photo's light his peets look as above. (c) Undo the match.
- Tests: 158 passed. check.py: does not exist.

- **Owner, 2026-12-22, on the question above:** option (a) is not a coherent model of him: one colour that looks
  right under one light only is not him. Withdrawn (lesson 65). The owner also said my explanations in this step were
  too long and technical to follow, so their "Match the underside" and "Use the match" were not clear decisions.
  Nothing else changed. Asked: undo the match, back to the Fullbright approved on 2026-12-15?
- **Owner, 2026-12-22:** "they WERE in dim light, since they were UNDER him, but in the belly up photo, they
  weren't." So the match (his peets' colour from 10, where they are in the light) stands, and what is wrong is the
  shadow under him in the front photo's light (lesson 65). Asked: keep the match and fix that shadow?

## 2026-12-22 — the shadow under him in the front photo's light (owner: "This is simply a correction in how you viewed the lighting")

- **Asked** (owner, 2026-12-22): "I want you to fix this, but keep in mind that the anchor needs to stay the exact
  same. This is simply a correction in how you viewed the lighting, before. No changes to his color". Plan said
  first: his colour stays as it is (with the match); only the front photo's light changes, to the real shadow under
  him, so the model lit by it gives back the anchor exactly.
- **Photos used:** the front photo only (his peets' colour from 10 is unchanged).
- **Done:** `true_colour()` returns `shadow_under_him`: the photo's light where the match changed him, as it really
  was (the photo over his colour), against the 12 numbers' guess; 1 everywhere else. `relight(T, params, shadow)`
  takes it for the photo's own light (the relight check, his world). Kept in `.cache/l3_first_look_anchor.npz`.
  - Against the old guess: his right peet's light x 1.46 (lighter shadow), his left peet's x 0.82 (deeper).
  - Checked: his colour unchanged (max difference 0.0); the anchor file unchanged (sha256 8f25fa0c...); lit by the
    front photo's light as the model carries it, 637,497 of 637,497 px are the anchor (before this: 576,732), the
    largest difference 0. Fullbright pictures byte-identical; other lights' pictures unchanged.
  - Picture: `docs/images/light/peets_shadow_under_him.png`.
- **Found, to the owner:** on his right peet the real light has faint hair streaks and brighter spots where his fur
  is darkest (his marks need x 2.04 against x 1.45 on the fur round them). Real light does not follow hairs. Cause:
  the match moved each peet by one fixed amount, which made his right peet's marks and darker hairs darker than the
  photo shows; the light makes up for it. The fix would change his marks' colour, so it is the owner's call.
- His world under the photo's own light: 605,868 of 605,868 px from 10 px in are the photo (before this: 552,404).
- Tests: 159 passed. check.py: does not exist.

## 2026-12-22 — his peets matched in proportion (owner: "Holistically change his marks, don't blanket change them")

- **Asked** (owner, 2026-12-22): "Holistically change his marks, don't blanket change them". Plan said first: change
  each peet in proportion, the way light does, instead of by one flat amount, so every mark and hair keeps the same
  darkness against the fur around it as in the photo; each peet's overall colour stays the match's; the anchor stays
  exact.
- **Photos used:** the front photo (his peets' target colour from 10 is unchanged).
- **Done:** `peets_shift.in_proportion()`: each peet multiplied, per channel, by one gain that puts its white fur's
  mean exactly where the flat offset put it; faded beyond the peet the same way. `true_colour("anchor")` now applies
  it (`matched_to_the_underside(how="in proportion")`; `how="flat"` keeps the first version, and `peets_shift.py
  underside` still shows it).
  - Each peet's mean colour: the same as the match (sRGB 180.8, 171.0, 166.0).
  - Every mark, one by one (7: 4 on his right peet, 3 on his left), is now as dark against the fur round it as in the
    photo, within 0.006 (the flat amount was off by up to 0.11). The list, with reasons:
    `docs/DECISIONS.md`, "His peets matched in proportion".
  - His hairs' fine pattern: as in the photo on both peets (the flat amount had changed it).
  - In lightness (L*) his peet marks stand 22.8 below the fur round them (flat 23.9; before the match 19.2; the photo
    12.9): the photo's proportion at a brighter level, since his peets are out of the photo's shadow.
  - The shadow under him: clean inside each peet; the hair streaks are gone.
  - The anchor: 637,497 of 637,497 px, by the Fullbright's light and by the light the model carries.
  - Past full white: right peet 21 px (flat 49), left 236 (flat 214), on its bottom rim.
  - Picture: `docs/images/light/peets_in_proportion.png`.
- Rerun on it: the Fullbright, the relight (the anchor 637,497 of 637,497), his world (605,868 of 605,868 from 10 px
  in), his peets' measures, the shared colour (still on hold). Tests: 160 passed. check.py: does not exist.
- **Still there, from the match itself (12-21), told to the owner:** a faint lavender tint within about 3 mm above
  his left peet, where its colour change fades into the blue-grey fur: a*, b* 0.2, -1.8 before the match -> 3.2,
  -3.9 now (flat: 3.3, -3.3; his forehead a* 2.0). Asked whether to fade only the lightness there, not the colour.

## 2026-12-22 — the lavender above his left peet, compared (owner: "if you could show me a comparison")

- **Owner, 2026-12-22:** "It seems fine. The lavender is very faint, if you could show me a comparison that would be
  fine. Is it 1:1 still the anchor bnuy still?" Yes: lit by the front photo's light, 637,497 of 637,497 px are the
  anchor; the anchor file is unchanged.
- **Photos used:** the front photo.
- **Compared, not applied:** before the match, now, and a preview with the peet's colour fading out over 1 mm (its
  brightness still over 3 mm; `peets_shift.in_proportion(..., tint_fade_cm=0.1)`). The preview leaves his peets
  exactly as they are (largest change 0.0) and the anchor 1:1, but it squeezes the lavender into a thin pink line
  along the top of each peet, a harsher edge. Picture: `docs/images/light/peets_lavender.png`. Recommended: leave it.
- Tests: 161 passed (the new one: the shorter colour fade changes only what is beyond the peet). check.py: does not
  exist.

## 2026-12-22 — rolled back to before the match (owner: "I prefer how it was before")

- **Asked** (owner, 2026-12-22): "look at the anchor bnuy image. Look at the cream peet, and the other peet too-
  they're not the same color as the rest of him. Shadow aside. The creaminess is gone. You can clearly see the cream
  peets in both his front and belly up images. They are a bit creamier. Truthfully, I prefer how it was before. Can
  you roll back to there? In the "before the match" step?" Plan said first: the Fullbright from before the match
  again (only the light taken out), the match kept in the tool unused, everything that reads it rerun, the anchor 1:1.
- **Photos used:** the front photo; 10 (from underneath) only to find the cause.
- **Done:** `light_fit.true_colour`'s peets default is None again (`light_fit.PEETS`). Checked: his colour equals the
  Fullbright from before the match exactly (largest difference 0.0); the shadow under him is the 12 numbers' own (no
  correction); lit by the front photo's light the model is the anchor 1:1 (637,497 of 637,497 px).
- **Cause (lesson 66):** 10's own white is warm (b* 5.7 in the photo; the front's forehead 1.2), so his peets
  measured only a little creamier than it (b* +2.7 in its Fullbright); carried onto the front's neutral forehead
  white, his peets lost their cream. The match also went against the owner's words of 2026-12-15 ("Cream peet is
  actually cream ... his peets are lighter"), which I did not hold it against.
- A slip of mine: in the "in proportion" step I reran `peets_colour.py` before `recolour.py all`, so its
  shared-colour peet numbers in that commit came from the shared colour before it. Superseded now; this time it is
  rerun after the shared colour.
- Rerun on it: the Fullbright, the relight, his world, the shared colour (on hold), then his peets' measures. Every
  one of them is identical to before the match (reports and pictures byte for byte; the Fullbright report gains two
  labels). The front photo's own 12-number light gives the anchor 1:1 with no correction (637,497 of 637,497 px).
  Picture: `docs/images/light/peets_rolled_back.png`. Tests: 161 passed. check.py: does not exist.
- **Approved** (owner, 2026-12-22): "Yes, this is good. I'm happy with it." Then asked where the Fullbright Bnuy
  stands as a whole ("Remember what I said about how he is a living being without one consistent white, but slight
  variation, and what matters is that there isn't color banding"). Answered: the front's Fullbright and his relight
  are approved; the other photos' Fullbrights and his world are first passes not yet reviewed; the shared colour
  (what keeps photos from banding where they meet) and the face recolouring wait on the line-up; holes underneath
  open; the 3D build does not use the Fullbright yet. Asked again the 12-16 line-up question.

## 2026-12-22 — Session 12, continued: 08, 09, 03 and 07 lined up (built, NOT APPLIED: parts of him landed in the wrong place) — FIRST PASS

- **Asked** (owner, 2026-12-22): "Line those four up" (08, 09, 03, 07 by his face; 17, 10 and the back photos kept
  where their bodies place them). Plan said in one line: apply the line-up to those four only, then judge it by the
  build itself before anything uses it.
- **Photos used:** all ten real photos (the anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05). Expressions: not used.
- **Done:**
  - `tools/lineup.py`: `USE` = the owner's four; the others are no longer lined up. `pixel_models.lineup_moves`
    uses a move only for a photo in lineup.json's `"applied_to"` whose body agreed. Test:
    `test_only_the_photos_the_owner_chose_are_lined_up`.
  - The line-up for the four is the same as on 12-16 (08's nose 6.3 -> 0.1 cm from the front photo's; 09's marks
    still 1.6-2.6 cm off), and all four pass the body check.
  - The full build on it, then on two smaller sets to find what caused what:

  | Lined up | Holes: all / underneath / top / back (%) | Seams: median mm, median dE | In the wrong place (by looking) |
  |---|---|---|---|
  | none (as committed) | 1.75 / 9.99 / 1.70 / 0.06 | 0.75, 3.21 | — |
  | 08, 09, 03, 07 | 1.99 / 12.05 / 0.56 / 0.67 | 0.95, 3.42 | 09: a strip off his head past his back, and his eye (the front photo's edge) on his back; 08: an ear sticking straight back |
  | 08, 03, 07 | 1.94 / 12.17 / 0.34 / 0.44 | 0.68, 2.88 | 08's ear sticking back |
  | 03, 07 | 1.86 / 11.53 / 0.55 / 0.39 | 0.90, 3.50 | nothing new |

  - The front photo stayed exact in every build (637,497 of 637,497 pixels).
  - Pictures: `docs/images/overlay/lineup_builds.png` (his left, back, top; problems circled),
    `docs/images/overlay/lineup_builds_ears.png` (his ears, 2x). Checked at full size.
- **Cause** (lesson 67): one rigid move per photo cannot match both his face and his body where he turned his head.
  The plan (`docs/MORE_PHOTOS.md` section 3) places his head first, then each ear and peet, then bends his body
  gently; the line-up skipped that. The numbers (holes, seams, the body check) did not show it; looking did.
- **Put back:** lineup.json `"applied": false`; the build re-run from the committed placements (stage A reused).
  It came out identical to the commit (`optimized.json`, every build picture, and the build cache byte for byte).
  Nothing else was re-run: the shared colour and the other photos' Fullbrights still use the committed placements.
- **Asked the owner** (`docs/images/review/2026-12-22_lineup.png`): build it the plan's way next (his head by his
  face, each ear and peet by its own marks, his body bent gently to agree), or keep the photos where their bodies
  place them for now?
- Tests: 162 passed. check.py: does not exist.
- **Next:** the owner's answer. The shared colour (task 20) still waits on the photos lining up.

## 2026-12-23 — Session 12, continued: the plan's way (head, ears, peets, body), built, NOT APPLIED — FIRST PASS

Owner, 2026-12-22: "Build the plan's way" (`docs/MORE_PHOTOS.md` section 3: his head first, then each ear and peet,
then his body bent gently).

- **Photos used:** all ten real photos (the anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05); lined up by his face for
  this build: 08, 03, 07. Expressions: not used.
- **Done:**
  - Step 1, his head: the line-up for 08, 03 and 07. 09 stays where its body places it (lined up, it put a strip
    off his head and a dark mark on his back: 12-22).
  - Step 2, his ears: `tools/parts.py` measures each lined-up photo's ears (base, tip, the turn to the front photo's
    lean) -> `data/scene/overlay/parts.json`. **Not applied:** the front photo cannot say how far back he leans
    his ears (its model: 63 and 34 deg back, from guessed depth); the side photos show them nearly upright (03: 3 deg
    forward, 07: 8 deg back). Owner's call. Picture: `docs/images/overlay/ear_lean.png`.
  - His peets: not placed on their own (only "probably his hocks" marks, 2-6 cm off: too unsure). They go with
    his body.
  - Step 3, his body: `seam_optimizer.bend_body` (each lined-up photo bent in or out along the direction from his
    centre: the gentlest smooth bend that agrees with the photos placed before it, where both see him head-on),
    `bent`, `bend_grid`, `unbent_test` (its outline test bends with it), saved in `.cache/stage_a_bends.npz`; also
    used by `light_fit.surface` and `light.photo_points`. Bends are used only for photos the line-up is applied to.
  - Tests: `tests/test_parts.py` (the ear turn keeps the ear's shape and its base; the bend agrees where compared and
    carries on smoothly; the outline test bends with the photo).
- **Results** (each step against the one before, lesson 68):

  | Build | Holes: all / underneath / top (%) | Seams: mm, dE | Pieces thrown away: 08 / 03 / 07 / 10 |
  |---|---|---|---|
  | before (as committed) | 1.75 / 9.99 / 1.70 | 0.75, 3.21 | 69,936 / 25,665 / 51,749 / 19,124 |
  | 08, 03, 07 lined up only | 1.94 / 12.17 / 0.34 | 0.68, 2.88 | 1,856 / 10,214 / 22,685 / 30,489 |
  | lined up + body bent | 2.17 / 13.40 / 0.67 | 0.67, 2.87 | 2,955 / 2,813 / 824 / 34,650 |

  - The bend itself: 08 1.51 -> 1.17 mm where compared (bend median 1.1 mm, max 3.6 mm); 03 8.0 -> 5.8 mm (max
    4.6 mm); 07 9.0 -> 2.2 mm (median 7.0 mm, max 8.9 mm). Smooth (bend maps checked).
  - The front photo stayed exact in every build (637,497 of 637,497 pixels).
  - By looking at full size, every side: the line-up takes the dark mark off his back and adds a pale cream patch
    between his ears; 08's ear still sticks straight back (waits on the ear answer); **a bite out of the edge of his
    right (cream) peet from underneath**, with or without the bend. Cause: photo 10 (his underneath) is not lined
    up; its stage A move follows the moved photos (shift 3.2 -> 7.5 mm), and its peet lands partly outside 08's
    outline and is cut. A Sensitive Bnuy Area made worse: stopped, nothing applied.
  - First try of the bend had the outline tests unbent; making them bend with the photo changed little (photo 10
    thrown away 36,678 -> 34,650): the underneath holes come from photo 10's move, not the outline tests.
- **Put back:** lineup.json as committed (`"applied": false`); the build cache restored and re-run from the
  committed placements (stage A reused).
- **Asked the owner** (`docs/images/review/2026-12-23_plans_way_1.png`, `_2.png`): should his home ears stand nearly
  upright, as the side photos show?
- Tests: 168 passed. check.py: does not exist.
- **Next:** the owner's answer on his ears, then turn the lined-up photos' ears to it; fix how photo 10 follows the
  moved photos (the peet bite) before anything is applied. The shared colour (task 20) still waits.

## 2026-12-23 — Session 12, continued: his ears from the fewest photos (audit, NOT applied) — FIRST PASS

Owner: "making a cohesive ear irrespective of how he is resting"; "sensitive Bnuy Areas should have as few masters
as possible ... Leave the parts of his ears governed by the anchor image entirely untouched ... do an audit and see
the fewest possible number of camera angles that can flesh out his little ears". The peets wait for the owner's idea.

- **Photos used:** all ten real photos; placements as committed. Expressions: not used.
- **Done:**
  - Every photo's ears put in his room (as placed; turned; turned and moved onto the front photo's base): they never
    make one ear. 08's and 04's ear pieces are depth streaks along their own line of sight (04's right ear 4.6 cm
    long). Picture: `docs/images/overlay/ears_pieces.png`.
  - Audit: fewest = the front photo + 03 (his right ear, 90% of today's ear) and the front photo + 07 (his left,
    81%). Behind or above only spreads the ear.
  - `seam_optimizer.EAR_SOURCES`, `ear_pixels`, `fewest_for_ears`, `ear_cells`; `conform_all` and `guard` take the
    kept ears' cells (only the front photo limits them there). Behind `--fewest-ears`, off by default.
  - Trial build with it: holes unchanged (1.75%), front photo exact (637,497 of 637,497), his ears barely change.
    The front photo already makes most of each ear (54% right, 65% left), and its ear depth is guessed (leans them
    63 and 34 deg back, frays the edges). Pictures: `ears_fewest.png`, `ears_owners.png`.
  - Put back: the committed build restored; the normal build re-run with the new code (identical, below).
  - Tests: `tests/test_parts.py` (the ear sources; a left-out ear supplies nothing, a kept one is kept, the front
    photo untouched).
- **Asked the owner** (`docs/images/review/2026-12-23_ears.png`): may the front photo's ear pixels keep exactly their
  look from the front, and take only their depth from 03 and 07?
- Tests: 170 passed. The normal build re-run with the new code: identical to the commit (byte for byte).
  check.py: does not exist.
- **Next:** the owner's answer on the ear depth; then the peets with the owner's idea.

## 2026-12-23 — Session 12, continued: the front photo's ear depth from 03 and 07 (tried, NOT applied) — FIRST PASS

Owner: "yes, but no changing his anchor, and it all still needs to 1:1 agree with the anchor exactly".

- **Photos used:** the front photo (anchor), 03 (his right ear) and 07 (his left ear) for the ear depth; all ten
  real photos in the trial build. Expressions: not used.
- **Done:**
  - `tools/ear_depth.py`: each front-photo ear pixel slides only along its own line of sight, to the ear's front
    edge as 03 and 07 see it (8 and 10 deg back), from the front photo's own ear base. `pixel_models.load` applies it
    only when `ear_depth.npz` says "applied"; `his_box` always uses the approved depth. Tests: `test_ear_depth.py`.
  - Trial build (fewest photos for his ears + the ear depth): front photo exact (637,497 of 637,497 identical), but
    his ears WORSE from the sides (nearly gone) and from the top (smaller, a new hole). Pictures:
    `docs/images/overlay/ear_depth_steps.png`, `ear_depth_owners.png`, `ear_depth_pieces.png`, `ear_depth_side.png`.
  - Cause: his ears seen from the sides were the front photo's own streaked ear; 03's and 07's ears were never
    there (placed by his body, about 2 cm too far out and 1.3-1.6 cm too low; pulled into his head). And each side
    photo's ear is guessed across the other way (03's is a wedge from the front).
  - Put back: `ear_depth.npz` "applied" 0; the committed build restored; the front photo loads exactly as
    approved (checked: identical).
  - Lesson 69 (check who makes a part from every side before changing it).
  - Tests: 174 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_ear_depth.png`): may 03's and 07's ear pixels, in return, keep
  their look from their own cameras and take only how far out to his side they sit from the front photo's ear
  (placed onto it by his face)?
- check.py: does not exist.
- **Next:** the owner's answer; the peets wait for the owner's idea.

## 2026-12-23 — Session 12, continued: 03's and 07's ears placed for the model (trial, NOT applied) — FIRST PASS

Owner: "Yes, as long as it all adds up to a 1:1 pixel adherence to the master front bnuy angle. You can reinterpret
what depth added up to that 1:1 master bnuy, but no changes to it, even a pixel."

- **Photos used:** the front photo (anchor), 03 (his right ear), 07 (his left ear); all ten real photos in the trial
  build. Expressions: not used.
- **Done:**
  - `ear_depth.side_ear`: 03's and 07's ears placed by his face (ears only), moved front to back to meet the front
    photo's ear base, each pixel slid along its own camera's line of sight to the front photo's ear outline across.
    `ear_depth.slide` (a general slide along lines of sight; `solve` uses it), `front_outline_across`. Build switch
    `--side-ears` (with `--fewest-ears`; the front photo's ear depth applied). Test: the slide keeps each pixel on
    its own line of sight and lands on the outline.
  - Trial build: front photo exact (637,497 of 637,497). Whole upright ears from both sides, with 03's and 07's own
    look. Gaps 1.75% -> 1.83%. Left: right ear's top cut flat; notches at the back of the ear bases; flat cream
    plates at the ear bases from the top; a thin line down his right ear from behind. Pictures:
    `docs/images/overlay/ear_sides_steps.png`, `ear_sides_pieces.png`, `ear_sides_zoom.png`.
  - Put back: the committed build restored; `ear_depth.npz` "applied" 0. Tests: 175 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_ear_sides.png`): tidy the four leftovers, then show every side
  again before applying?
- check.py: does not exist.
- **Next:** the owner's answer; the peets wait for the owner's idea.

## 2026-12-23 — Session 12, continued: his ears tidied (one fixed, one tried and undone; NOT applied) — FIRST PASS

Owner: "yes, as long as the anchor is the same".

- **Photos used:** the front photo (anchor), 03 (his right ear), 07 (his left ear); all ten real photos in the trial
  builds. Expressions: not used.
- **Done:**
  - Fixed (1): 03's right ear lowered as one piece (0.98 cm) to meet the front photo's ear top; from his right it is
    a whole ear with a round top. `ear_depth.compute` settles the lowering with the front ear's top (`TOP_Q`,
    `FIT_ROUNDS`); `side_ear` takes it (`lowered_cm` in `ear_depth.json`). The base ramp is off (`RAMP` 0).
  - (3) the flat plates from the top: the real cause is the front photo's ear as a flat sheet copying the side
    ear's front edge back to his round ear tip (35 / 26 deg back over the ear itself), plus small patches of 10.
    My first cause (the ramp) was wrong.
  - Tried for (3) and (4): each ear as one curved shell (`ear_depth.shell`, `front_across`, `front_inside`). From
    the top better; from both sides his ears torn, and the pink inside showing from behind. Worse: undone (`SHELL`
    off).
  - Still there: (2) notches at the back of the ear bases, (3) the plates, (4) the line from behind.
  - Trial builds: front photo exact each time (637,497 of 637,497 identical). Gaps 1.83% -> 1.88% (tidied).
    Pictures: `docs/images/overlay/ear_tidy_steps.png`, `ear_tidy_plates.png`, `ear_tidy_shell_pieces.png`.
  - Correction and lesson 70: the "8 and 10 deg" lean was measured over the ear plus the fur below it.
  - Put back: the committed build restored; `ear_depth.npz` "applied" 0. Tests: 175 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_ear_tidy.png`).
- check.py: does not exist.
- **Next:** the owner's answer; the peets wait for the owner's idea.

## 2026-12-23 — Session 12, continued: the front photo's ear on a curved shell (trial, NOT applied) — FIRST PASS

Owner: "Would this change the anchor bnuy? If no, then go ahead. It all has to line up to ensure 1:1 consistency
with the anchor front bnuy". Answer: no (each pixel only slides along its own line of sight).

- **Photos used:** the front photo (anchor), 03 (his right ear), 07 (his left ear); all ten real photos in the trial
  build. Expressions: not used.
- **Done:**
  - `ear_depth.py`: `SHELL_FRONT` (on: the front photo's ear on the shell's front half) and `SHELL_SIDE` (off: 03's
    and 07's ears on the shell tore his ears from the sides). Test: the shell runs from the front rim round the
    inner edge to the back rim.
  - Trial build: front photo exact (637,497 of 637,497). From the top the plates are curved scoops, not straight-edged
    cards; from his left his far ear is white fur, not dark. From his right and behind unchanged. Holes between his
    ears and forehead from the top slightly bigger; gaps 1.88% -> 1.91%. Pictures:
    `docs/images/overlay/ear_front_shell_steps.png`, `ear_front_shell_zoom.png`, `ear_front_shell_holes.png`,
    `ear_front_shell_pieces.png`.
  - Put back: the committed build restored; `ear_depth.npz` "applied" 0. Tests: 176 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_ear_front_shell.png`): keep the curved front ear, or go back to
  the tidied flat one?
- check.py: does not exist.
- **Next:** the owner's answer; still there: notches at the ear bases, the line down his right ear from behind; the
  peets wait for the owner's idea.

## 2026-12-23 — Session 12, continued: his ears, the curve combined with the flat base (trial, NOT applied) — FIRST PASS

Owner: "try finding a synthesis that gives the benefits of both, while still being 1:1 anchor bnuy from the front".

- **Photos used:** the front photo (anchor), 03 (his right ear), 07 (his left ear); all ten real photos in the trial
  build. Expressions: not used.
- **Done:**
  - Cause of the extra holes: the curve took the front photo's inner ear base about 1.1 cm back, so his head in front
    of it was cut away (745 new empty spots, all at his right ear's base; 705 had been the front photo's own).
  - `ear_depth.shell(..., grow)`, `CURVE_FROM` 0.35, `CURVE_FULL` 0.75: no curve where the ear meets his head, all of
    it from three quarters up. Test: flat where it does not grow, the whole curve where it does.
  - Trial build: front photo exact (637,497 of 637,497). Gaps 1.88% (as tidied; curved all the way 1.91%). From the
    top the plate curves where the ear stands free; from his left the far ear mostly white. Pictures:
    `docs/images/overlay/ear_combined_steps.png`, `ear_combined_zoom.png`.
  - Put back: the committed build restored; `ear_depth.npz` "applied" 0. Tests: 177 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_ear_combined.png`): keep the combined version for his ears?
- check.py: does not exist.
- **Next:** the owner's answer; still there: notches at the ear bases, the line down his right ear from behind; then
  applying his ears, with the owner's OK; the peets wait for the owner's idea.

## 2026-12-23 — Session 12, continued: his ears in his model, tentatively; remaining problems pinned; back to the peets

Owner: "ok. this is decent enough for now. Put them in the model, tentatively. Pin any remaining problems somewhere,
and can we circle back to the peets? I have a few issues with them that are pretty big".

- **Photos used:** the front photo (anchor), 03 (his right ear), 07 (his left ear); all ten real photos in the build.
  Expressions: not used.
- **Done:**
  - Applied, tentatively: `python tools/ear_depth.py --apply` ("applied" 1). `seam_optimizer.ears_applied`: the build
    takes his ears this way by itself while it is applied (`--fewest-ears`, `--side-ears` only for trials now).
  - His model rebuilt (`python tools/seam_optimizer.py --reuse-a`): the front photo exact (637,497 of 637,497);
    identical to the combined trial (model and all 14 pictures); gaps 1.88%.
  - Pinned: MORE_PHOTOS, "Pinned: his ears, what is left" (7 items; how to take the ears out again; what reads the
    model and will see the new ears when next run).
  - A first try at this reply was cut off when the session restarted; it had written "not applied" in DECISIONS and
    MORE_PHOTOS from an earlier reading. Corrected.
  - His peets as they are in his model now, from the front, underneath and both sides, 2x:
    `docs/images/overlay/peets_now.png`, for the owner's issues.
  - Tests: 177 passed.
- check.py: does not exist.
- **Next:** the owner's issues with the peets (and their own idea for them); nothing changed on the peets yet.

## 2026-12-23 — Session 12, continued: his 3D model as the Fullbright Bnuy — FIRST PASS

Owner: "could I see this model as Fullbright Bnuy? ... Could you make it so his 3D model is the fullbright bnuy
version, both so we can bring the model up to date with the latest in bnuy advancements, but also so I can judge the
peets better?"

- **Photos used:** all ten real photos (anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05), each in its own Fullbright: the
  front photo's approved one, the other nine's of 2026-12-15. Expressions: not used.
- **Done:**
  - `seam_optimizer.FULLBRIGHT` (on), `fullbright_of`, `fullbright_colours`, `fullbright_master`: each photo's
    Fullbright on exactly the same surface, the same colour blend at the seams. `--pictures` redraws it too.
  - Found and fixed: the ears' depth dimmed the front Fullbright by about 1% through the light fit;
    `light_fit.surface` reads the front photo's surface without it (DECISIONS). Rebuilt.
  - Checks: front photo relit by its own light 637,497 of 637,497 identical; his front view is the approved Fullbright
    (623,799 of 623,802 away from the edge; 3 off by one level); same points as before, shares and gaps (1.88%)
    unchanged; `master_check*.png` byte for byte the same.
  - Pictures: `docs/images/overlay/fullbright_model_peets.png` (his peets from four sides, before and now, 2x),
    `fullbright_model_sides.png` (every side, before and now); full size: `optimized_<side>_full.png`.
  - Tests: three new (the Fullbright lands on the same cells; relit, the front is the photo; the light reads the
    front photo without the ears' depth). Full suite: 180 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_fullbright_model.png`): their issues with his peets.
- check.py: does not exist.
- **Next:** the owner's peet issues (their own idea for the peets).

## 2026-12-23 — Session 12, continued: the Fullbright Bnuy complete; the Bnuy Belly Audit (measuring only) — FIRST PASS

Owner: "Fullbright Bnuy is officially now complete ... look at his peets- they are really not aligned well ... He has
three sets of peets ... The solution is to do a Bnuy Belly Audit ... Sound good?"

- **Photos used:** the front photo and 10 (belly up) to measure his peets; 03, 07 and 17 looked at (they show only the
  tips of his front peets, or none); his model (all ten) for where each set lands. Expressions: not used.
- **Done (measuring only; nothing in him changed):** `tools/belly_audit.py` -> `data/scene/overlay/belly_audit.json`,
  pictures `docs/images/overlay/belly_audit_sides.png`, `belly_audit_photo10.png`, `belly_audit_front.png`.
  - Three sets: photo 10 was never lined up; its front peets land about 4 cm behind the front photo's, and 17's (and
    03's) streaky pieces fill the gap.
  - His whole peets (photo 10, outlined by eye): front about 176 x 190 px (2.2 x 2.5-2.7 cm), back about 185-190 x
    310 px as seen (2.5 x 4.6 cm, foreshortened).
  - The front photo's peets: 205 x 116 and 212 x 98 px (3.4-3.5 cm wide with their fluff); 1-2 cm front to back in
    his model, so it covers about the front 1-2 cm of each peet.
  - They disagree on width (2.2 against 3.4-3.5 cm) and spacing (4.9 against 5.8 cm between centres).
  - Test: the audit's size measure. Full suite: 181 passed.
- **Asked the owner** (`docs/images/review/2026-12-23_belly_audit.png`): line photo 10 up by its front peets as one
  piece (soles under the front photo's peets, their front ends together), keeping its size, or also widen its peets.
- check.py: does not exist.
- **Next:** the owner's answer, then the line-up as a trial (not applied), every side checked.

## 2026-12-24 — Session 12, continued: is photo 10 wrongly sized? (Bnuy Belly Audit, measuring only) — FIRST PASS

Owner: "I'd argue that, since his front peets appear both closer and smaller in the bottom up photo, maybe the bottom
up photo is just incorrectly scaled, for some reason."

- **Photos used:** photo 10 and the front photo (his peets and nose); every photo's camera distance compared.
  Expressions: not used.
- **Found (nothing in him changed):** photo 10's size is set by stretching his outline to his box's width, so the
  error is not in its size as a whole but in how close its camera is: 18.9 cm from his middle (about 10 cm from his
  belly) against the front photo's 33.4 cm. Up that close the parts nearest the camera (his peets) come out too small
  next to his outline. With its camera farther away, the picture unchanged from its own camera
  (`belly_audit.camera_back`), his front peets come out 5.3 cm apart at the front photo's lens and 5.75-5.9 cm at
  50-60 cm (the front photo: 5.77), about 2.4-2.6 cm wide. His nose hardly moves (1.03-1.13 against 1.41): in photo 10
  it is about as far away as his outline, and a nose twitches, so it is a weak ruler.
- The same cause probably reaches every other photo (cameras 11.5-20.7 cm from his middle): pinned in MORE_PHOTOS.
- Tests: the camera move keeps photo 10's picture exactly. Full suite: 182 passed.
- check.py: does not exist.
- **Next (owner's go-ahead):** as a trial, photo 10's camera put farther away until its front peets are as far
  apart as the front photo's, then photo 10 lined up by its front peets under the front photo's; every side checked.

## 2026-12-24 — Session 12, continued: his peets made bigger, TRIAL, NOT APPLIED (it made him worse)

Owner: "Let's just try rescaling his little peets until they fit the rest of his anatomy, then it will equal the same
thing anyways".

- **Photos used:** photo 10 (his peets, nose, mouth) and the front photo (his front peets, nose, mouth); every photo's
  points in the trial build. Expressions: not used.
- **Done:** `tools/peets_part.py` and the build's `--peets-trial` switch: photo 10's four peets 1.18x bigger, its
  front peets moved to the front photo's (3.45 cm forward, 1.09 toward his right), other photos' points where they
  are dropped. His model saved before and put back exactly afterwards (byte for byte); the trial's own files kept
  apart.
- **Result:** the front photo exact (637,497 of 637,497). But the moved front peets no longer touched photo 10's
  belly, so the floating test took most of them out (12,011 of photo 10's points, 72 before): his right front peet
  joined the front photo's, his left one mostly went, and their old places were left as holes. Worse, so stopped.
- **Found:** photo 10 as a whole sits about 3.5 cm too far back: its front peets, nose and mouth are all about that far
  behind the front photo's (3.45, 3.12, 3.77 cm) and 0.6-1.1 cm toward his left. That is the gap.
- Tests: the trial moves only photo 10's peets and fits them to the front photo's. Full suite: 183 passed.
- check.py: does not exist.
- **Next (owner's call):** move all of photo 10 forward by that much, with its peets made bigger where they are, so
  nothing is cut away from him.

## 2026-12-24 — Session 12, continued: all of photo 10 moved, TRIAL, NOT APPLIED

Owner: "Move all of photo 10".

- **Photos used:** photo 10 and the front photo (his peets, nose, mouth); every photo in the trial build. Expressions:
  not used.
- **Done:** `peets_part.placed(how="whole")` and `--whole-10-trial`: all of photo 10 moved 2.99 cm forward and 1.07 cm
  toward his right, its peets 1.18x bigger about one middle, fading out over 4 cm (the first try at 1.5 cm squeezed 6%
  of his fur; changed before building). His model saved and put back byte for byte; the trial's files kept apart.
- **Result:** the front photo exact (637,497 of 637,497); 12 of photo 10's points floating (72 before); his nose within
  0.14 cm. From underneath: one set of front peets. New: a hole at his right back peet and at his back end, a fold
  on his left side that looks like his back peet sticking down, creases where photo 10 now ends; 17's streaks still
  above his front peets. Pictures checked at full size from underneath and both sides.
- Tests: moving all of photo 10 keeps it in one piece and fits its front peets. Full suite: 184 passed.
- check.py: does not exist.
- **Next (owner's call):** keep this direction and work through the back (his back peets, the holes and creases), or
  not.

## 2026-12-24 — Session 12, continued: the back of photo 10, TRIAL, NOT APPLIED, stopped (rule 5)

Owner: "Keep and fix the back".

- **Photos used:** photo 10 and the front photo; every photo in the trial build. Expressions: not used.
- **Causes measured first:** photo 10 drawn alone, each point coloured by what the build does with it. Moved forward,
  its chest and chin go 3 cm past his outline (hidden behind the front photo), and its back end stops 2 cm short of
  where it met the other photos (the creases). Its back peets are 1.4-2.2 cm past his outline and below the floor (his
  back legs stretched out), so the build leaves out about 85% of them. Fading the move out toward his back would
  stretch his fur 1.58x along him: not built.
- **Trial 3** (`seam_optimizer --whole-10-back-trial`): trial 2's move kept; others dropped only under his front
  peets; photo 10's back peets left out. Better: the creases near his back and the small holes at his back end gone.
  Worse: his back peets' holes bigger. His model saved and put back byte for byte.
- **Correction:** what I called 09 drawing his back peets from underneath is two holes, in his model too (09 draws no
  cell underneath; his far side shows through). Found by counting empty cells and drawing them in red on the model
  (underneath: 32,074 now, 40,406 trial 2, 44,435 trial 3). DECISIONS corrected where I said it.
- The front photo exact (637,497 of 637,497). Tests: full suite 184 passed. check.py: does not exist.
- **Next (owner's call):** his back peets' soles are seen by no photo of him sitting; only photo 10 has them, in
  another pose.

## 2026-12-24 — Session 12, continued: photo 10 for his belly, TRIAL, NOT APPLIED

Owner: "Just use model 10 for his belly, because otherwise there are these weird holes".

- **Photos used:** photo 10 and the front photo; every photo in the trial build. Expressions: not used.
- **Done** (`seam_optimizer --belly-10-trial`, `conform_all(keep_on=...)`): trial 2's move kept; other photos dropped
  only under his front peets; on his underside photo 10 is never left out, only laid onto his outline or the floor
  (20,318 cells). His model saved and put back byte for byte.
- **Result:** empty cells underneath 21,808 (his model now 32,074); photo 10 draws both back peets, his real soles.
  The front photo exact (637,497 of 637,497). Still wrong: a smaller hole beside his right back peet, see-through
  slivers by his back peets, a small hole at his back end, streaks on the back of his back peets, trial 2's crease
  near his back on his left, the fold on his left, 17's streaks. Pictures checked at full size, every empty cell
  drawn in red.
- Tests: full suite 184 passed. check.py: does not exist.
- **Next (owner's call):** put it in his model tentatively, with the rest pinned, or not.


## 2026-12-24 — Session 12, continued: photo 10 for his belly, IN HIS MODEL, TENTATIVELY

Owner: "Apply tentatively".

- **Photos used:** photo 10 and the front photo; every photo in the build. Expressions: not used.
- **Done:** trial 4 is the build's default now (`tools/seam_optimizer.py --reuse-a`; `--no-belly-10` builds him as
  before). His model rebuilt: every array the same as trial 4's; the pictures in `docs/images/overlay/optimized_*.png`
  the same files I checked at full size in trial 4. The front photo exact (637,497 of 637,497, both colourings).
- **Pinned** (MORE_PHOTOS, "Pinned: his belly and peets, what is left", 9 items): the hole beside his right back peet,
  the slivers and the hole at his back end, streaks on his back peets, the crease and the fold on his left, the
  hairline gaps on his right, 17's streaks, photo 10's chest and chin left out; and that what reads his model
  (`recolour.py`, `most_direct_light.py`, `registration_check.py`, `lineup.py`) sees the new belly next time it runs.
- Tests: full suite 184 passed. check.py: does not exist.
- **Next (owner's call):** the pinned holes (3D build fix 2), or something else.

## 2026-12-24 — Session 12, continued: the owner's new rule (consistency first), and what leaves his holes empty

- **The owner's new rule, agreed, not built yet** (DECISIONS, "Which photo makes which part of him: consistency
  first"): each photo governs what it is best for, as whole pieces; gradual, lined-up blends only between photos that
  govern neighbouring parts; the same sharpness, existing pixels moved or recoloured (new pixels only with the
  owner's OK); the front photo 1:1, the others blend into it. The owner's third part, about holes, comes next.
- **Measured what leaves each empty spot empty** (the normal build run with its steps recorded; his model put back
  byte for byte): of 9.26 cm2 empty, 7.39 cm2 has no photo with anything there even before any trimming (beside
  each back peet, at his ear bases), 1.28 cm2 was trimmed by a higher photo's outline or the floor, 0.58 cm2 removed
  so nothing floats. `data/scene/overlay/hole_causes.json`, `docs/images/overlay/2026-12-24_hole_causes.png`.
- **Corrected** (lesson 71): the hole beside his left back peet is 3.13 cm2, not "thin slivers"; trial 4's sheet
  rebuilt with the correction. The sides I named from underneath were right (checked, lesson 30).
- Photos used: none newly; his model as built from all of them. No code changed. check.py: does not exist.
- **Next:** the owner's third part (holes), then build the new rule as a trial.

## 2026-12-24 — Session 12, continued: the Bnuy Anatomy Regularizer planned (owner's review next)

- The owner's third part (holes) and closing words recorded (DECISIONS, "Which photo makes which part of him");
  the plan and 13 suggestions in `docs/REGULARIZER.md`.
- Measured: every photo but the front is kept in model cells 2-4 times wider than its own pixels on him (0.10-0.19
  mm against 0.28-0.45 mm), so those parts of him keep a quarter to a sixth of their photos' detail; suggestion 1
  makes that step 0. The four biggest holes' mirror spots are filled for only 46%, 30%, 46%, 20%.
- Photos used: all of his real photos, measured; no model change, no code change. check.py: does not exist.
- **Next:** the owner looks over the suggestions; then step 0 (his pixel definition).
- **Owner's review:** step 0 approved: one homogeneous pixel size over all of him, the front photo's (0.16 mm on his
  surface); the other suggestions approved. Suggestion 12 (a CLAUDE.md line for other rabbits' fur) shown word for
  word, waiting for the owner's OK. REGULARIZER and DECISIONS updated.
- **CLAUDE.md updated** with the owner's OK: rule 1's second exception (other rabbits' fur, only in the
  Regularizer's hole filling; anywhere else, always ask first), "One pixel definition", current plan
  `docs/REGULARIZER.md`. Read over once more in full: consistent with the rest.

## 2026-12-24 — Session 12, continued: Regularizer step 0, one pixel size over all of him (TRIAL)

- **Built as a trial, not in his model**: `python tools/seam_optimizer.py --reuse-a --fine` (new
  `tools/fine_surface.py`; his model itself is array-for-array unchanged; the trial adds `.cache/optimized_fine.npz`).
  The other photos' colours were kept in the build's cells, 0.28-0.45 mm wide, one sample each; now on a grid 4x finer
  each way (at most 0.13 mm on him), every photo pixel copied over the cells it covers, nothing mixed, nothing made up.
  Photo 17 (0.10 mm) averaged down to 0.16 mm first. Same cells, same photo in each (624,865 build cells, none added).
- **Results** (record: `data/scene/overlay/fine_surface.json`): the front photo exact, 637,497 of 637,497 in his photo
  colours and in the Fullbright. Pixel size over the other photos' part of him, by area: at 0.16 mm 2.7% -> 13.3%,
  0.18-0.24 mm 14.8% -> 46.2%, median 0.25 -> 0.19 mm. Through each photo's camera, inside its part, fine detail kept:
  03 80% -> 98%, 07 87% -> 97%, 04 78% -> 98%, 09 94% -> 101%, 10 87% -> 100%, 08 88% -> 91% (17 too small; 06 not
  comparable: it does not line up with its photo through its camera, before or after). Every point passed the
  build's exact check (some moved in, up to 2 mm; none left out).
- **Found and fixed before showing** (lesson 72): the first version closed the cracks along his back peets' inner
  edges (it joined cells of one photo across depth jumps); the first pictures hid one hole and drew curtains across
  steps between photos. Now a crack stays a crack, holes are painted red where the inside of his surface shows, and
  both versions are drawn the same way.
- **Still coarser than 0.16 mm** where the photo sees him at a slant (his left side from 08 and 07): step 2's job.
- **Not as planned, the owner's call**: 09, 04, 05 (0.145-0.155 mm, within 10%) not averaged down.
- Sheets: `docs/images/review/2026-12-24_step0_{1,2}.png` (six spots; each photo through its own camera) and
  `2026-12-24_step0_sides_{1,2,3}.png` (every side at full size, before and after). First pass, not yet verified.
- Photos used: all of his real photos (anchor, 17, 08, 03, 07, 09, 10, 04, 06, 05), each where it already makes him.
- Tests: `tests/test_fine_surface.py` (8). check.py: does not exist.
- **Next (owner's call):** put step 0 in his model (the build makes the finer layer every time, and his pictures are
  drawn from it), or change it first; then step 1, the three maps.

## 2026-12-24 — Session 12, continued: step 0 in his model tentatively; step 0b and the one-definition rule added

- **Owner:** step 0 approved, on two conditions: (1) a new step before step 1 and before any smoothing: fix his
  shape ("the right angle of him is grievously misaligned. It is jagged, and you can see the inside of him at
  points"; his right, not ours), and classify every loose bit as (a) not supposed to be there, removed, or (b) should
  connect but a hole stops it, fixed in the blends and hole filling; (2) every part of him at the same definition by
  the end. Their words: DECISIONS, "Step 0 approved, on two conditions".
- **Step 0 in his model, tentatively:** every build now makes the finer layer (`--no-fine` to go back), and his side
  pictures are drawn from it at 0.16 mm per picture pixel, each photo's surface on its own, holes red (black on the
  by-photo row, where the front photo's colour is red). Checked: the build's grid is the same, array for array; the
  finer layer is the same as the trial's, array for array; the front photo exact, 637,497 of 637,497, both
  colourings. A small difference from the review sheets: the pictures now work out which way his surface faces
  within each photo's own surface (the sheets did it across seams), so a few thousand pixels at seams and hole edges
  differ in being red (his left 35,712 red pixels now, the sheet 37,954). Red pixels per side: his left 35,712, his
  right 21,906, back 85,142, top 41,364, underneath 56,417.
- **Measured for step 0b** (`docs/images/overlay/2026-12-24_step0b_whose_inside_{his_left,top}.png`): his right side
  is photo 03's part. From his left, 5.35 cm2 of 03's inside shows past his back, up to 9.5 mm wide along about
  6 cm (03 sticks out past his back and curls over; the 10 mm step between 03 and 09 measured before). From above,
  1.65 cm2 of 03's inside shows where his right side should meet his back, with his belly's inside (photo 10) showing
  through the gap. Loose pieces counted (same photo, neighbouring cells, no step over 3 mm): about 1,600 besides each
  photo's main part, about 1,580 of them specks under 0.1 cm2 (5.4 cm2 in all).
- **The definition limit, said plainly:** even seen squarely, 03 (0.180 mm), 07 (0.188) and 10 (0.178) are 11-18%
  coarser than 0.16 mm; from today's photos his right side, left side and belly can reach 0.18-0.19 mm, not 0.16.
  The owner's call how to close it (for example closer photos); never invented detail.
- Plan: `docs/REGULARIZER.md` (step 0b; "By the end: one definition everywhere"; the order now).
- Photos used: all of his real photos, each where it already makes him. Tests: 193 passed. check.py: does not
  exist. First pass, not yet verified.
- **Next session: step 0b**, starting with why photo 03 sticks out past his back and does not meet 09 on top.

## 2026-12-24 — Session 12, continued: step 0b started, the cause of his misaligned right side

- **Owner:** "Start step 0b, keeping in mind our revised rules on photo rank and what you can and can't change now".
- **Cause found, measuring only** (`data/scene/overlay/step0b_cause.json`, picture
  `docs/images/overlay/2026-12-24_step0b_side_outlines.png`): photo 03's back half is placed narrower and longer than
  he is: closer to his middle than his left side (07) by 1-2 cm at his middle and 2.5-3 cm toward his rump, and 1-2 cm
  too far back and up along his back. It comes from 03's own pixels well inside its outline (median 66 px in), seen
  fairly squarely, standing a median 23 mm out from the photos next to it. The two side photos have the same shape
  (length over height 1.043 and 1.033): not his pose, but the depth read from that one photo. Every photo that sees
  his right-back puts it closer in (07 mirrored 5 mm, 05 7 mm, 04 17 mm, 09 21 mm). The old rank rule never checked
  03 against the photos that see his back.
- Also measured, for after the fix: from his right, the inside of 10 (2.9 cm2), 08 (2.3), 07 (2.0) and 06 (2.0)
  shows; from above, 10 (6.3), 03 (3.6), 04 (3.1).
- Photos used: the front photo, 03, 07, 09, 04, 05, 06, 08, 10, 17. Nothing in his model changed. check.py: does not
  exist.
- **Next:** the fix: photo 03 bent gently (its pixels moved, nothing cut or added) to agree with his other photos;
  waiting for the owner's choice of what it should agree with.

## 2026-12-24 — Session 12, continued: the rank rule replaced by "One photo per part, no ranks"

- **Owner:** "I think we should discard the rank rule. We optimize for consistency now, opting for one angle for each
  section of him, no angle extending too far or being chopped up and mangled." The wording I offered was approved:
  the front photo never changes; each other part comes from the one photo that sees it most squarely, no ranks;
  each part one whole piece; neighbours agree where they meet; his ears and peets keep their approved photos.
- Written into CLAUDE.md (one line), DECISIONS ("One photo per part, no ranks", with the owner's words),
  REGULARIZER (rule 2; step 0b now starts with which photo makes each part, then his shape, then the loose pieces)
  and MORE_PHOTOS (the rank rules marked as replaced). Nothing in his model changed.
- **Next, started now:** step 0b part 1, which photo makes each part, by the new rule.

## 2026-12-24 — Session 12, continued: step 0b part 1, which photo makes each part (first pass)

- **Built:** `tools/who_makes_what.py` (tests: `tests/test_who_makes_what.py`), and `seam_optimizer.py
  --placed-only` (every photo placed as now, fitted to the front photo only, saved to .cache/placed_grids.npz; the
  build itself is unchanged). Each spot goes to the photo that sees it most squarely; a change of photo between
  neighbouring spots costs more where their surfaces disagree; small stray pieces go to the photo around them.
- **Kept:** the front photo's part (never changes); his ears exactly as now, photo and surface, nothing added (the
  first run left them free and showed stray bits of 09 floating by his ears, and I had left out the front-photo
  fit: both fixed before this result); his peets from the front photo and 10.
- **Result** (sheet `docs/images/review/2026-12-24_step0b_who_makes_what.png`, report
  `data/scene/overlay/who_makes_what.json`): 07 makes his left side, 06 his left-back, 05 the middle of his back,
  04 his right-back, 03 his right side only, 09 the top of his back, 10 his belly; 08 and 17 almost nothing.
  The parts' surfaces are apart where they meet (median): 03 & 09 19 mm, 05 & 06 19 mm, 10 & front photo 10 mm,
  04 & 05 9 mm, 03 & 04 9 mm; photo 05 stands out behind him as a shell. Black (the inside showing) mostly at his
  right shoulder, where 09 meets 03 and 04.
- Photos used: the front photo, 17, 08, 03, 07, 09, 10, 04, 06, 05. Not in his model; his model files unchanged.
  First pass, not yet verified. check.py: does not exist.
- **Next:** part 2, his shape: each part bent gently to meet its neighbours (pixels moved only; the front photo
  never moves), starting with 05 & 06, 03 & 09 and 03 & 04; then the same check from every side.

## 2026-12-24 — Session 12, continued: step 0b part 2, every part bent to meet its neighbours (trial)

- **Owner:** "his front view, his anchor bnuy self, must still never change upon any circumstances. Make sure none
  of that change amounts to any changed front pixels at all. Begin".
- **Built:** `tools/meet_parts.py` (tests `tests/test_meet_parts.py`): per photo, the gentlest smooth bend (in or out
  from his centre) that meets the front photo all the way and every other part halfway; `seam_optimizer.py
  --one-per-part-trial`: the bends applied, ownership by the map, every part fitted to the front photo only, his
  ears and 10's peets taken over exactly as now. The normal build is unchanged.
- **Two mistakes found and fixed before the result** (rule 7):
  1. Photo 09 was asked to meet the front photo's edge pixels at his top, which the front photo sees edge-on (cos
     0.25), so their depth is a guess; they stand 13-14 mm past his outline as 04 and 06 see him. It bent 09 up to
     36 mm. Cause: every front-photo pixel counted the same. Fix: meet the front photo only where it saw the spot at
     least half head-on (as the earlier bends did); those edge pixels stay exactly as now.
  2. His ears' zone moved (0.09 mm in 03's and 07's ear cells; 0.4 mm in 09's fur round his ears) and 10's peets
     too. Cause: I zeroed the bend at the ear pixels but not in the same cells of the grid, and the parts round them
     changed. Fix: no bend anywhere in those zones, and both taken over exactly from his model now, coarse and fine.
     Checked: 39,195 of 39,195 ear cells and 19,446 of 19,446 peet cells identical.
- **Result** (sheet `docs/images/review/2026-12-24_step0b_meet_*.png`; numbers in REGULARIZER, step 0b): the front
  photo 637,497 of 637,497 in all four checks; the parts meet (05 & 06 19 -> 0.1 mm); the inside showing halved or
  better on every side. **But** through each photo's own camera, his back now sits further inside the side photos'
  outlines (mismatch 03 19.7 -> 27.0%, 07 21.9 -> 24.9%) while the back photos fit better (04 17.8 -> 13.8%).
  Meeting halfway makes neighbours agree with each other, not with their photos. Not applied.
- Photos used: the front photo, 17, 08, 03, 07, 09, 10, 04, 06, 05. His model unchanged (restored byte for byte
  after each trial build). check.py: does not exist.
- **Next (the owner's call; DROPPED 2026-12-25, lesson 73):** where two parts meet, choose the meeting surface by every photo's outline that sees
  there (the shape all the photos agree on), not the plain middle; then the trial again, with the same checks.

## 2026-12-25 — Session 12, continued: outlines are not his shape (lesson 73); step 0b part 2 plan revised

- **Owner:** "Meeting by outlines seems a little bit like setting ourselves up for very harsh banding. They're all
  real photos, some of them he is just doing something slightly differently than the others. We discussed this at
  the very beginning ... Please read what we have discussed about this, then present a plan more adherent to the
  principles upon which this project was made".
- **Read:** MORE_PHOTOS sections 1, 3, 5, 7 (his outline is fur + pose + viewpoint, not biology; checks on biology
  only; a photo is never wrong; the soft body bent gently last), METHOD item 25 (he is not static), DECISIONS on
  colour banding and "One photo per part, no ranks", REGULARIZER rules 3 and 4.
- **The mistake, its cause, the same cause re-checked:** DECISIONS lesson 73. Measured by his size instead (ears left
  out; approved width 15.5, top of head 16.65, length 18.47 cm): now 15.37 / 16.50 / 18.76, trial 15.56 / 16.61 /
  18.41: the trial is closer on all three. The trial sheet `docs/images/review/2026-12-24_step0b_meet_*.png` is
  corrected (the outline items marked information only).
- **Revised plan** (REGULARIZER, step 0b part 2): keep meeting halfway, each part bent gently; add a check that the
  joins do not fold; judge by his size, face, ears, peets and how he looks; other photos' outlines information only.
  Proposed, waiting for the owner. Nothing built or run beyond the size measure; his model unchanged.
- Photos used: none newly (the size measure reads his model and the front photo's surface). check.py: does not
  exist.
- **Next (the owner's call):** the fold check on the trial, then the owner decides whether the trial goes into his
  model tentatively.

## 2026-12-25 — Session 12, continued: step 0b part 2, the fold check and trial 3 (parts meet over a band)

- **Owner:** "Yes, do the plan. As always, make sure the immutable reference front Anchor Bnuy is the same through it
  all".
- **Fold check on trial 2** (scratch `fold0b.py`, criterion fixed before looking): 45% of its joins folded; the
  shaded shape (grey by surface direction) showed creases along every join and small pinched dents. Cause: parts met
  on a line, on their own side only, with a bend that had no stiffness.
- **Trial 3:** `tools/meet_parts.py` now makes two parts agree over a band (5.6 mm each side, fading out) and gives
  the bend stiffness; pins exact; the front photo met as before. Tests: `tests/test_meet_parts.py` (a new test: two
  parts meeting at different slopes share the turn; the pinned-zone test moved from his top pole to his middle,
  where the grid's columns do not crowd). Wider bands tried on the surface before the build: worse, not used.
- **Results** (REGULARIZER step 0b part 2; sheet `docs/images/review/2026-12-25_step0b_meet_band_*.png`): the front
  photo 637,497 of 637,497 in all four checks; ears and peets identical; his size closer to approved than now; joins
  between other photos folding 30% now, 32% trial 2, 19% trial 3; still folding: two hooks behind his head (09 with
  04 and 06), his belly's joins, the front photo's own edge (unchanged). Holes: 1.31 cm2 filled, 0.14 cm2 opened
  (09, upper right front). Not applied; his model restored byte for byte.
- Photos used: the front photo, 17, 08, 03, 07, 09, 10, 04, 06, 05. check.py: does not exist.
- **Next (the owner's call):** put trial 3 in his model tentatively, or first work on the two hooks behind his head;
  then step 0b part 3 (his right ear, checked pixel by pixel).

## 2026-12-25 — Session 12, continued: step 0b part 2, the hooks fixed and in his model (tentatively)

- **Asked** (owner): "Fix the hooks, then apply, and ensure the front anchor bnuy is the same after it all".
- **Corrected first (rule 7):** I had written that the hooks were where 04 sees him "nearly edge-on". Measured: there
  09 and 04 (and 09 and 06) see the spot about equally, each about 60 degrees from head-on, so the join wanders.
  Corrected in REGULARIZER and on the trial 3 sheet (page 1 redrawn); the same claim was not made elsewhere.
- **Cause of the hooks:** each part was bent on its own; at the two points where three parts meet, a part was pulled
  two ways and the parts stayed up to about 1 mm apart at different slopes. Wider bands and weighting by how squarely
  each photo sees made no difference (tried on the surface before the build).
- **Fix** (`tools/meet_parts.py`): all parts' bends solved together, each part keeping its own photo's size, parts
  held still beside the front photo's edge-on edge, then each join handed over exactly. In the build by default
  (`tools/seam_optimizer.py`; `--by-rank` for the build before step 0b). His ears and 10's peets come from a fixed
  copy of his model before step 0b (`.cache/step0b_before*.npz`). Tests: `tests/test_meet_parts.py` (new: three parts
  solved together meet where all three join, keep their size, pins exactly 0, the front photo unmoved).
- **Two runs not kept** (lesson 74): the first made him wider (15.88 cm: nothing held a part to its own photo, so the
  front photo's pull carried every part outward); the second opened 0.54 cm2 of holes (pieces beside the front
  photo's edge-on edge were carried 13 mm and 4 mm outward and left out). His model was put back byte for byte before
  each rebuild.
- **Results** (REGULARIZER step 0b part 2; sheet `docs/images/review/2026-12-25_step0b_applied_*.png`): the front
  photo 637,497 of 637,497 identical in all four checks, cells and surface identical; ears and peets identical; his
  size 15.46 / 16.57 / 18.71 cm (approved 15.5 / 16.65 / 18.47); joins between other photos folding 30% before, 19%
  trial 3, 6% now (both hooks 0%); still folding: his belly's joins, 07 & 09 near his left ear, 17 & 10 (worse), the
  front photo's own edge; inside showing lower than before on every side, a little more than trial 3 from behind (a
  thin rim at the front photo's edge); holes: 1.16 cm2 filled, 7 single cells emptied, each listed.
- In his model, tentatively. Photos used: the front photo, 17, 08, 03, 07, 09, 10, 04, 06, 05. check.py: does not exist.
- **Next:** step 0b part 3, his right ear (from 03, a Sensitive Bnuy Area), checked pixel by pixel; open questions for
  the owner: the front photo's edge-on edge (its joins fold 66%, and the thin red rim there), the build's
  outline-to-box placement (lesson 73), stage B's index-order blend (step 4).

## 2026-12-25 — Session 12, continued: step 0b part 3, his right ear checked (nothing changed)

- **Asked** (owner): go on to part 3, "making sure the front anchor bnuy image is 1:1 identical by the end".
- **Checked** his right ear (a Sensitive Bnuy Area; the front photo and 03) against the approved ear, his model before
  step 0b: cell by cell, in the finer layer, and pixel by pixel in full-size renders from his right, above, behind, his
  left and the front, with 12x pixel grids of every changed spot (precision protocol step 5).
- **Result:** the ear itself is identical (20,030 of 20,030 cells; 320,480 of 320,480 fine cells in every array). His
  head around it moved a little with step 0b's bend (photo 09; at most 1.7 mm within 1.4 mm of the ear, no cell
  emptied or filled). Six spots around the ear changed, each listed with its reason (REGULARIZER step 0b part 3;
  sheet `docs/images/review/2026-12-25_step0b_right_ear_*.png`): two a little worse from his right, one mixed, two
  better or the same, one known hole now showing his far side's inside.
- Nothing changed in his model: `.cache/optimized*` byte for byte the build checked before; the front photo 637,497
  of 637,497 identical in all four checks.
- Photos used: the front photo and 03 (his right ear), 09 and 06 (around it). check.py: does not exist.
- Scratch tools (not committed): `ear3/ear_check.py`, `ear_render.py`, `ear_compare.py`, `ear_grids.py`, `sheet_ear.py`.
- **Owner:** "I think it looks better, but I am undecided on it. If it doesn't end up shaping up well in the later
  steps we can give it special care." Kept as it is; to be looked at again later.
- **Next:** step 0b part 4, the same check everywhere.

## 2026-12-25 — Session 12, overnight: step 0b parts 4 and 5 (owner asleep; judgment calls in NIGHT.log)

- **Asked** (owner, going to bed): "Just get as much done as you physically can... Once you're done with a step, just
  move to the next one", stop at the next stopping point after 9 AM Eastern (14:00 UTC) and write everything up;
  judgment calls that would need the owner's OK go in `NIGHT.log` for approve / deny in the morning.
- **Part 4, the inside showing by cause** (REGULARIZER step 0b part 4): every red pixel in the six full-size views
  classified (ears and peets 957 mm2, holes 1,474, outline curls 183, folds at joins 165, folds inside a part 113,
  beside the front's edge-on edge 52). Shared cause of most folds and curls: the front photo's flat 4 px rim stands
  outside the photo beside it (median 11 mm by 09). Fix tried twice (`tools/rim_depth.py`: the rim slid along the
  front camera's own lines of sight) and **undone**, worse both times (trial A: 3.6 mm narrower, more red everywhere,
  one front pixel lost in the finer layer; trial B: joins folding 66 -> 58% but more red on four sides and 58 front
  pixels lost in the finer layer). The tool stays, switched off. Open question for the owner.
- **Part 5, loose pieces** (`tools/loose_pieces.py`): 2,159 pieces classified; the 229 floating specks (1.4 mm2,
  between his ears) removed, as a judgment call (NIGHT.log #4). Rebuilt: the front photo 637,497 of 637,497 in all
  four checks; ears and peets identical; size 15.46 / 16.57 / 18.71 cm and folds unchanged; +765 px red from behind
  where the specks lay over the hole behind his ear bases.
- `tools/meet_parts.py` now reads the front photo's surface from the placed photos instead of the last build
  (identical: 373,736 cells, within 4.8e-6 mm), so the chain does not depend on the previous build.
- Tests: `tests/test_rim_depth.py`, `tests/test_loose_pieces.py` (new). Sheet:
  `docs/images/review/2026-12-25_step0b_parts4_5_*.png`. Photos used: the front photo, 17, 08, 03, 07, 09, 10, 04, 06,
  05; no other rabbit's photo. check.py: does not exist. First pass, not yet verified.
- **Next:** Regularizer step 1, the three maps.

## 2026-12-25 — Session 12, overnight: Regularizer step 1, the three maps (measuring only)

- `tools/three_maps.py` (tests `tests/test_three_maps.py`): his colour, fur grain and detail, measured from his real
  photos; numbers in `data/scene/overlay/three_maps.json`; sheet `docs/images/review/2026-12-25_step1_three_maps.png`.
- Colour: his white fur Lab 79.1 / 2.0 / 3.2; lighter on top of his back, darker low on him and on his chest (up to
  6 and 8 L*); joins between photos already within 0.6 L*.
- Grain: read per photo, checked against the strands in crops of eight photos. A reader bias of up to 6 deg at fine
  strand spacing (pixel differences) was found by a test and fixed (Gaussian slopes, under 0.5 deg). **Found:** two
  photos of the same patch disagree, 70-80 deg for photos on the same side of him: systematic; cause not settled
  (strands standing out from his surface, the photos not lined up finely enough, or his fur lying differently).
  Matters for the blends.
- Detail: each photo's definition (strands read at 1.25-1.5 px everywhere but 05, the blurred one, at 2.0 px);
  03 the sharpest, the front photo below most (compression), 05 the softest.
- Nothing in his model changed. Photos used: the front photo, 17, 08, 03, 07, 09, 10, 04, 06, 05; no other rabbit's
  photo. check.py: does not exist. First pass, not yet verified.
- **Next:** holes step one (plan order: 3 holes step one, then 4 the blend pilot).

## 2026-12-25 — Session 12, overnight: holes step one (measuring only)

- `tools/holes_one.py` (test `tests/test_holes_one.py`): every hole of his model (986 mm2) tested against every photo
  of him from its own camera. Only 36 mm2 are seen by a photo whose own surface is at the spot; 950 mm2 by none
  (beside his back peets underneath 355 + 288 mm2, photo 10 seeing past them in another pose; on top of his head in
  front of his ear bases 147 + 104 mm2, hidden by his ears). Judgment call NIGHT.log #5 (what counts as seen).
- Sheet `docs/images/review/2026-12-25_holes_step1.png`. Nothing filled; his model unchanged. Photos used: the front
  photo, 17, 08, 03, 07, 09, 10, 04, 06, 05; no other rabbit's photo. check.py: does not exist.
- **Next:** the blend pilot on his left (plan step 4), then holes step two.

## 2026-12-25 — Session 12, overnight: step 4 pilot on his left (trial, not applied)

- `tools/front_strands_pilot.py` (test `tests/test_front_strands_pilot.py`): the front photo's slanted pixels on his
  left side (each a patch of him 0.6-2 mm long) given 07's strands inside their patches, each pixel's average kept
  exactly (38,131 of 38,131). Eyes, marks, whisker pads, ears, peets and whiskers kept clear. Mixed at full size:
  fur low on his side, a hatched texture higher up. Not applied; nothing in his model changed (no rebuild).
- Judgment calls NIGHT.log #6 (front & 07 instead of 08; the approach; my reading of step 5). Sheet
  `docs/images/review/2026-12-25_step4_pilot_left.png`. Photos used: the front photo and 07 (his model drawn with all
  ten). No other rabbit's photo. check.py: does not exist.
- **Next:** the owner's choice on the sheet (tune it, step 5 first, or drop it); meanwhile holes step two's list.

## 2026-12-25 — Session 12, overnight: step 6, photo 05 checked (two trials, not applied)

- The plan's "75% pulled in" was an older build: now 3%. Before any bend 05 lies outside every neighbour behind his
  middle (8-17 mm), and the neighbours disagree among themselves there too (3-18 mm). Likely cause: stage A's move for
  05, the largest of any photo (4.5 deg, 11.4 mm) and the most weakly fitted (9,468 overlap points).
- Two trial builds on a backup copy (05's backward shift undone; 05's whole stage A move removed), his model restored
  after each (byte for byte). Without the move 05 meets its neighbours with almost no bend (median 0.1 mm against 3.1)
  and folds between photos drop to 5.6% (now 6.0%), but his length comes out 17.96 cm against the approved 18.47 (now
  18.71). Front photo 637,497 of 637,497 in all four checks in both; ears and peets identical. Not applied.
- A near-repeat of lesson 73 caught and logged (NIGHT.log #7): outlines looked at as information only.
- Sheet `docs/images/review/2026-12-25_step6_photo05.png`. Photos used: 05 with 04, 06, 07, 03, 09, 10 and the
  front photo (his model). No other rabbit's photo. check.py: does not exist. First pass, not yet verified.
- Trial 3 (run afterwards): 05 halfway, 4 mm forward: his length 18.41 cm (0.6 mm from approved), every bend
  smaller, folds 5.7%, inside showing within 1.2%; front photo, ears and peets identical; restored. My suggestion.
- **Next:** the owner's choice on 05 (keep, drop the move, halfway, or look again at his approved length).

## 2026-12-25 — Session 12, overnight: holes step two, the list (nothing filled)

- `tools/holes_two_list.py` (test `tests/test_holes_two_list.py`), list in `data/scene/overlay/holes_two_list.json`:
  12 holes of 1 mm2 or more, 976.5 mm2. None needs other rabbits (each has more of his own fur around it than its
  size); his mirror fills only 4 small ones. By rule 51.9 mm2; owner-guided 924.6 mm2 (beside his back peets by
  anatomy, in front of his ear bases, beside his right eye, one with dark fur around it). Spot-by-spot reasons in
  NIGHT.log #8 (one corrected after checking cell by cell: the hole on top of his left side borders his left eye
  ring, not his ear).
- Sheet `docs/images/review/2026-12-25_holes_step2_list.png`. Nothing filled; his model unchanged. Photos used: his
  model (all ten photos of him). No other rabbit's photo. check.py: does not exist.
- **Next:** the owner's OK per hole; the 51.9 mm2 by rule can be filled once the build can take points into empty
  cells.

## 2026-12-25 — Session 12, overnight: why photos disagree on his fur (measuring only)

- `tools/fur_stand.py` (test `tests/test_fur_stand.py`), numbers in `data/scene/overlay/fur_stand.json`. Step 1 found
  two photos of the same patch disagreeing on his fur's direction by 70-80 deg. Cause, first pass: his strands stand
  out from his skin, so each photo sees them at its own angle. No flat direction on his model's surface fits any two
  photos (59-74 deg apart); each photo's strands fan out from a spot in front of its own camera (five photos, five
  places on him); two photos together give the strand's 3D direction (about 35-70 deg out from his skin, lying down
  his back and sides), which predicts a third photo about three times better than the grain map's way.
- Meaning: the grain map is each camera's view, not his strands; on a flat coat, joins between photos will always
  show his strands turning (the step 4 pilot's hatched look). His strand coat (the plan's strand hair) built from
  this would show the right fan in every view. The owner's choice on the sheet
  `docs/images/review/2026-12-25_fur_stands_out.png`. NIGHT.log #9.
- Photos used: 03, 04, 05, 06, 07 and his model. No other rabbit's photo. Nothing in his model changed. check.py:
  does not exist. First pass, not yet verified.
- His strand map over all of him (`python tools/fur_stand.py --map`: `.cache/his_strands.npz`,
  `data/scene/overlay/his_strands.json`): from all ten photos where two or more see a patch, 44% of him. Elevation
  median 45-54 deg on his front, sides, back and underneath (26 on top of his head, thinly seen); tips leaning within
  45 deg of straight down on 67-86% of his front, sides and back; where three or more photos see a patch, all agree
  on 92% of his sides and back. Nothing uses it yet.
- **Next:** the owner's choice (joins on the flat coat as a stopgap, or his strand coat brought forward).

## 2026-12-25 — Session 12, overnight: the morning write-up (stopped at 11:20 UTC)

- **Why I stopped before 14:00:** every next step needs the owner's decision (photo 05's place, his coat after the fur
  finding, the holes one by one, the step 4 pilot, the front photo's rim). The owner's words: stop if I "genuinely
  need my input".
- **What changed in his model tonight: one thing**, the 229 floating specks at the top of his head (NIGHT.log #4).
  Everything else was measuring, a list, or a trial restored byte for byte (checked against the backup).
- **The front photo**, checked on the live model at the end: 637,497 of 637,497 identical in all four checks (coarse
  and fine, photo colours and Fullbright relit), nothing outside his outline, nothing empty. His ears and peets
  identical throughout. His size 15.46 / 16.57 / 18.71 cm (approved 15.5 / 16.65 / 18.47).
- **Sheets of the night** (`docs/images/review/`): `2026-12-25_night_summary.png` (start here),
  `2026-12-25_step0b_parts4_5_1/2.png`, `2026-12-25_step1_three_maps.png`, `2026-12-25_holes_step1.png`,
  `2026-12-25_step4_pilot_left.png`, `2026-12-25_step6_photo05.png`, `2026-12-25_holes_step2_list.png`,
  `2026-12-25_fur_stands_out.png`.
- **Judgment calls for approve / deny:** `NIGHT.log` #1-#9, each with how to undo it.
- **Open questions:** photo 05 (keep / drop its first move / halfway, suggested / look again at his approved length);
  his coat (joins on the flat coat as a stopgap, or his strand coat brought forward, or more checking); the step 4
  pilot; the holes (the 51.9 mm2 by rule, and the owner-guided ones); the front photo's rim; carried over: the backs of
  his ears, his ears taller from 04 and 06, his chest greyer than his back, one definition (sharper photos softened),
  the build's outline-to-box placement, stage B's index-order blend.
- Photos used tonight: all ten of him (the front photo; 17, 08, 03, 07, 09, 10, 04, 06, 05); expressions never; no
  other rabbit's photo. check.py: does not exist, so nothing is called a match. Tests: 217 passed.
- **Next:** the owner's answers, then the step each one opens.

## 2026-12-25 — Session 12, continued: step 6, photo 05 moved halfway (applied, tentatively)

- **Asked** (owner, after the morning write-up): "Apply 05 halfway".
- **Done:** `OWNER_MOVES` in `tools/seam_optimizer.py`, applied after stage A: photo 05 keeps half of stage A's 7.93 mm
  backward shift (3.96 mm forward of stage A's place); its turn, the rest of its shift, size and white balance, and
  every other photo exactly as stage A left them. Stage A's own moves stay in the cache (`moves_stage_a`), so deleting
  the entry undoes it. The step 0b chain run, the loose pieces listed again on the new build by NIGHT.log #4's rule
  (225 floating specks removed, 1.35 mm2; last night 229), and the build again. Test:
  `tests/test_pixel_models.py::test_the_owners_move_for_photo_05_keeps_half_its_shift_forward_and_nothing_else`.
- **Results** (sheet `docs/images/review/2026-12-25_step6_05_halfway.png`): the front photo 637,497 of 637,497
  identical in all four checks, its cells and surface identical; his ears and 10's peets identical in every cell and
  array, nothing within 6 cells of them moved, and drawn on their own identical pixel for pixel in every view (in the
  full pictures only their edges changed: 70 px of red at his right ear's base now covered by 09's head beside it,
  about 100 px of peet showing through at his bottom edge from behind). His size 15.47 / 16.57 / 18.41 cm (approved
  15.5 / 16.65 / 18.47). Bends 05 / 04 / 06 -3.1 / +2.1 / +2.6 -> -1.9 / +0.9 / +1.6 mm. Folds between photos 6.0 ->
  5.7% (04 & 10 27 -> 21%, 05 & 10 0 -> 4%). Inside showing +241 px behind, +168 his right, +50 left, +131
  underneath, +13 top (slivers along red already there at his bottom edge). The same as the halfway trial but for
  4 cells and the specks.
- **Holes** (lesson 72, cell by cell): 5 single cells emptied (0.034 mm2, the grid's top pole behind his head, each
  05's); 87 filled (4.92 mm2), 4.69 mm2 of them hole (9) low on his back right, now covered by a separate 33-cell
  piece of 05. **My slips:** the halfway trial filled the same 4.69 mm2, and my step 6 sheet listed only the cells
  it emptied, so the owner chose without knowing; and that sheet gave trials 1 and 2 as "1-1.2 cm2" filled, a decimal
  slip (12.3 and 9.0 mm2, about 7.2 of it in hole (9)), without saying where. Cause: I copied the holes as one total
  and never traced where the filled cells were, which lesson 72 asks ("any spot that went from a hole to filled is
  traced to the points that draw it"). Re-checked: every other number on that sheet item against the trials' own
  measurements (bends, folds, red pixels, size: as written); the night's other reports that changed holes: step 0b
  part 5 says where (between his ears); the front rim trials (part 4) gave 0.68 and 0.91 cm2 emptied without saying
  where, but both were undone, so nothing in his model comes from them. Step 6 sheet corrected. Asked the owner: hold hole (9) empty as it was, or keep 05's piece. Holes list refreshed
  (`tools/holes_one.py`, `tools/holes_two_list.py`): 12 holes, 971.1 mm2 (was 976.5), 51.9 by rule (unchanged), hole
  (9) 2.9 mm2 (was 7.9). The holes step two sheet's pictures show the model before this change.
- Not re-run (unaffected or information only): the light fits (a pure shift moves 05's points and its camera
  together, so its light is unchanged); the three maps and the fur measurement (measured on the build before; a
  4 mm shift of one photo does not change what they found).
- Photos used: all ten of him (the front photo; 17, 08, 03, 07, 09, 10, 04, 06, 05); no other rabbit's photo.
  check.py: does not exist, so nothing is called a match. Tests: 219 passed. First pass, not yet verified.
- **Owner on hole (9):** "it is so small it isn't worth going back just to change it. Not a rule change, just that
  whenever we smooth stuff and make it all align with the grain and color it won't really matter anyways": kept as
  it is; lessons 72 and 75 stand.
- **Next:** Regularizer step 4, the blends at every border (the plan: after the pilot on his left, his back), once the
  owner picks how (flat coat as a stopgap with his strand map, or the strand coat first); then step 5, holes step two.

## 2026-12-25 — Session 12, continued: his coat (owner's correction), and the plan

- **Owner:** "Can you please re-read what we said about anatomy? It is a real coat for a little bun, it's just that
  either his fur was ruffled or he changed directions or you measured weird. Anyways, since he is a little bnuy with
  fur, yes, the fur is elevated from his skin. For now, let's do a flat coat, then we add strand coat towards the end.
  Write that into the plan if it isn't already, and then begin".
- **Re-read:** REGULARIZER owner rule 8 (his anatomy first), DECISIONS "He is not static" ("Their fur can get
  smushed"; each photo its own moment), MORE_PHOTOS section 1 (his fur: a per-photo, soft layer) and section 7.
- **The mistake, its cause, re-checked** (DECISIONS lesson 76): overnight I called "cause found: his strands stand out
  about 35-70 deg" from a fit that treats his coat as the same in every photo, dropping step 1's other listed causes
  (his fur lying differently, the photos not lined up finely enough). Corrected as one reading, information only, in
  REGULARIZER step 1, NIGHT.log #9, the fur sheet and the night summary sheet (both rebuilt with the correction at the
  top). The strand map rests on the same assumption: nothing uses it, and step 4 will not.
- **Written into the plan:** REGULARIZER owner rule 9 (a flat coat now, his strand coat towards the end, after the
  Regularizer and before the wisps and whiskers; joins lined up from the two photos' own pixels) and the step order;
  PLAN "Layers" 2; DECISIONS "His coat: flat now, strands towards the end".
- **Next:** step 4 on his back, as a trial.

## 2026-12-26 — Session 12, continued: step 4 on his back, the blend trial (flat coat; not applied)

- **Asked:** begin step 4 on the flat coat (owner rule 9). Plan item 4: after the pilot on his left, his back.
- **Built:** `tools/border_blend.py` (tests `tests/test_border_blend.py`). Reads each photo on his fine surface exactly
  as the build makes it, now also on cells it does not make. It follows the build step by step: stage A's move with
  the owner's changes, the earlier bend, 10's whole-photo belly move, the ear pixels left out where his ears come
  from other photos, and the meet bend (not over his ears or peets). Checked on each photo's own cells
  (`--check-sampler`), within one level: 09 99.99%, 10 99.9%, 04 99.9%, 06 99.9%; 05 99.6% (photo light) and
  98.7% (Fullbright), 99.4% within three. The 05 remainder is the build's own seam blend, carried per build cell;
  it is used only for 05's colour just outside its own area.
  Two misses found by that check and fixed: photo 10's belly move, and the ear pixels left out of 09.
- **The trial** (`python tools/border_blend.py`, `--draw`): at 05's joins with 04, 06 and 09, in a band 1.5 mm
  either side:
  - the hand-over line moved to where it crosses the fewest strands and the two photos look most alike, each pixel
    taking ONE photo's colour;
  - the colour difference shared halfway, fading over 10 deg (as the build's seam blend), never at the front, his
    ears and peets, or his identity pixels, nor within 2 mm of them;
  - whether strands could be moved to meet: measured only.

  Parameters fixed before the first run. 05 & 10: nothing to blend (the whole join is within 6 cells of dark fur near
  the floor, which counts as identity).
- **Results:**
  - Colour across the joins already meets: the same spot differs by 0.38 (05/04), 0.51 (05/06) and 0.67 (05/09) dE
    median.
  - Strands do not correspond between photos at any shift up to 0.35 mm: correlation -0.01 to 0.03.
  - Lines 169 → 128 mm (04), 194 → 168 mm (06), 89 → 75 mm (09), counting their stairs.
  - 29,494 cells changed photo. 380,009 Fullbright cells recoloured: 269,494 by one level, 63,647 by 2-3, 46,868 by
    more (20,169 where the line moved; 26,369 in 09 beside its join with 05 near the top of his head, where the
    photos differ most).
  - At his pixel size (1:1) before and after are hard to tell apart; at 2× the lines are smoother but every join
    still shows. What shows is texture: 05 is the softest photo (sharpness 0.075, strands 2.0 px; 04 and 06 0.16,
    09 0.12), and each photo's grain runs its own way.
  - So: not better. Not applied, and not carried to his other borders (rule 5).
- **Safe:**
  - His surface arrays are identical (own, r, keep, pixel size), so shape, holes, size and inside-showing are
    unchanged.
  - Front photo 637,497 of 637,497 identical, photo colours and Fullbright relit (outside 0, empty 0).
  - Ears and peets 1,106,304 of 1,106,304 fine cells identical.
- **Sheet:** `docs/images/review/2026-12-26_step4_back_trial.png`, with the choices (a) one definition near the joins
  (#29: the sharper photos softened toward 05 gradually, never sharpening 05), (b) the grain turned gradually over
  about 1 cm, (c) leave the back's joins for the strand coat.
- **Slip caught before sending:** the sheet first said "most by a fraction of a level", and then a count I had typed
  before checking (28,016). Both were replaced by the measured split above.
- Photos used: 05, 04, 06, 09, 10 (as his model has them); no other rabbit's photo. check.py: does not exist. First
  pass, not yet verified.
- **Next:** the owner's choice for his back's joins; then the other borders the same way, or step 5 (holes step two).

## 2026-12-26 — Session 12, continued: one definition means one sharpness (owner's correction)

- **Owner**, on the back trial's three choices: "well, he has one definition, no? we sorta established that. There
  can't be bnuy seams".
- **The mistake and its cause** (DECISIONS lesson 77): owner rule 4 (2026-12-24) says "The same sharpness
  everywhere", and rule 3 rules out hard cuts. But the plan's "one definition" check measured pixel size only, which
  step 0 had delivered, so sharpness fell outside the check. I kept treating sharpness as optional: a "suggestion" in
  step 1, an open item in the morning write-up, and choice (a) on the back trial's sheet. Choice (c), leaving the
  joins for the strand coat, was never allowed.
- **Corrected:** REGULARIZER "By the end" (definition is sharpness too; the end check covers both), step 1's note,
  step 4's back trial note, DECISIONS "One definition means one sharpness; no seams", and the back trial sheet
  (rebuilt with the correction at the top). The morning write-up's open list above stays as written; this entry
  supersedes its "one definition" item.
- **Where each photo stands** (step 1's strand width in mm on him, his fur seen squarely; the front photo 0.25 mm):
  - sharper: 17 -43% (before his model averages it down), 04 -9%, 03 -6%, 10 -4%, 08 -3%;
  - the same: 06;
  - softer: 09 +4%, 07 +8%, 05 +31%.

  The sharper ones get softened to the front's (the rule). His ears (03, 07) and peets (10) stay exactly as they
  are unless the owner says otherwise.
- **Photo 05, a trial (nothing in his model changed):** 05 is soft in the photo itself. Undoing its own blur
  (Richardson-Lucy, a round blur of 0.6 px, 15 iterations, on the part of 05 seen squarely) brings it to 0.237 mm.
  It sharpens the strands 05 already has. Blurring the result again gives back photo 05 within 0.11 levels
  (median; 0.75 at p99): close, but not exactly 1:1. 0.8 and 1.0 px gave 0.293 and 0.341 mm (worse).
  At 8x: no compression blocks or halos sharpened up (first pass).
  Sheet `docs/images/review/2026-12-26_one_definition.png`.
- **Open for the owner:** whether undoing 05's own blur counts under rule 4's upscaling condition (it ties back by
  blurring, not exactly 1:1); the same question for 07 and 09, which are slightly soft.
- **Next:** the definition step as one trial: the sharper photos softened, and 05 (07, 09) raised if allowed; then
  the joins' grain lined up gradually (rule 3); then step 4 on every border.

## 2026-12-26: one definition, every photo at the front photo's sharpness (trial; not in his model yet)

Owner: "Yes, that's fine. He needs to have one definition and one sharpness for one little bun. Make sure his strands
are consistently bnuy" (recorded in DECISIONS and REGULARIZER). Photos used as references of him: all ten (the front
photo the target, never changed); expressions never; no other rabbit's photo. check.py does not exist, so nothing is
called a match. First pass, not yet verified.

- **New tool** `tools/one_definition.py`. It writes `.cache/one_definition/optimized_fine.npz` and
  `data/scene/overlay/one_definition.json`; the tests are `tests/test_one_definition.py`.
  - Each photo is sized by bisection to step 1's strand width of the front photo, 0.250 mm, within 1%.
    A sharper photo is softened. A softer one has its own blur undone (Richardson-Lucy, 15 iterations).
  - Results: 17 0.180 -> 0.249; 08 0.242 -> 0.250; 03 0.236 -> 0.249; 04 0.228 -> 0.249; 10 0.239 -> 0.250;
    06 already 0.250; 07 0.269 -> 0.250; 09 0.259 -> 0.251; 05 0.328 -> 0.250 (its own blur of 0.50 px undone).
  - Blurred again, 05 gives back its photo within 0.011 levels (median; 0.075 at p99), and 07 and 09 within 0.0001.
    09's change is so slight that most of its cells moved by less than a level.
  - Each fine cell takes the change at the photo pixel the build took there, added to the build's colour, so the
    build's own seam blend is kept.
- **Reader fixed:** `tools/border_blend.py` now places 03 and 07's side ears as the build does (`ear_depth.side_ear`,
  left unbent) instead of refusing those photos. Sampler check against the build, within 1 level (photo light /
  Fullbright): 03 921,465 / 931,081 of 934,192; 07 837,772 / 839,229 of 840,558. `photo_on_fine` can now take a
  filter and returns the photo's colours before averaging.
- **Kept exactly:**
  - Front photo: 637,497 of 637,497 identical, photo colours and Fullbright relit (outside 0, empty 0).
  - Ears and 10's peets: 1,106,304 of 1,106,304 fine cells identical, both layers.
  - Every identity cell, with 2 mm round it (fading in): 74,659 cells, 52,638 of them low on him. The dark shadow
    where he meets the floor may be his back peets, so when unsure it is left untouched.
  - His surface: own, r, keep and pixel_mm identical. Holes are the same pixels in every view (back 3,952,
    his left 26,084, his right 50,675, top 62,804, underneath 22,043).
- **Left unchanged:** where the reader does not rebuild the build's colour within 3 levels, so which pixel the build
  used isn't known. 05: 4,014 fine cells (11 patches, low on his back, up -42 to -21). 03: 2,009 (his right side,
  low). 04: 538. The rest under 250 each. These need their cause found before this goes into his model.
- **Measured on his model, the strand width can't confirm it:** drawn at 0.08 mm a pixel, every part reads about
  0.08 mm. So it reads the picture's own pixels, not his strands; at 0.16 mm it also mixes in how slanted each part
  is to the view. One sharpness is therefore measured per photo and checked by eye at the joins (2x crops): each
  side about equally crisp now, 05 crisper than before.
- **Every join still shows:** the strands meet at an angle (a chevron along the line). That is the grain, step 4's
  job (rule 3).
- **Sheet:** `docs/images/review/2026-12-26_one_definition_trial.png`. Tests: 228 passed.
- **Next:** the owner's OK to put one definition into his model, after the unchanged patches are found. Then step 4
  at every join: the grain turned gradually, colour matched, no seams.

## 2026-12-26: one definition IN HIS MODEL (owner: "Find then apply")

Photos used as references of him: all ten (the front photo the target, never changed); expressions never; no other
rabbit's photo. check.py does not exist, so nothing is called a match. First pass, not yet verified.

- **Found: the trial's unchanged patches were my reader's mistake, not his model.** The build spreads its seam
  blend smoothly between the centres of its cells (`fine_surface.upsample`). My reader (`border_blend.built_change`)
  took one flat value per cell, so where the blend changes quickly it was more than 3 levels off, with the right
  photo pixel.
  - Tested three causes on 05, 03 and 04. Spreading as the build does halved the patches (05 4,014 -> 1,915);
    no cell lacked a photo pixel. Each cell's value fitted to the build (6 rounds): 05 and 03 -> 0.
  - New: `border_blend.fit_spread` / `built_change_spread`. A test covers it, and found a weakness first: cells with
    nothing observed now take their nearest observed cell's value.
  - Trial re-run with it: 17, 08, 03, 04, 05 -> 0 cells. 07 has 29, 09 207 and 10 92 left for the reader; they
    don't matter for the build.
- **Applied:** `python tools/one_definition.py --apply` sets "applied" in `data/scene/overlay/one_definition.json`.
  The build (`seam_optimizer` -> `fine_surface.build(..., sharp=one_definition.for_build(own, LB))`) filters each
  photo at its source, before its averaging and seam blend, faded by the kept weight (0: nothing added). No reader
  is involved, and every rebuild keeps it. A new trial run keeps the owner's switch as it is.
  - Rebuilt: `python tools/seam_optimizer.py --reuse-a`. Cells changed: 2,865,893 (photo colours), 3,170,698
    (Fullbright).
  - The model before is in `.cache/before_one_definition/` (to compare, or undo).
- **Checked after the rebuild:**
  - Front photo: 637,497 of 637,497 identical, photo colours and Fullbright relit (the build's check and an
    independent one).
  - Ears and 10's peets: 1,106,304 of 1,106,304 fine cells identical.
  - Every kept cell (weight 0): 7,154,496 of 7,154,496 identical.
  - His shape: the build grid (own, r, lab, lab_photo_light, dL, dR) and the fine own, r, keep, pixel_mm all
    identical.
  - Holes: the same pixels in every view (back 3,952, his left 26,084, his right 50,675, top 62,804,
    underneath 22,043).
  - Against the trial: photo colours within 1 level in all 10,009,358 cells. Fullbright too, except 29 cells
    (largest 5 levels), all 03's brightest highlights (up -23 to -28, round -93 to -95), past white. The trial
    started from the stored colours clipped at 255; the build starts from the photo's own (more faithful).
  - Joins at 2x: each side about equally crisp; every join still shows, from the grain.
- **Sheet:** `docs/images/review/2026-12-26_one_definition_applied.png`. Tests: 229 passed.
- **Next:** step 4 at every join: the grain turned gradually, colour matched, no seams (rule 3).

## 2026-12-26: step 4 started: his grain at the joins measured (nothing changed; stuck, owner's call)

Owner: "Start step 4". Photos used as references of him: all ten (his model as built), and 04, 05, 06 and 07 read in
their own pictures. Expressions never; no other rabbit's photo. check.py does not exist, so nothing is called a match.

- **New tool** `tools/grain_joins.py` writes `data/scene/overlay/grain_joins.json`; test `tests/test_grain_joins.py`.
  - Measures each side's grain at every join on his model as built: Fullbright L*, each photo's own cells, a
    structure tensor over 1 mm.
  - Weighted median angle between the two sides: 07|06 78 deg, 03|04 76, 03|09 73, 04|05 73, 09|05 69, 06|05 62,
    07|09 42. Already close: 10|04 21, 09|04 8, 03|10 7, 09|06 0.
  - Not measurable, kept clear round his peets and dark low fur: 07|10, 10|06, 17|10, 08|10, 10|05.
  - The front photo's joins are outside this layer.
  - `border_blend.photo_on_fine` now also returns the photo's points.
- **A warp of each photo's own pixels can't line these up.** Tested on made-up stripes in a V: the smoothest turning
  warp moved them 59 -> 63 deg where 82 was wanted. To make strands run along a join, a warp would have to squeeze
  them thinner (breaks one sharpness), move his fur pattern far, or cut it into pieces. Here the strands lean along
  the joins: 07|06 and 06|05 sides are 26-36 deg from the join's own direction.
- **Cause, best supported, not yet proven (lesson 76): each camera sees his raised fur at its own slant.**
  - Where the sides differ by over 30 deg and the cameras sit on opposite sides, each side leans toward its own
    camera's away-direction: 07|09, 09|05, 03|09 100%; 04|05 94%; 06|05 and 07|06 85%; 03|04 80%. Chance is 50%.
  - By slant: 81-90% where the camera sees him at a slant, 59% where it sees him squarely.
  - Measured in each photo's own picture (square pixels, before anything is laid onto his model), the V is as big:
    06|05 69 deg, 04|05 84, 07|06 85. So the slanted pixels' smear is ruled out.
  - His fur moving between photos would not make the sides lean toward their own camera's away-direction this
    often.
  - Against it: how far each side leans does not grow with the slant (rank correlation 0.005); only which way it
    leans follows the camera. Other causes stay open.
- **Stuck (rule 5).** Within a flat coat made from each photo's own pixels, only moved, these joins can't be lined
  up. Two ways forward, for the owner:
  - (1) Turn small pieces of each photo's own fur in place near the joins, fitted together along cuts where they
    show least: a trial on 04|05. It rearranges his detail (rule 4), so it needs the owner's OK.
  - (2) Bring his strand coat forward, so his grain comes from his raised fur seen from each camera, not from two
    slanted views laid flat.
- **Sheet:** `docs/images/review/2026-12-26_step4_grain_measured.png`.

## 2026-12-26: step 4, his grain turned to meet at 04|05 (trial; not applied)

- **Asked** (owner): "I would say trial piece turning, combined with a new technique that directly goes pixel by
  pixel, at his resolution, changing pixels' tint and orientation to go with the grain directly. It may take longer
  but it would be worth it for a consistent bnuy fur grain". Recorded in DECISIONS ("One definition means one
  sharpness; no seams").
- Photos used as references of him: 04 and 05 (his back), read exactly as his model has them, and their own pixels.
  No expressions, no other rabbit's photo. check.py does not exist, so nothing is called a match. First pass, not yet
  verified by the owner.
- **Built:** `tools/grain_turn.py` (tests `tests/test_grain_turn.py`), the pilot at 04|05, a trial layer in
  `.cache/grain_turn/`, report `data/scene/overlay/grain_turn.json`. Within 5 mm either side of the join:
  1. Each side's grain is measured in a true mm chart on his surface. Both sides turn to meet at the direction between
     them: half each at the join, less further out, none at 5 mm, fading to none within 1 mm of kept cells or a third
     photo. Median turn at the join 32.7 deg.
  2. His own photo's fur is cut into lock-shaped pieces, 3 mm along the turned grain by 1 mm across: 1,340 pieces,
     1,332 laid. Each piece is turned whole, never bent or squeezed. Its spot on its photo is searched within 1 mm
     (median 0.35) to fit what is already laid.
  3. Pixel by pixel, a minimum cut picks which piece shows where pieces overlap. Every pixel takes ONE pixel of its
     own photo, from the photo's pixel at its turned spot, picked by the build's own rule (outermost point in the
     cell). Unturned spots give back their own pixel 98.6% (04) and 99.6% (05) of the time.
  4. Tint: each pixel's colour moved so that, over 1 mm, it is what it was at that place, and the two sides meet
     halfway at the join. Median 0.17-0.19 dE, 99th percentile about 1.5.
- **Two mistakes caught before showing** (DECISIONS lesson 78):
  - The first version let every pixel pick its source on its own. The grain gap fell 72 -> 14 deg, but at 4x his
    strands were chopped into bits (clarity 0.44 -> 0.32).
  - Then whole pieces copied from his already-placed cells. Every pixel went through a second rounding: turned and
    back, that reads 4-8% narrower strands.
  - Both fixed as above.
- **Results:**
  - Grain gap at the join (weighted median) 72.5 -> 6.1 deg. Over 20 deg: 89% -> 27% of the join.
  - Turn made against turn asked: 27.6/29.7, 21.1/23.6, 12.9/15.0, 6.3/6.5 deg at 0-1, 1-2, 2-3, 3-4 mm; the asked
    way 96-98%.
  - One sharpness: strand width on a square 0.04 mm grid, away from piece edges, 0.132 -> 0.130 mm (04) and
    0.131 -> 0.127 mm (05). The same measure reads made-up stripes of one fixed width 0.226-0.251 mm by direction
    alone (+-5%), so the change is within what it can see. Over the whole band -4.5%, most likely the piece edges.
  - Strand clarity on the turned fur 0.46 -> 0.42 (04), 0.44 -> 0.40 (05). At 4x a few piece edges show as small
    straight-edged lighter patches (middle of the join).
  - Colour: 97-98% of pixels within 3 levels of their photo pixel, largest 8 (the tint). The colour step across the
    join was 1.16 dE and is 1.22 dE: it already met.
  - At his pixel size (1:1) the crease down his back softens, most in the lower half, where the V becomes a fan like
    fur at a parting. A faint line stays near the cream tuft at the top. Beyond 5 mm his grain is as before.
- **Safe:** 116,231 cells changed, all inside the band. Front photo 0 cells, ears and peets 0, kept cells 0. own, r,
  keep and pixel_mm are untouched (shape, holes and size unchanged). All 135,069 turned cells copy a cell of their own
  photo, never two photos.
- **Sheet:** `docs/images/review/2026-12-26_step4_grain_turn_trial.png`.
- **Next:** the owner's look. If it is right: put it in the build (a hook, as one definition: each turned cell's photo
  pixel given at the source), then every other join the same way; the front photo's joins need the other photo to
  do all the turning. If not: what to change (band width, piece size, or the piece edges).

## 2026-12-26: step 4, his grain turned to meet at every join, IN HIS MODEL (edges refined first)

- **Asked** (owner): "refine the edges, make sure there is no hard cut between bnuy grains, then apply it and extend
  it". Recorded in DECISIONS ("One definition means one sharpness; no seams").
- Photos used as references of him: 03, 04, 05, 06, 07, 09 and 10, each read exactly as his model has it, only its
  own pixels. The front photo (anchor) is not touched. No expressions, no other rabbit's photo. check.py does not
  exist, so nothing is called a match. First pass, not yet verified by the owner.
- **Edges refined** (on the 04|05 pilot first, then the same code everywhere; `tools/grain_turn.py` rewritten):
  1. The tint had flattened a difference of LIGHT between 04 and 05 (tint up to 12 dE). Now only his Fullbright is
     tinted; his photo-light colour is the tinted Fullbright times the light as built there (DECISIONS lesson 79).
  2. The tint weighted edges so that the edges between pieces came out harder than his fur (mean L* step 0.968
     against 0.719 inside). Every pixel is now weighted alike: 0.705 against 0.736.
  3. Pieces reach 1 mm across each join into the other photo's side, so his fur hands over strand by strand.
  4. The cut between pieces costs more where it would run across his strands.
  5. One whole-surface way of working (every column, true mm, 3D grain): the same code does every join, round the
     top of the grid too.
  6. Pixels: for a cell with no point of its own the build copies the nearest cell that has one; the trial took the
     nearest point. Fixed (lesson 80): unturned spots give back their own pixel 99.8% (03), 98.3% (07), 92.6% (09),
     97.9% (10), 99.5% (04), 99.3% (06), 99.8% (05); the misses checked are exact ties (99.9%).
- **Extended** to every join with free cells (trial first, `python tools/grain_turn.py`, 8 min, 6 GB):
  - 11 joins trialled. 03|10 (his lower right, by his belly) measured worse on its only 84 free join cells (gap
    9.8 -> 13.7 deg, 10's strand clarity 0.49 -> 0.28) with no visible gain at 4x: **left as built** (rule 5;
    `LEFT_AS_BUILT` in the tool, with the reason).
  - The 10 joins turned: 06|09, 03|04, 05|06, 06|07, 04|05, 05|09, 07|09, 03|09, 04|09, 04|10.
- **Results** (`data/scene/overlay/grain_turn.json`; per join: grain gap at the join, weighted median; then the
  brightness step across the cut between the two photos against the step between neighbours inside his fur within
  1 mm, as built -> after):
  - 06|09 12 -> 7 deg, 6.9x -> 1.6x; 03|04 77 -> 7, 4.3x -> 1.2x; 05|06 58 -> 11, 4.6x -> 1.2x;
    06|07 75 -> 9, 4.8x -> 1.4x; 04|05 72 -> 13, 4.0x -> 1.2x; 05|09 67 -> 7, 7.8x -> 1.1x;
    07|09 34 -> 9, 5.6x -> 0.9x; 03|09 26 -> 7, 4.2x -> 0.7x; 04|09 9 -> 7, 7.2x -> 0.8x; 04|10 23 -> 2, 10.0x -> 2.5x.
  - Rerunning with tiny differences (the window one row-range wider) moves a single join's gap by about 2-3 deg
    (04|05 read 10.8 one run, 13.4 the next).
  - Edges by kind (mean L* step, after / the same cells as built): inside a piece 0.46 / 0.44; between two pieces
    0.52 / 0.51; between the photos 0.61 / 0.98; at the band's edge 0.61 / 0.58.
  - Tint (Fullbright): median 0.42 dE, 99th percentile 3.4, largest 13.8 (a few small spots at the joins where the
    two sides meet halfway).
  - Strand clarity on the turned fur, before -> after: 03 0.46 -> 0.42, 04 0.47 -> 0.42, 05 0.38 -> 0.35,
    06 0.37 -> 0.33, 07 0.37 -> 0.36, 09 0.53 -> 0.50, 10 0.50 -> 0.45.
  - At 4x: the V-shaped partings at 04|05, 03|04, 05|06, 06|07 become fans; 05|09, 07|09, 03|09 softer.
- **Pinned (not fixed here):**
  - The belly joins 03|10 and 04|10 lie mostly in cells kept as identity: parts of his shaded lower sides are darker
    than L* 55 even in Fullbright (the line set for his marks and grey peet). So a line between 03/04's sharp shaded
    fur and 10's soft belly fur stays there. Identity or shadow is the owner's call.
  - 04|09: a faint step where the hand-over still follows the build's stepped line (the sides' grain already agreed,
    so no piece crossed). The brightness step across it is 0.85x his fur's; what shows is texture (09 softer).
  - The grid's top pole shows flat wedges (in 06|09's crops), the same before and after: older.
- **In his model:** `python tools/grain_turn.py --apply` (the owner's words recorded in the report), then
  `python tools/seam_optimizer.py --reuse-a`: the build turns his grain right after his fine layer is made (after
  the ears and peets are restored), so every rebuild keeps it. `fine_surface.build` now also keeps, per fine cell,
  the photo pixel it was given (`pix`), so the build's turn reads pixels exactly as placed.
- **Checked after the rebuild** (against the copy kept in `.cache/before_grain_turn/`):
  - Front photo: master check 637,497 of 637,497 identical in both colourings (photo colours, and the Fullbright
    relit by the front photo's own light); 0 front cells changed.
  - Ears and peets: 0 of 1,106,304 fine cells changed. Kept cells 0. Nothing changed outside the turned cells.
  - own, r, keep, pixel_mm identical (his shape, holes and pixel size unchanged); the build grid (optimized.npz)
    identical.
  - 1,252,035 fine cells recoloured; the colours built are bit-for-bit the trial's, so the sheet shows his model.
- **Sheet:** `docs/images/review/2026-12-26_step4_grain_turned_every_join_1.png` and `_2.png`.
- **Next:** the owner's look at the sheet. Then the owner's call on the shaded lower sides (identity or shadow), which
  decides whether the belly joins can be turned. Then step 5 (holes step two), each area with the owner's OK.
