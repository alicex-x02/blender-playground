"""Blender 4.5.9: blender -b --factory-startup --python-exit-code 1 -P experiment.py -- build
Use a fresh folder. 'verify' reopens and checks the cached simulations.
"""

import bpy as b, sys, json, math
from mathutils import Vector as V, Quaternion as Q
from math import sin, cos, radians, degrees, acos, sqrt
from pathlib import Path

root = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index("--") + 1 :]
mode = args[0]
fps = 24
end = 216
branches = ["original", "counterfactual_remove", "counterfactual_mass"]
ids = ["Ball"] + ["D%02d" % i for i in range(1, 21)] + ["Ramp", "Floor"]
pitch = 0.53
height = 0.86
thick = 0.13
mass = 0.32


def add_rb(o, shape, m, mu, fixed=False):
    b.ops.rigidbody.object_add()
    r = o.rigid_body
    r.type = "PASSIVE" if fixed else "ACTIVE"
    r.collision_shape = shape
    r.use_margin = True
    r.collision_margin = 0.001
    r.mass = m
    r.friction = mu
    r.restitution = 0.025
    r.linear_damping = 0.045
    r.angular_damping = 0.065
    r.use_deactivation = False


def box(name, p, size):
    b.ops.mesh.primitive_cube_add(size=1, location=p)
    o = b.context.object
    o.name = name
    o.dimensions = size
    b.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


def init(kind, I):
    global s, O
    b.ops.wm.read_factory_settings(use_empty=True)
    s = b.context.scene
    s.name = kind
    O = s.objects
    s.frame_start = 1
    s.frame_end = end
    s.render.fps = fps
    s.render.engine = "BLENDER_EEVEE_NEXT"
    s.render.resolution_x = 854
    s.render.resolution_y = 480
    s.render.resolution_percentage = 100
    s.eevee.taa_render_samples = 12
    s.gravity = (0, 0, -9.81)
    floor = box("Floor", (3, 0, -0.1), (60, 60, 0.2))
    add_rb(floor, "BOX", 1, 0.68, True)
    theta = radians(16)
    L = 3.1
    lip = -0.83
    ramp = box(
        "Ramp",
        (lip - L / 2 * cos(theta) - 0.06 * sin(theta), 0, L / 2 * sin(theta) - 0.06 * cos(theta)),
        (L, 1.32, 0.12),
    )
    ramp.rotation_euler.y = theta
    add_rb(ramp, "BOX", 1, 0.6, True)
    R = 0.256
    b.ops.mesh.primitive_uv_sphere_add(
        segments=40,
        ring_count=24,
        radius=R,
        location=(
            lip - 2.68 * cos(theta) + (R + 0.002) * sin(theta),
            0,
            2.68 * sin(theta) + (R + 0.002) * cos(theta),
        ),
    )
    ball = b.context.object
    ball.name = "Ball"
    for p in ball.data.polygons:
        p.use_smooth = True
    add_rb(ball, "SPHERE", 0.62, 0.52)
    for i in range(20):
        o = box(ids[i + 1], (pitch * i, 0, height / 2 + 0.00015), (thick, 0.48, height))
        add_rb(o, "BOX", mass, 0.61)
    w = s.rigidbody_world
    w.substeps_per_frame = 16
    w.solver_iterations = 24
    w.time_scale = 1
    cache = w.point_cache
    cache.frame_start = 1
    cache.frame_end = end
    cache.use_disk_cache = False
    o = O["D10"]
    r = o.rigid_body
    if kind == branches[1]:
        for f, off in [(1, False), (I, True)]:
            r.collision_collections[0] = not off
            r.collision_collections[1] = off
            r.keyframe_insert(data_path="collision_collections", frame=f)
            for a in ["hide_render", "hide_viewport"]:
                setattr(o, a, off)
                o.keyframe_insert(data_path=a, frame=f)
    if kind == branches[2]:
        for f, m in [(1, mass), (I, 10 * mass)]:
            r.mass = m
            r.keyframe_insert(data_path="mass", frame=f)
    if o.animation_data:
        for c in o.animation_data.action.fcurves:
            for p in c.keyframe_points:
                p.interpolation = "CONSTANT"
    s.frame_set(1)
    b.context.view_layer.update()
    b.ops.ptcache.bake_all(bake=True)
    assert cache.is_baked


