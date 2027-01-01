---
name: blender-creature-rigging
description: Rig and animate animals in Blender. Use for fins, tentacles, tails, wings and extra legs, swim, walk and flight cycles, shared rigs for many species, and to find a fin that detaches from the body or never moves.
license: MIT
metadata:
  author: blender-agent-skills-creature-edition
  version: "1.0.0"
---

# Rig and animate animals

Start only after the look of LOD0 is signed off. People use `blender-character-rigging`.

## Skeleton

- Look for a shared rig first. Species with the same body plan can share one skeleton and one set of clips. Each keeps its own mesh and weights. Add bones to the shared rig rather than forking it, then recheck every species that uses it.
- Nothing to share yet? For a four-legged mammal or a bird, `rigify_build` from `blender-character-rigging` can start from its `basic_quadruped`, `wolf`, `cat`, `horse` or `bird` skeleton and hand over a clean game skeleton. Fish, squid, crabs and insects are quicker with a small skeleton of their own.
- One `root` at the origin that deforms nothing, then the body chain. Use `_L` and `_R` names with mirrored rolls. Names are part of the contract with the clips: do not rename bones after clips exist.
- Put joints where the animal has them. Give every part that should move on its own a bone: each fin, jaw, siphon, arm, ear, tail. A part without a bone stays still in every clip, and no mesh check will notice.
- Parent a part's bone to the body bone **under its root**, not to a neighbour that happens to be near its tip. A fin hanging on the wrong spine bone swings off the back in a hard turn.
- Bone counts follow screen size and crowd size. A school of fish needs few. A hero squid can use a chain per arm.

## Weights

Root vertices of a separate part take the **same weights as the skin beneath them**. Blend to the part's own bone over the first part of its length. This one rule prevents most gaps. A fin that turns on its bone may have a rigid outer part, but its root follows the body.

Normalize, keep four influences or fewer, and mirror. `bind_mesh` and `rig_check` from `blender-character-rigging` work on any skeleton.

## Clips

Gaits, swimming and flight with starting values: [motion reference](references/motion.md).

- Look at real footage and count frames per cycle before keying. Small animals move faster than intuition suggests.
- Motion travels: a wave runs along body, arms and fins, each joint a little later than the one before. Offset the phase along the chain. Joints that all peak on one frame look mechanical.
- Key the last frame of a cycle equal to the first and match the speed through the seam. Keep the root still unless the engine wants root motion.
- Give fins, ears and eyes small motion of their own in the idle clip. Nothing alive is fully still.

## Check every clip

```bash
python skills/blender-core/scripts/run_in_blender.py --blend fish.blend --tool part_check --require-pass -- --armature fish_rig --meshes cr_fish_LOD0
```

`part_check` takes the largest connected shell as the body and every other shell as a part, then plays every clip that fits the rig.

| Result | Meaning | Repair |
|---|---|---|
| `stands N mm off the skin in CLIP frame F` | The root leaves the body. Open that frame and look | Give root vertices the weights of the skin below, or sink the root deeper. Check the parent of the part's bone |
| `does not touch the body at rest` | A shell floating beside the body | Move it, or ignore it if it belongs there, such as a prop |
| `never moves against the body in any clip` | No bone, no weights or no keys | Add what is missing. Eyes are skipped by default. Use `--ignore-still` for others |

`gap_mm` is the worst gap, `worst` its clip and frame, `moves` the part's own motion as a fraction of its size. Parts modelled as one skin with the body are not listed: judge those with `stress_poses` and by eye. Use `--step 2` while fixing and every frame at the end. If the root has rounded corners and a leading edge is counted as root, raise or lower `--corner`.

Afterwards run `creature_gate` once from `blender-creature-pipeline`, and render close-ups of the worst frames it reports, even when they pass.

## Export

One skeleton, baked clips, no leaf bones. For Unity use a Generic rig for animals, never Humanoid. Formats and checks: `blender-export-pipelines`.
