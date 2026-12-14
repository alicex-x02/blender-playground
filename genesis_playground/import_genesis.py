"""Import recorded Genesis samples. No rigid body world, drivers or external cache."""

import bpy as b, bmesh, sys, json
from pathlib import Path
from mathutils import Vector
import numpy as np

root = Path(__file__).resolve().parent
out = root / "jelly.blend"
raw = np.load(root / "impact.npz")
pos = raw["position"]
quat = raw["quaternion_wxyz"]
x = raw["particles"]
n = round(x.shape[1] ** (1 / 3))
assert n**3 == x.shape[1] and np.allclose(raw["seconds"], np.arange(len(x)) / 24)
assert all(np.all(np.diff(x[0].reshape(n, n, n, 3)[..., k], axis=k) > 0) for k in range(3))
ijk = np.indices((n, n, n)).reshape(3, -1).T
boundary = np.where(((ijk == 0) | (ijk == n - 1)).any(1))[0]
verts = x[:, boundary].copy()
# Keep the sampled top and sides. Extend the bottom by up to half a particle.
lo = ijk[boundary, 2] == 0
verts[:, lo, 2] = np.maximum(0, verts[:, lo, 2] - 0.0075)
index = {tuple(ijk[v]): i for i, v in enumerate(boundary)}
faces = []
for axis in range(3):
    for side in [0, n - 1]:
        for i in range(n - 1):
            for j in range(n - 1):
                quad = []
                for a, c in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                    u = [i + a, j + c]
                    u.insert(axis, side)
                    quad.append(index[tuple(u)])
                faces.append(quad)


def verify():
    s = b.context.scene
    assert s.rigidbody_world is None and s.frame_end == len(x) and s.render.fps == 24
    ball = s.objects["Steel"]
    gel = s.objects["Jelly"]
    sub = gel.modifiers[0]
    sub.show_viewport = False
    errs = []
    for i in range(len(x)):
        s.frame_set(i + 1)
        e = gel.evaluated_get(b.context.evaluated_depsgraph_get())
        z = np.empty(verts[i].size, dtype="f")
        e.data.vertices.foreach_get("co", z)
        errs.append(
            [
                np.abs(z.reshape(-1, 3) - verts[i]).max(),
                np.abs(np.array(ball.matrix_world.translation) - pos[i]).max(),
                np.abs(np.array(ball.matrix_world.to_quaternion()) - quat[i]).max(),
            ]
        )
    sub.show_viewport = True
    print("Maximum coordinate errors, surface / center / quaternion", np.max(errs, 0))
    assert np.max(errs) < 1e-5
    (root / "blender_check.json").write_text(
        json.dumps(
            dict(
                frames=len(x),
                vertices=len(boundary),
                surface_max_abs_m=float(np.max(errs, 0)[0]),
                ball_max_abs_m=float(np.max(errs, 0)[1]),
                quaternion_max_abs=float(np.max(errs, 0)[2]),
                rigid_body_world=False,
            ),
            indent=2,
        )
    )
    s.frame_set(1)


if "verify" in sys.argv:
    verify()
    sys.exit(0)
assert b.app.background
preview = "preview" in sys.argv
if not preview and out.exists():
    raise FileExistsError(out)
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.name = "Genesis | Elastic impact"
s.render.engine = "BLENDER_EEVEE_NEXT"
s.render.resolution_x = s.render.resolution_y = 640
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.eevee.taa_render_samples = 16
s.render.fps = 24
s.frame_start = 1
s.frame_end = len(x)
s.view_settings.look = "AgX - Medium High Contrast"
s.world = b.data.worlds.new("Studio")
s.world.use_nodes = True
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.29, 0.34, 0.41, 1)


def shader(o, name, rgb, rough, metal):
    m = b.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    p = next(a for a in m.node_tree.nodes if a.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    o.data.materials.append(m)
    return m, p


b.ops.mesh.primitive_plane_add(size=20)
floor = b.context.object
floor.name = "Floor"
shader(floor, "Warm gray", (0.295, 0.314, 0.34), 0.59, 0)
b.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=float(raw["radius"]))
ball = b.context.object
ball.name = "Steel"
for p in ball.data.polygons:
    p.use_smooth = True
shader(ball, "Polished steel", (0.58, 0.64, 0.72), 0.16, 0.97)
ball.rotation_mode = "QUATERNION"
for i in range(len(x)):
    ball.location = pos[i]
    ball.rotation_quaternion = quat[i]
    for k in ("location", "rotation_quaternion"):
        ball.keyframe_insert(data_path=k, frame=i + 1)
mesh = b.data.meshes.new("MPM boundary")
mesh.from_pydata(verts[0].tolist(), [], faces)
bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(mesh)
bm.free()
gel = b.data.objects.new("Jelly", mesh)
s.collection.objects.link(gel)
for p in mesh.polygons:
    p.use_smooth = True
m, p = shader(gel, "Mint gel", (0.004, 0.395, 0.348), 0.205, 0)
p.inputs["IOR"].default_value = 1.36
p.inputs["Coat Weight"].default_value = 0.48
p.inputs["Coat Roughness"].default_value = 0.115
p.inputs["Alpha"].default_value = 0.68
m.surface_render_method = "BLENDED"
m.use_transparency_overlap = True
m.use_transparent_shadow = False
sub = gel.modifiers.new("Surface smoothing", "SUBSURF")
sub.levels = 1
sub.render_levels = 2
gel.shape_key_add(name="Basis")
for i in range(1, len(x)):
    key = gel.shape_key_add(name=f"MPM {i + 1:03d}", from_mix=False)
    key.data.foreach_set("co", np.ascontiguousarray(verts[i]).ravel())
    for f, v in [(i, 0), (i + 1, 1), (i + 2, 0)]:
        key.value = v
        key.keyframe_insert(data_path="value", frame=f)
for act in b.data.actions:
    for fc in act.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def aim(o, z=0.145):
    o.rotation_euler = (Vector((0, 0, z)) - o.location).to_track_quat("-Z", "Y").to_euler()


for loc, energy, w, h in [
    ((-0.37, -0.36, 0.56), 7, 0.29, 0.4),
    ((0.34, -0.11, 0.47), 3, 0.075, 0.44),
    ((-0.17, 0.38, 0.49), 9, 0.43, 0.13),
]:
    b.ops.object.light_add(type="AREA", location=loc)
    o = b.context.object
    o.data.shape = "RECTANGLE"
    o.data.size = w
    o.data.size_y = h
    o.data.energy = energy
    aim(o)
b.ops.object.camera_add(location=(0.47, -0.76, 0.623))
cam = s.camera = b.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.46
aim(cam, 0.161)
s.timeline_markers.new("Drop", frame=1)
s.timeline_markers.new("Peak compression", frame=7)
s.timeline_markers.new("Rebound", frame=11)
s.render.filepath = "//frames/impact_"
b.ops.object.select_all(action="DESELECT")
for a in b.context.screen.areas:
    if a.type == "VIEW_3D":
        v = a.spaces.active
        v.overlay.show_overlays = False
        v.shading.color_type = "MATERIAL"
        v.region_3d.view_perspective = "CAMERA"
        v.region_3d.view_camera_zoom = 4
verify()
if preview:
    import tempfile

    s.frame_set(7)
    s.render.filepath = tempfile.gettempdir() + "/gel_test.png"
    b.ops.render.render(write_still=True)
else:
    b.ops.wm.save_as_mainfile(filepath=str(out))
