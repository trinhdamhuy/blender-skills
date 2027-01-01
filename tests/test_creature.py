#!/usr/bin/env python3
"""Tests for the creature tools and the safety scan. Needs `pip install bpy==5.3.1`, no Blender binary.

Usage: python3 tests/test_creature.py
"""
import math
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / f"skills/{s}/scripts") for s in ("blender-creature-rigging", "blender-creature-pipeline")]
sys.path.insert(0, str(ROOT / "tools"))

import bpy  # noqa: E402

import check_repo  # noqa: E402
import creature_gate  # noqa: E402
import part_check  # noqa: E402


def animal(length=0.1, lift=0.0, fin_bone="fin", fin_root_weight="body", turn=40.0, pop=False):
    """A tube body along Y with one sheet fin standing on its back, and a clip that bends and flaps."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    radius, rings, sides = length * 0.15, 24, 24
    verts, faces = [], []
    for i in range(rings + 1):
        y, r = length * (i / rings - 0.5), radius * math.sin(math.pi * (0.06 + 0.88 * i / rings))
        verts += [(r * math.sin(2 * math.pi * k / sides), y, r * math.cos(2 * math.pi * k / sides))
                  for k in range(sides)]
    for i in range(rings):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces += [tuple(range(sides))[::-1], tuple(rings * sides + k for k in range(sides))]
    body = len(verts)
    for row in range(5):  # root row sits 0.01 x length below the skin
        for col in range(7):
            y = length * 0.1 * (col / 6 - 0.5)
            skin = radius * math.sin(math.pi * (0.06 + 0.88 * (y / length + 0.5)))
            verts.append((0, y, skin - length * 0.01 + lift + length * 0.04 * row))
    for row in range(4):
        for col in range(6):
            a = body + row * 7 + col
            faces.append((a, a + 1, a + 8, a + 7))
    me = bpy.data.meshes.new("animal")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("animal", me)
    rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
    for o in (ob, rig):
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, tail, parent in (("root", (0, 0, 0), (0, 0, length * 0.1), None),
                                     ("body", (0, 0, 0), (0, length / 2, 0), "root"),
                                     ("fin", (0, 0, radius), (0, 0, radius + length * 0.16), "body")):
        b = rig.data.edit_bones.new(name)
        b.head, b.tail = head, tail
        b.parent = rig.data.edit_bones[parent] if parent else None
        b.use_deform = name != "root"
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {n: ob.vertex_groups.new(name=n) for n in ("body", "fin")}
    groups["body"].add(list(range(body)), 1, "REPLACE")
    groups[fin_root_weight].add(list(range(body, body + 7)), 1, "REPLACE")
    groups[fin_bone].add(list(range(body + 7, len(verts))), 1, "REPLACE")
    ob.modifiers.new("rig", "ARMATURE").object = rig
    for name, angle in (("body", 15.0), ("fin", turn)):
        pb = rig.pose.bones[name]
        pb.rotation_mode = "XYZ"
        for frame, k in ((1, 0), (7, 1), (13, 0), (19, -1), (25, 0.5 if pop else 0)):
            pb.rotation_euler = (math.radians(angle * k) if name == "fin" else 0, 0,
                                 math.radians(angle * k) if name == "body" else 0)
            pb.keyframe_insert("rotation_euler", frame=frame)
    rig.animation_data.action.name = "Swim"
    return ob, rig


def parts(**kw):
    animal(**kw)
    return part_check.run(armature="rig", meshes=["animal"])


class PartCheck(unittest.TestCase):
    def test_sunk_root_passes_at_any_size(self):
        for length in (0.1, 3.0):
            res = parts(length=length)
            self.assertTrue(res["pass"], res["errors"])
            fin = res["meshes"]["animal"]["parts"]["fin"]
            self.assertEqual((fin["root_verts"], res["warnings"]), (7, []))
            self.assertGreater(fin["moves"], 0.2)

    def test_root_that_turns_with_the_fin_is_caught(self):
        res = parts(fin_root_weight="fin", turn=70.0)
        self.assertFalse(res["pass"])
        self.assertEqual(res["meshes"]["animal"]["parts"]["fin"]["worst"][0], "Swim")

    def test_floating_fin_is_caught_at_rest(self):
        self.assertIn("does not touch", parts(lift=0.004)["errors"][0] + parts(lift=0.02)["errors"][0])

    def test_fin_without_its_own_bone_is_reported_as_still(self):
        res = parts(fin_bone="body")
        self.assertTrue(res["pass"])
        self.assertIn("never moves", res["warnings"][0])

    def test_scene_is_left_as_it_was(self):
        _, rig = animal()
        bpy.context.scene.frame_set(5)
        before = rig.pose.bones["fin"].matrix_basis.copy()
        part_check.run(armature="rig", meshes=["animal"])
        self.assertEqual((bpy.context.scene.frame_current, rig.animation_data.action.name), (5, "Swim"))
        self.assertEqual(before, rig.pose.bones["fin"].matrix_basis)


class Gate(unittest.TestCase):
    def gate(self, **kw):
        return creature_gate.run(meshes=["animal"], armature="rig", skip=["mesh"], **kw)

    def test_sound_animal_passes(self):
        animal()
        res = self.gate()
        self.assertTrue(res["pass"], res)
        self.assertEqual(res["not_run"], ["mesh"])
        self.assertAlmostEqual(res["eps"], 0.00005, 6)

    def test_popping_loop_fails_unless_it_is_a_one_shot(self):
        animal(pop=True)
        self.assertEqual(self.gate()["failed"], ["loops"])
        self.assertTrue(self.gate(one_shot=["Swim"])["pass"])
        with self.assertRaises(ValueError):
            self.gate(one_shot=["Swmi"])

    def test_lfs_pointer_fails(self):
        ob, _ = animal()
        with tempfile.TemporaryDirectory() as tmp:
            file = pathlib.Path(tmp) / "skin.png"
            file.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 1\n")
            mat = bpy.data.materials.new("skin")
            ob.data.materials.append(mat)
            im = bpy.data.images.new("skin", 4, 4)
            im.source, im.filepath = "FILE", str(file)
            mat.node_tree.nodes.new("ShaderNodeTexImage").image = im
            self.assertEqual(self.gate()["failed"], ["textures"])


class Repo(unittest.TestCase):
    def test_scan_sees_risky_code(self):
        import ast
        for code, name in (("import urllib.request", "urllib"), ("from os import system", "system"),
                           ("import os\nos.remove('x')", "os.remove"), ("eval('1')", "eval"),
                           ("__import__('socket')", "__import__"), ("p.unlink()", "unlink")):
            self.assertIn(name, set(check_repo.risks(ast.parse(code))))

    def test_every_tool_answers_through_the_runner(self):
        run = [sys.executable, str(ROOT / "skills/blender-core/scripts/run_in_blender.py")]
        env = {**os.environ, "BLENDER_EXE": str(ROOT / "tools/blender_cli.py")}
        for tool in ("creature_gate", "part_check", "qa_check"):
            out = subprocess.run([*run, "--tool", tool, "--", "--help"], capture_output=True, text=True, env=env)
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            self.assertIn('"options"', out.stdout)


if __name__ == "__main__":
    unittest.main()