def sample(kind, I):
    frames = []
    for f in range(1, end + 1):
        s.frame_set(f)
        dg = b.context.evaluated_depsgraph_get()
        row = {}
        for n in ids:
            o = O[n].evaluated_get(dg)
            r = o.rigid_body
            if n == "D10" and f in (I - 1, I, I + 1):
                print(kind, f, r.mass, list(r.collision_collections[:2]), o.hide_render)
            if n == "D10" and kind == branches[1] and f >= I:
                continue
            m = o.matrix_world
            q = m.to_quaternion()
            row[n] = (
                tuple(m.translation),
                tuple(q),
                r.mass,
                r.friction,
                degrees(acos(max(-1, min(1, (q @ V((0, 0, 1))).z)))),
            )
        frames.append(row)
    return frames


def first(F, n, t):
    return next((i for i, r in enumerate(F, 1) if n in r and r[n][4] >= t), None)


def stats(F):
    print("onset", [first(F, n, 1) for n in ids[1:21]])
    print("fallen", [first(F, n, 60) for n in ids[1:21]])
    print("end", [round(F[-1][n][4]) if n in F[-1] else "-" for n in ids[1:21]])
    print(
        "ball",
        [tuple(round(x, 2) for x in F[i]["Ball"][0]) for i in [0, 20, 30, 40, 50, 80, 160, 215]],
    )


def compare(A, B):
    return [
        max((V(v[0]) - V(B[i][n][0])).length for n, v in r.items() if n in B[i])
        for i, r in enumerate(A)
    ]


def studio(kind, I):
    def mat(label, c, rough=0.38, metal=0):
        m = b.data.materials.new(label)
        m.use_nodes = True
        m.diffuse_color = (*c, 1)
        bs = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value = (*c, 1)
        bs.inputs["Roughness"].default_value = rough
        bs.inputs["Metallic"].default_value = metal
        return m

    blue = mat("Cobalt", (0.012, 0.117, 0.72), 0.28, 0.09)
    red = mat("Vermilion", (0.85, 0.016, 0.019), 0.23, 0.11)
    gray = mat("Stone", (0.44, 0.475, 0.52), 0.72)
    ink = mat("Slate", (0.032, 0.054, 0.092))
    amber = mat("Target", (0.98, 0.33, 0.012))
    mat("Porcelain", (0.9, 0.95, 1))
    for n in ids:
        o = O[n]
        o.data.materials.append({"Floor": gray, "Ramp": ink, "Ball": red}.get(n, blue))
        if n.startswith("D") or n == "Ramp":
            mod = o.modifiers.new("Soft edge", "BEVEL")
            mod.width = 0.012
            mod.segments = 3
            o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    # Solid support under the inclined surface, visual only.
    x0 = -0.83 - 3.1 * cos(radians(16))
    v = [(x, y, z) for y in (-0.60, 0.60) for x, z in [(x0, 0), (x0, 0.807), (-0.97, 0)]]
    d = b.data.meshes.new("Support")
    d.from_pydata(v, [], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    support = b.data.objects.new("Ramp base", d)
    s.collection.objects.link(support)
    d.materials.append(ink)

    def label(n, txt, x, y, size, m):
        d = b.data.curves.new(n, "FONT")
        d.body = txt
        d.size = size
        d.align_x = "CENTER"
        d.align_y = "CENTER"
        o = b.data.objects.new(n, d)
        s.collection.objects.link(o)
        o.location = (x, y, 0.003)
        d.materials.append(m)

    for j in range(20):
        x = j * pitch
        label("Index %02d" % (j + 1), "%02d" % (j + 1), x, -0.75, 0.266, ink)
        for sign in [-1, 1]:
            box(
                "Tick %02d %d" % (j + 1, sign),
                (x, sign * 0.439, 0.001),
                (0.15 if j == 9 else 0.028, 0.147, 0.002),
            ).data.materials.append(amber if j == 9 else ink)
    for y in [-0.317, 0.317]:
        box("Target stripe", (pitch * 9, y, 0.001), (0.486, 0.046, 0.002)).data.materials.append(
            amber
        )
    label("Mark", "D10", pitch * 9, 0.814, 0.322, ink)
    label("Arrow", "> > >", -1.97, -1.013, 0.32, ink)
    s.world = b.data.worlds.new("Daylight")
    s.world.use_nodes = True
    s.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.54, 0.59, 0.71, 1)
    target = V((3.25, 0, 0.35))
    for loc, energy, size in [((-1, -5, 9), 1350, 6), ((9, -2, 6), 710, 5), ((4, 5, 7), 1260, 5)]:
        b.ops.object.light_add(type="AREA", location=loc)
        o = b.context.object
        o.data.energy = energy
        o.data.size = size
        o.data.use_shadow = loc[0] != 9
        o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
    b.ops.object.camera_add(location=target + V((5, -16, 11)))
    c = s.camera = b.context.object
    c.data.type = "ORTHO"
    c.data.ortho_scale = 15.65
    c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()
    s.view_settings.look = "AgX - Medium High Contrast"
    for o in O:
        o["object_id"] = o.name
    assert len(set(o["object_id"] for o in O)) == len(O)
    s["comparison_frame"] = I
    s.timeline_markers.new("D01 tilt", frame=46)
    s.timeline_markers.new(
        ["Control | no edit", "Remove D10", "D10 mass x10"][branches.index(kind)], frame=I
    )
    s.timeline_markers.new("Original | D10 tilt", frame=89)
    s.sync_mode = "FRAME_DROP"
    for area in b.context.screen.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active
            v.overlay.show_overlays = False
            v.shading.type = "SOLID"
            v.shading.color_type = "MATERIAL"
            v.region_3d.view_perspective = "CAMERA"
            v.region_3d.view_camera_zoom = 8
    b.ops.object.select_all(action="DESELECT")
    s.frame_set(1)
    s.render.filepath = "//renders/" + kind + "_"
    assert s.rigidbody_world.point_cache.is_baked
    b.ops.wm.save_as_mainfile(filepath=str(root / (kind + ".blend")))


