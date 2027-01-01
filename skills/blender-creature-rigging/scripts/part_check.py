"""Check separately modelled parts of an animal (fins, arms, tentacles, eyes, siphon) in every clip.
Finds what qa_check and rig_check cannot see: a fin base that stands off the skin or slides out of it while
the body bends, and a fin that never moves because no bone drives it.

The body is the mesh island with the largest area. Every other island is a part. On an open sheet or tube the
root is the border edge at its deepest point, followed both ways to the corners where the leading and trailing
edges begin; those edges cross the skin and may lift when a fin opens, the root may not. On a closed part the
root is its sunken end. Distances are fractions of the animal's length, so the same limits suit a 9 cm fish and
a 2 m ray.
Usage:
  blender -b f.blend -P part_check.py -- --armature RIG --meshes cr_fish_LOD0 [--actions Swim Idle]
      [--step 1] [--gap 0.0015] [--reach 0.006] [--still 0.03] [--ignore-still eye]
  MCP: import part_check; print(part_check.run(armature="RIG", meshes=["cr_fish_LOD0"]))
pass is false when a root lifts more than --gap x length off the skin, or a part has no root at all.
Parts that stay still are warnings: an eye may be still, a fin should not be.
"""
import contextlib
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(__file__))
import _bpyx as bx  # noqa: E402


@contextlib.contextmanager
def _only_armature(obs):
    """Measure the exported cage: subdivision and other modifiers would change the vertex count."""
    saved = [(m, m.show_viewport) for ob in obs for m in ob.modifiers if m.type != "ARMATURE"]
    try:
        for m, _ in saved:
            m.show_viewport = False
        yield
    finally:
        for m, shown in saved:
            m.show_viewport = shown


@contextlib.contextmanager
def keep_animation(rig):
    """Restore the rig's action, pose and the scene frame after playing other clips."""
    sc, had = bpy.context.scene, rig.animation_data is not None
    frame = sc.frame_current, sc.frame_subframe
    ad = rig.animation_data_create()
    action, slot = ad.action, ad.action_slot
    nla, mode = ad.use_nla, rig.data.pose_position
    pose = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    ad.use_nla = False
    try:
        yield ad
    finally:
        ad.action = action
        if action and slot:
            ad.action_slot = slot
        ad.use_nla, rig.data.pose_position = nla, mode
        for name, basis in pose.items():
            rig.pose.bones[name].matrix_basis = basis
        if not had:
            rig.animation_data_clear()
        sc.frame_set(frame[0], subframe=frame[1])


def play(rig, ad, action):
    """Assign a clip on a clean pose, so bones it does not key do not inherit the previous clip."""
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    ad.action = action
    if ad.action_slot is None:
        ad.action_slot = next(iter(ad.action_suitable_slots), None)
    if ad.action_slot is None:
        raise ValueError(f"{action.name}: no slot fits {rig.name}")


def clips(rig, names=None):
    """Named clips, or every action whose bone curves fit this rig."""
    if names:
        missing = [n for n in names if n not in bpy.data.actions]
        if missing:
            raise ValueError(f"actions not found: {missing}")
        return [bpy.data.actions[n] for n in names]
    found = []
    for act in bpy.data.actions:
        bones = {fc.data_path.split('"')[1] for layer in act.layers for strip in layer.strips
                 for cb in strip.channelbags for fc in cb.fcurves if fc.data_path.startswith('pose.bones["')}
        if bones and len(bones & set(rig.pose.bones.keys())) >= 0.5 * len(bones):
            found.append(act)
    return sorted(found, key=lambda a: a.name)


def _coords(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
    finally:
        ev.to_mesh_clear()
    m = np.array(ob.matrix_world)
    return co.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]


