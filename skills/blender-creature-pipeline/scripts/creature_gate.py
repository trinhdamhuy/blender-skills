"""Run every check one animal or character needs before a preview, a sign-off or an export, in one Blender
process: textures, mesh, skeleton and weights, attached parts in every clip, and loops.

Tolerances follow the body length, because the defaults of qa_check suit human-sized assets and call a healthy
10 cm fish broken. Without --armature only the textures and the mesh are checked (an unrigged LOD0).
Usage:
  blender -b f.blend -P creature_gate.py -- --meshes cr_fish_LOD0 [--armature RIG] [--actions Swim Idle]
      [--one-shot Startle Strike] [--profile game] [--step 1] [--skip loops]
  MCP: import creature_gate; print(creature_gate.run(meshes=["cr_fish_LOD0"], armature="RIG"))
pass is true only when every stage that ran passed. Needs the sibling skills blender-asset-qa,
blender-character-rigging, blender-animation and blender-creature-rigging.
"""
import importlib
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
import _bpyx as bx  # noqa: E402

SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOME = {"qa_check": "blender-asset-qa", "rig_check": "blender-character-rigging",
        "loop_check": "blender-animation", "part_check": "blender-creature-rigging"}
STAGES = ("textures", "mesh", "rig", "parts", "loops")


def _tool(name):
    folder = os.path.join(SKILLS, HOME[name], "scripts")
    if not os.path.isfile(os.path.join(folder, name + ".py")):
        raise RuntimeError(f"{name} is missing: install the skill {HOME[name]} next to this one")
    if folder not in sys.path:
        sys.path.append(folder)
    return importlib.import_module(name)


def _textures(obs):
    """A Git LFS pointer is a small text file under an image name: Blender renders it purple."""
    errors, seen = [], set()
    for ob in obs:
        for slot in ob.material_slots:
            for node in bx.image_nodes(slot.material.node_tree if slot.material else None):
                im = node.image
                if im is None or im in seen or im.source != "FILE" or im.packed_file:
                    continue
                seen.add(im)
                path = bpy.path.abspath(im.filepath, library=im.library)
                if not os.path.isfile(path):
                    errors.append(f"{im.name}: file not found: {path}")
                    continue
                with open(path, "rb") as f:
                    if f.read(40).startswith(b"version https://git-lfs"):
                        errors.append(f"{im.name}: Git LFS pointer, not an image: run git lfs pull")
    return {"pass": not errors, "errors": errors, "warnings": [], "images": len(seen)}


def _short(result, **extra):
    return {"pass": result["pass"], "errors": result["errors"][:20], "warnings": result["warnings"][:20], **extra}


def run(meshes=None, armature=None, actions=None, one_shot=None, profile="game", step=1, skip=None, **_):
    bx.object_mode()
    if not meshes:
        raise ValueError("--meshes needs the exact names of one asset's meshes")
    obs = bx.objects(meshes)
    rig = bx.resolve_object(armature) if armature else None
    if any(o.type != "MESH" for o in obs) or (rig and rig.type != "ARMATURE"):
        raise ValueError("--meshes takes meshes and --armature an armature")
    todo = [s for s in STAGES if s not in (skip or []) and (rig or s in ("textures", "mesh"))]
    pose = rig.data.pose_position if rig else None
    stages = {}
    try:
        if rig:
            rig.data.pose_position = "REST"
            bpy.context.view_layer.update()
        corners = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
        if not corners:
            raise ValueError("the meshes are empty")
        length = max(max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3))
        eps, tol = min(0.001, length * 0.0005), min(0.002, length * 0.005)
        if "textures" in todo:
            stages["textures"] = _textures(obs)
        if "mesh" in todo:
            qa = _tool("qa_check").run(objects=[o.name for o in obs], profile=profile, eps=eps, tol=tol)
            stages["mesh"] = _short(qa)
    finally:
        if rig:
            rig.data.pose_position = pose
    if "rig" in todo:
        res = _tool("rig_check").run(armature=rig.name, meshes=[o.name for o in obs], profile="game")
        stages["rig"] = _short(res, bones=res["bones"])
    if "parts" in todo or "loops" in todo:
        part_check = _tool("part_check")
        names = [a.name for a in part_check.clips(rig, actions)]
        unknown = set(one_shot or []) - set(names)
        if unknown:
            raise ValueError(f"--one-shot names clips that were not checked: {sorted(unknown)}")
    if "parts" in todo:
        res = part_check.run(armature=rig.name, meshes=[o.name for o in obs], actions=names, step=step)
        stages["parts"] = _short(res, clips=len(names))
    if "loops" in todo:
        loop_check, errors, warnings = _tool("loop_check"), [], []
        for name in names:
            if name in (one_shot or []):
                continue
            with part_check.keep_animation(rig) as ad:
                part_check.play(rig, ad, bpy.data.actions[name])
                res = loop_check.run(object=rig.name, action=name, tol_m=min(0.001, length * 0.005))
            if res["pops"]:
                errors.append(f"{name}: last frame differs from the first: {res['pops'][:3]}")
            if res["hitches"]:
                warnings.append(f"{name}: speed changes across the seam: {res['hitches'][:3]}")
        stages["loops"] = {"pass": not errors, "errors": errors, "warnings": warnings}
    failed = [s for s, r in stages.items() if not r["pass"]]
    return {"ok": True, "pass": bool(stages) and not failed, "failed": failed, "length_m": round(length, 4),
            "eps": eps, "tol": tol, "stages": stages, "not_run": [s for s in STAGES if s not in stages]}


if __name__ == "__main__":
    p = bx.parser(__doc__)
    p.add_argument("--meshes", nargs="+", required=True, help="exact mesh names of one asset at one LOD")
    p.add_argument("--armature", default=None, help="leave out for an unrigged mesh")
    p.add_argument("--actions", nargs="+", default=None, help="default: every clip that fits the rig")
    p.add_argument("--one-shot", nargs="+", default=None, help="clips that are not meant to loop")
    p.add_argument("--profile", default="game", choices=["game", "render", "print", "roblox"])
    p.add_argument("--step", type=int, default=1, help="sample every Nth frame for the attached parts")
    p.add_argument("--skip", nargs="+", default=None, choices=STAGES)
    bx.cli(run, p)
