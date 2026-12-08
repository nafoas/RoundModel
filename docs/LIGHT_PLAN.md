# Light plan: the Fullbright Bnuy (FOR OWNER REVIEW, not started)

Written 2026-12-08. Nothing here is built yet. The owner reviews this plan before work begins.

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
2. **Whether something shades it from that light:** his chin over his chest, his body over his peets, the crease
   where his peets meet his body.
3. **The soft fill from the room:** light from the ceiling and walls, from above; light bounced off the floor, from
   below. In the anchor this is the navy blanket's blue. Fill is coloured, so everything is done per colour
   channel.
4. **The camera:** exposure and white balance. These are part of each photo's light, and they replace stage A's
   white-balance gain.

Each photo's light is a handful of numbers (about 13), far too few to copy the picture:
- the main light's direction, colour and softness;
- the fill colour from above;
- the fill colour from below.

The shading in item 2 is not a number. It is computed from his 3D shape.

All the light maths is done in linear light. The photos are sRGB (checked: every photo carries an sRGB profile),
and they are converted back to sRGB only for drawing. No photo is clipped: his brightest fur is below pure white
in all ten (checked), so the light can be read everywhere.

## Steps

### L1. His shape, for light only
- **Surface directions:** from the model's surface, smoothed over about 5 mm (fur is noisy; light varies
  smoothly).
- **The shape for shading:** the current model with its holes filled smoothly. This filled shape is used only to
  work out shading, never as his shape. It is marked *inferred*.
- **Each photo's own surface:** used for its own pixels (where they sit after its placement and stage A move).

### L2. Each photo's light, fitted on his white fur only
- **Pixels used:** his white fur only. Left out:
  - his marks, eyes, nose, ear insides and peets (dark or colourful; the same identity test stage B uses);
  - anything sticking out of his outline;
  - the outer 4 px (part background);
  - anything seen more than 80 deg edge-on.
- **His fur colour:** he is white all over, so his white fur gets one true colour.
- **The fit:** robust, so stray hairs and the odd mark that got through cannot pull it.
- **Overfitting test:**
  - The light is fitted on half of his fur (2 cm patches in a checkerboard) and tested on the other half.
  - If the tested half is clearly worse than the fitted half, the light is copying noise: stop and report.
- **Cross-check, the anchor's main light:** it should come out near the earlier measurement (about 33 deg from
  straight up toward his right). If not, find out why before going on.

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
   - His marks, eyes, nose, ear insides and peets under the anchor's light are pixel-identical (part of check 3).
   - Pixel-grid views of his eyes and marks, in true colour and under the anchor's light, are shown to the owner.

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

## Owner decisions needed before starting
1. **How white is "true white"?** True colour and light can be traded against each other (whiter fur in a dimmer
   light looks the same).
   - Proposal: his white fur's true colour is the colour his best-lit fur shows in the anchor.
   - Under the anchor's light this changes nothing visible; it only sets the scale for other lights.
2. **Broad leftovers that only the master sees:** proposal: shown to the owner one by one, defaulting to the light,
   so the texture stays clean.