def _islands(me):
    parent = list(range(len(me.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[a] = b
    return np.array([find(i) for i in range(len(parent))])


def _rigid(src, dst):
    """Rotation and translation that best carry src onto dst (Kabsch)."""
    a, b = src.mean(0), dst.mean(0)
    u, _, vt = np.linalg.svd((src - a).T @ (dst - b))
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag([1, 1, d]) @ u.T
    return r, b - r @ a


class _Body:
    def __init__(self, verts, faces):
        self.faces, self.verts = faces, verts

    def depth(self, co, points):
        """Signed distance to the skin: positive inside the body, negative outside."""
        tree = BVHTree.FromPolygons([Vector(co[i]) for i in self.verts], self.faces)
        out = np.empty(len(points))
        for k, p in enumerate(points):
            hit, normal, _, dist = tree.find_nearest(Vector(p))
            out[k] = dist if (Vector(p) - hit).dot(normal) < 0 else -dist
        return out


def _label(ob, members):
    weight = {}
    for i in members:
        for g in ob.data.vertices[i].groups:
            weight[g.group] = weight.get(g.group, 0) + g.weight
    return ob.vertex_groups[max(weight, key=weight.get)].name if weight else "no weights"


def _turn(a, b, c):
    """Angle in degrees by which a border line changes direction at b."""
    u, v = b - a, c - b
    n = np.linalg.norm(u) * np.linalg.norm(v)
    return float(np.degrees(np.arccos(np.clip(u @ v / n, -1, 1)))) if n else 0.0


def _open_root(rest, border, depth, start, reach, corner):
    """Border vertices from the deepest one out to the first corner on each side."""
    root = {start}
    sides = border[start][:2]
    if len(sides) == 2 and _turn(rest[sides[0]], rest[start], rest[sides[1]]) >= corner:
        sides = [max(sides, key=depth.get)]  # the deepest vertex is itself a corner: the root is the deeper side
    for side in sides:
        prev, cur, last, line = start, side, 0.0, []
        while cur not in root and cur not in line and depth[cur] > -reach:
            line.append(cur)
            ahead = [j for j in border[cur] if j != prev]
            if not ahead:
                break
            turn = _turn(rest[prev], rest[cur], rest[ahead[0]])
            if turn + last >= corner:  # a rounded corner spreads over two vertices: end on the sharper one
                if last > turn and len(line) > 1:
                    line.pop()
                break
            prev, cur, last = cur, ahead[0], turn
        root.update(line)
    return sorted(root)


def _parts(ob, rest, reach, min_size, corner):
    me = ob.data
    root = _islands(me)
    area = {}
    for p in me.polygons:
        area[root[p.vertices[0]]] = area.get(root[p.vertices[0]], 0.0) + p.area
    if not area:
        raise ValueError(f"{ob.name}: mesh has no faces")
    main = max(area, key=area.get)
    verts = np.flatnonzero(root == main)
    index = {int(v): k for k, v in enumerate(verts)}
    body = _Body(verts, [[index[v] for v in p.vertices] for p in me.polygons if root[p.vertices[0]] == main])
    use, border = {}, {}
    for p in me.polygons:
        for key in p.edge_keys:
            use[key] = use.get(key, 0) + 1
    for (a, b), n in use.items():
        if n == 1:
            border.setdefault(a, []).append(b)
            border.setdefault(b, []).append(a)
    parts, skipped = [], 0
    for isl in area:
        if isl == main:
            continue
        members = np.flatnonzero(root == isl)
        size = float(np.linalg.norm(np.ptp(rest[members], axis=0)))
        if size < min_size:
            skipped += 1
            continue
        pool = [int(i) for i in members if int(i) in border] or [int(i) for i in members]
        depth = dict(zip(pool, body.depth(rest, rest[pool])))
        start = max(depth, key=depth.get)
        if depth[start] <= -reach:
            anchor = []
        elif start in border:
            anchor = _open_root(rest, border, depth, start, reach, corner)
        else:
            anchor = [i for i in pool if depth[i] >= 0.5 * depth[start]] if depth[start] > 0 else [start]
        patch = []
        if anchor:
            d = np.linalg.norm(rest[verts] - rest[anchor].mean(0), axis=1)
            patch = verts[np.argsort(d)[:16]]
        parts.append({"name": _label(ob, members), "members": members, "anchor": np.array(anchor, int),
                      "patch": patch, "size": size, "gap": 0.0, "where": ["rest", 0], "move": 0.0})
    names = [p["name"] for p in parts]
    for k, p in enumerate(parts):  # two islands can share their main bone
        if names.count(p["name"]) > 1:
            p["name"] += f"#{names[:k + 1].count(p['name'])}"
    return body, parts, skipped


def _measure(body, parts, rest, co, where, motion):
    for p in parts:
        if not len(p["anchor"]):
            continue
        gap = float(max(0.0, -body.depth(co, co[p["anchor"]]).min()))
        if gap > p["gap"]:
            p["gap"], p["where"] = gap, where
        if motion:
            r, t = _rigid(rest[p["patch"]], co[p["patch"]])
            carried = rest[p["members"]] @ r.T + t
            p["move"] = max(p["move"], float(np.linalg.norm(co[p["members"]] - carried, axis=1).max()) / p["size"])


def run(armature=None, meshes=None, actions=None, step=1, gap=0.0015, reach=0.006, still=0.03, min_size=0.03,
        corner=30.0, ignore_still="eye", **_):
    bx.object_mode()
    rig = bx.resolve_object(armature)
    obs = bx.objects(meshes) if meshes else [
        o for o in bpy.data.objects if o.type == "MESH" and any(
            m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
    if rig.type != "ARMATURE" or not obs or any(o.type != "MESH" for o in obs):
        raise ValueError("give an armature and the meshes skinned to it")
    if step < 1 or min(gap, reach, still, min_size) < 0:
        raise ValueError("--step must be at least 1 and the limits must not be negative")
    todo = clips(rig, actions)
    sc = bpy.context.scene
    errors, warnings, report = [], [], {}
    if not todo:
        warnings.append("no clip fits this rig: only the rest pose was measured")
    with bx.revealed(obs), _only_armature(obs), keep_animation(rig) as ad:
        rig.data.pose_position = "REST"
        bpy.context.view_layer.update()
        state = {}
        for ob in obs:
            rest = _coords(ob)
            length = float(np.ptp(rest, axis=0).max())
            body, parts, skipped = _parts(ob, rest, reach * length, min_size * length, corner)
            _measure(body, parts, rest, rest, ["rest", 0], False)
            state[ob] = rest, length, body, parts, skipped
        rig.data.pose_position = "POSE"
        for act in todo:
            play(rig, ad, act)
            first, last = (int(round(v)) for v in act.frame_range)
            for f in dict.fromkeys([*range(first, last + 1, step), last]):
                sc.frame_set(f)
                for ob, (rest, _length, body, parts, _skipped) in state.items():
                    _measure(body, parts, rest, _coords(ob), [act.name, f], True)
    for ob, (_rest, length, _body, parts, skipped) in state.items():
        rows = {}
        for p in parts:
            rows[p["name"]] = {"gap_mm": round(p["gap"] * 1000, 3), "worst": p["where"],
                               "moves": round(p["move"], 3), "root_verts": len(p["anchor"])}
            if not len(p["anchor"]):
                errors.append(f"{ob.name}: {p['name']} does not touch the body at rest")
            elif p["gap"] > gap * length:
                errors.append(f"{ob.name}: base of {p['name']} stands {p['gap'] * 1000:.2f} mm off the skin "
                              f"in {p['where'][0]} frame {p['where'][1]}")
            elif todo and p["move"] < still and not any(w in p["name"] for w in (ignore_still or "").split(",") if w):
                warnings.append(f"{ob.name}: {p['name']} never moves against the body in any clip")
        report[ob.name] = {"length_m": round(length, 4), "gap_limit_mm": round(gap * length * 1000, 3),
                           "parts": rows, "small_parts_skipped": skipped}
    return {"ok": True, "pass": not errors, "errors": errors, "warnings": warnings,
            "clips": [a.name for a in todo], "meshes": report}


if __name__ == "__main__":
    p = bx.parser(__doc__)
    p.add_argument("--armature", required=True)
    p.add_argument("--meshes", nargs="+", default=None, help="default: every mesh skinned to the armature")
    p.add_argument("--actions", nargs="+", default=None, help="default: every clip that fits the rig")
    p.add_argument("--step", type=int, default=1, help="sample every Nth frame, always with the last")
    p.add_argument("--gap", type=float, default=0.0015, help="largest gap under a root, as a fraction of body length")
    p.add_argument("--reach", type=float, default=0.006, help="a part further than this from the skin at rest is not attached")
    p.add_argument("--still", type=float, default=0.03, help="motion below this fraction of the part's size is still")
    p.add_argument("--min-size", type=float, default=0.03, help="skip parts smaller than this fraction of the length")
    p.add_argument("--corner", type=float, default=30.0, help="degrees of turn that end the root on an open edge")
    p.add_argument("--ignore-still", default="eye", help="comma-separated words: parts that may stay still")
    bx.cli(run, p)