def run():
    if mode == "build" and any((root / (k + ".blend")).exists() for k in branches):
        raise FileExistsError("Run in an empty output directory")
    I = 0
    data = {}
    for kind in branches:
        init(kind, I)
        F = sample(kind, I)
        data[kind] = F
        stats(F)
        if kind == "original":
            I = (first(F, "D01", 5) or 30) + 25
            print("INTERVENTION", I)
        else:
            dif = compare(data["original"], F)
            print(
                "pre deltas",
                [
                    (n, round((V(data["original"][I - 1][n][0]) - V(v[0])).length, 7))
                    for n, v in F[I - 1].items()
                ][:12],
            )
            print(
                "pre",
                max(dif[: I - 1]),
                "first change",
                next((i for i, x in enumerate(dif, 1) if x > 1e-5), None),
                "max",
                max(dif),
            )
        if mode == "build":
            studio(kind, I)
    if mode == "build":
        export(data, I)


def difference(q1, q0):
    q = Q(q1) @ Q(q0).inverted()
    if q.w < 0:
        q.negate()
    q.normalize()
    axis = V((q.x, q.y, q.z))
    return axis.normalized() * 2 * math.atan2(axis.length, q.w)


def export(data, I):
    doc = dict(
        fps=fps,
        frame_count=end,
        reference_frame=I,
        units="m, s, kg, rad; tilt_deg in degrees",
        rotation="world quaternion [w,x,y,z]",
        velocity="world, backward pose difference at 24 Hz; initial velocities zero",
        object_ids=ids,
        experiments={},
    )
    for kind, F in data.items():
        iv = None if kind == "original" else I
        D = doc["experiments"][kind] = dict(intervention_frame=iv, frames=[], metrics={})
        for i, r in enumerate(F):
            objects = {}
            for n in ids:
                if n not in r:
                    objects[n] = dict(
                        object_id=n,
                        present=False,
                        position=None,
                        rotation=None,
                        linear_velocity=None,
                        angular_velocity=None,
                        mass=None,
                        friction=None,
                        tilt_deg=None,
                    )
                    continue
                p, q, m, mu, t = r[n]
                p0, q0 = F[max(i - 1, 0)][n][:2]
                objects[n] = dict(
                    object_id=n,
                    present=True,
                    position=p,
                    rotation=q,
                    linear_velocity=list((V(p) - V(p0)) * fps),
                    angular_velocity=list(difference(q, q0) * fps) if i else [0.0, 0.0, 0.0],
                    mass=m if n not in ["Ramp", "Floor"] else None,
                    friction=mu,
                    tilt_deg=t,
                )
            D["frames"].append(
                dict(frame=i + 1, timestamp=i / fps, intervention_frame=iv, objects=objects)
            )
        falls = {n: first(F, n, 60) for n in ids[1:21]}
        stop = max(f for f in falls.values() if f)
        last = max(
            row["frame"]
            for row in D["frames"]
            if any(
                o["present"]
                and (
                    V(o["linear_velocity"]).length > 0.02 or V(o["angular_velocity"]).length > 0.05
                )
                for n, o in row["objects"].items()
                if n.startswith("D")
            )
        )
        settled = last + 1 if end - last >= 12 else None
        M = D["metrics"] = dict(
            fall_frames=falls,
            fallen_count=sum(bool(x) for x in falls.values()),
            final_fallen_count=sum(n.startswith("D") and v[4] >= 60 for n, v in F[-1].items()),
            chain_end_frame=stop,
            chain_end_s=(stop - 1) / fps,
            settled_frame=settled,
            onset_frames={n: first(F, n, 1) for n in ids[1:21]},
            vs_original={},
        )
        baseline = doc["experiments"]["original"]["frames"]
        assert all(
            row["objects"] == baseline[i]["objects"] for i, row in enumerate(D["frames"][: I - 1])
        )
        for n in ids:
            ds = []
            dr = []
            dv = []
            for j, row in enumerate(D["frames"]):
                obj = row["objects"][n]
                ref = baseline[j]["objects"][n]
                if not obj["present"]:
                    continue
                ds.append((V(obj["position"]) - V(ref["position"])).length)
                dr.append(difference(obj["rotation"], ref["rotation"]).length)
                dv.append((V(obj["linear_velocity"]) - V(ref["linear_velocity"])).length)
            M["vs_original"][n] = dict(
                common_frames=len(ds),
                position_rmse_m=sqrt(sum(x * x for x in ds) / len(ds)),
                peak_position_m=max(ds),
                peak_rotation_rad=max(dr),
                velocity_rmse_m_s=sqrt(sum(x * x for x in dv) / len(dv)),
                final_position_m=ds[-1] if len(ds) == end else None,
                first_position_delta_over_1mm=next(
                    (j for j, x in enumerate(ds, 1) if x > 0.001), None
                ),
            )
        print("OK metrics", kind, stop, settled)
    (root / "trajectories.json").write_text(
        json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf8"
    )


