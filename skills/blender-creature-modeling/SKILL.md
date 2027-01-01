---
name: blender-creature-modeling
description: Model and paint a realistic animal in Blender from licensed photos. Covers fish, squid, crabs, mammals, birds, reptiles and insects, body outlines, fins, eyes, mouth, colour forms, scales and skin that react to light.
license: MIT
metadata:
  author: blender-agent-skills-creature-edition
  version: "1.0.0"
---

# Model an animal from real references

Likeness comes from proportion, then the way parts join, then colour. Detail cannot rescue a wrong outline. People and clothes have their own skills: see `blender-creature-pipeline`.

## Collect references first

1. Fix the scientific name and adult size. Check look-alike species and write down what separates them. A near relative with one different stripe is the most common mistake.
2. Collect at least three photos of **live** animals: true side, top or front, and close-ups of head and limbs or fins. Dead specimens fade and collapse. Use them for counts, never for colour.
3. Read a written description as well. It settles what a photo leaves open: a white edge can be sunlight, a blue cast can be water.
4. Use only CC0 or CC BY images, or your own, for anything that ends up in a texture. Record author, link, licence and changes in `ATTRIBUTION.md`. The iNaturalist and GBIF APIs can filter by photo licence. Check the licence on the photo itself, not the page.

## Build LOD0

1. **Outline.** Trace the side view in real meters. Get length to depth, eye position, mouth line and the start and end of each fin or limb as fractions of the length. Compare an overlay render with the photo before adding width.
2. **Body.** Loft rings along the outline, with sections taken from top and front photos. Keep loops where the body bends and around mouth, gills, shoulders and hips.
3. **Parts.** Fins, horns or arms may be separate shells. Sink each root below the skin by about 0.6% of the body length along the whole base, corners included. A root that only touches the skin shows a gap as soon as the body bends.
4. **Eyes and mouth.** Eyes sit in a socket with the lid or skin rim overlapping. The mouth has an inner wall facing the opening, so that it never shows a hole.
5. **UVs and maps.** Mirrored halves may share UVs when the project allows it. Put the resolution on the head and flanks.

Detailed proportions and parts: [marine animals](references/marine.md), [land and air animals](references/land-and-air.md).

## Paint skin that reacts to light

- Base colour holds pigment only: no highlights, shadows, water cast or sun ripples. Remove them from photo sources first.
- Put shine where the light should make it: scale relief in the normal map, wet or dry skin in roughness, iridescence as its own mask, thin fins, ears and wing membranes with translucency or a translucency mask.
- Use metallic sparingly. Silvery fish skin reads better as low roughness with an iridescence mask than as solid metal.
- Plan several natural colour forms per species from live photos: sexes, ages, regions. Vary within that range. Do not invent a colour.
- Judge under neutral light, then under the light of the game. Check front and back light for translucent parts.

Map building and baking: `blender-pbr-materials` and `blender-texture-baking`.

## Check before the preview

```bash
python skills/blender-core/scripts/run_in_blender.py --blend fish.blend --tool creature_gate --require-pass -- --meshes cr_fish_LOD0
```

Then look at side, top, front and three-quarter views beside a photo at the same angle, and at a close-up of every root. Show the owner the picture as soon as it is rendered. Start on rigging, LODs or the next species only after sign-off.
