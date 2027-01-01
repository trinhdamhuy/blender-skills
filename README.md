# Living 3D skills

Agent skills for building people and animals in Blender 5.2 and 5.3, from reference photos to a checked export. 31 skills: all 28 from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT, version 2.1.4, commit `b41afe2`), plus three for animals.

| New skill | Use for | Tool |
|---|---|---|
| [`blender-creature-pipeline`](skills/blender-creature-pipeline/SKILL.md) | Start here. Stages, sign-off gates, which skill to load when, for people and animals | `creature_gate` |
| [`blender-creature-modeling`](skills/blender-creature-modeling/SKILL.md) | Shape and skin from licensed photos: marine, land and flying animals | |
| [`blender-creature-rigging`](skills/blender-creature-rigging/SKILL.md) | Rigs, fins, limbs, swim, walk and flight clips | `part_check` |

People: `blender-character-rigging`, `blender-facial-shapekeys`, `blender-clothing`, `blender-hair-grooming`, `blender-animation`. The full list is in [`blender-core`](skills/blender-core/SKILL.md).

## Use

Copy the folders in `skills/` to `.claude/skills/` of a project, or add this repository as a Claude Code plugin marketplace.

```bash
pip install bpy==5.3.1                            # only without a Blender program
export BLENDER_EXE=$PWD/tools/blender_cli.py      # same
python3 skills/blender-core/scripts/run_in_blender.py --blend fish.blend --tool creature_gate --require-pass -- --meshes Fish --armature Rig
```

## Safety

- Every file in `skills/` was read line by line on 2027-01-01 at the commit above. No network access, hidden code, or deletion of files was found. Three tools start a program or load a Python file, by design: `run_in_blender` (Blender), `check_addon` and `batch_process` (the file you name). Give the last two only code you trust.
- The installers, npm command line, other agents' plugins, CI, tests, examples and demo media of the original were **removed, not reviewed**. Earlier commits in the Git history still hold them.
- `python3 -I tools/check_repo.py` fails on new risky code, hidden characters or unexpected files. It is a tripwire, not proof. Read the diff as well.

## Take an update from the original

Fetch its new version on a branch, merge, keep the removed folders removed, read the diff of `skills/` and `shared/`, then run `python3 -I tools/check_repo.py` and `python3 tests/test_creature.py`. The 28 original skills are unchanged apart from three added rows in `blender-core/SKILL.md`, so conflicts stay rare.

## Licence

MIT. Original work © EL4CTEO and contributors, see [LICENSE](LICENSE).