def verify():
    global s, O
    doc = json.loads((root / "trajectories.json").read_text(encoding="utf8"))
    I = doc["reference_frame"]
    for kind in branches:
        b.ops.wm.open_mainfile(filepath=str(root / (kind + ".blend")))
        s = b.context.scene
        O = s.objects
        assert s.rigidbody_world.point_cache.is_baked
        assert all(o["object_id"] == o.name for o in O)
        F = sample(kind, I)
        rows = doc["experiments"][kind]["frames"]
        err = 0
        ang = 0
        for j, r in enumerate(F):
            for n, (p, q, m, mu, t) in r.items():
                orig = rows[j]["objects"][n]
                err = max(err, (V(p) - V(orig["position"])).length)
                ang = max(ang, difference(q, orig["rotation"]).length)
                if n.startswith("D"):
                    assert abs(orig["mass"] - m) < 1e-5
        for f in [1, I - 1, I, I + 1, 108, end, 1]:
            s.frame_set(f)
            o = O["D10"]
            off = kind == branches[1] and f >= I
            assert (
                o.hide_render == off
                and o.hide_viewport == off
                and o.rigid_body.collision_collections[0] != off
            )
            assert abs(o.rigid_body.mass - (3.2 if kind == branches[2] and f >= I else 0.32)) < 1e-5
        print("OK replay", kind, err, ang, flush=True)
        assert err < 1e-5 and ang < 1e-5


if mode in ["test", "build"]:
    run()
elif mode == "verify":
    verify()
elif mode == "still":
    s = b.context.scene
    s.frame_set(108)
    s.render.filepath = str(root / (s.name + ".png"))
    b.ops.render.render(write_still=True)
