---
name: blender-creature-pipeline
description: Plan and run the whole build of a living character in Blender, a person, fish, squid, mammal, bird, reptile or insect, from reference photos to LOD0, sign-off, rig, clips, LODs and export. Start here for any animal or character asset.
license: MIT
metadata:
  author: blender-agent-skills-creature-edition
  version: "1.0.0"
---

# People and animals, from reference to export

One pass through six stages. Each stage ends at a gate, so a mistake is found before the next stage multiplies it. The rules of the project you work in (its CLAUDE.md, art guide and the owner's decisions) win over this skill and over every other skill here.

## Choose the track

| Subject | Shape and skin | Skeleton and motion |
|---|---|---|
| Person, humanoid | `blender-sculpting`, `blender-clothing`, `blender-hair-grooming`, `blender-facial-shapekeys` | `blender-character-rigging` (Rigify), `blender-animation` (retarget) |
| Fish, squid, octopus, crab, shrimp, eel, ray | `blender-creature-modeling`, marine reference | `blender-creature-rigging`, swimming reference |
| Mammal, bird, reptile, amphibian, insect | `blender-creature-modeling`, land and air reference | `blender-creature-rigging`, walking and flying reference. Fur and feathers: `blender-hair-grooming` |

[Human track](references/human-track.md) orders the human skills. Load one specialist at a time, at the stage that needs it.

## Stages and gates

| Stage | Do | Gate before moving on |
|---|---|---|
| 1. Reference | Species, adult size, several live photos, written description, licences | Names, size and licence recorded. Colour agreed by at least three live photos |
| 2. LOD0 | Silhouette first, then parts, UVs, maps | `creature_gate` without a rig passes, and you looked at close-ups of every joint between parts |
| 3. Preview | Neutral light, side, top, front, three-quarter | **The owner signs off the look.** Nothing below starts before that |
| 4. Rig and clips | Shared rig if one exists, weights, then clips | `creature_gate` with the rig passes and every fin, limb or arm visibly moves |
| 5. LODs and export | `make_lods`, silhouettes compared at game distance, then `export_asset` | `check_export` on the written file passes |
| 6. Handoff | Docs, attribution, known leftovers | The next person can rebuild it from the script and the notes |

Where time is saved:

- Send the first neutral preview as soon as it exists. A wrong proportion costs minutes at stage 2 and days at stage 5.
- Finish one species to sign-off, then reuse its rig, clips and build script for its relatives. Make the second species by changing outlines and maps, not by starting over.
- Keep the build as a script. Rebuilding after a correction is then one command, and a review can read what changed.
- Run the one-process gate below in place of four separate Blender starts. While fixing, `--skip` the stages that already passed, then run it once in full.

## The gate

```bash
python skills/blender-core/scripts/run_in_blender.py --blend fish.blend --tool creature_gate --require-pass -- --meshes cr_fish_LOD0
python skills/blender-core/scripts/run_in_blender.py --blend fish.blend --tool creature_gate --require-pass -- --meshes cr_fish_LOD0 --armature fish_rig --one-shot Startle_Turn Peck
```

Give the meshes of one animal at one LOD. `length_m` is the largest rest-pose dimension and sets `eps` and `tol`. Compare it with the real size of the species first: a wrong scale makes every later number wrong.

| Stage in the result | Finds | Usual repair |
|---|---|---|
| `textures` | Missing files and Git LFS pointers, which render purple | `git lfs pull`, fix the path |
| `mesh` | Topology, UVs, normals, floating parts (`qa_check`) | See `blender-asset-qa`. Mirrored, overlapping UVs are fine when the project allows them |
| `rig` | Unweighted vertices, too many influences, unpaired bones (`rig_check`) | See `blender-character-rigging` |
| `parts` | A fin or limb whose root leaves the body in some clip, and parts that never move (`part_check`) | See `blender-creature-rigging` |
| `loops` | Cycles that pop at the seam (`loop_check`) | List real one-shots in `--one-shot`. Do not list a cycle to silence it |

A passing gate is not a look. It cannot judge likeness, colour, or a fin in the wrong place. Render close-ups of each joint and a few frames of each clip, and look.

## Without a Blender binary or a GPU

`pip install bpy==5.3.1`, then `export BLENDER_EXE=$PWD/tools/blender_cli.py`. Render with Cycles on the CPU, few samples. `review_shots` and EEVEE need a graphics stack.
