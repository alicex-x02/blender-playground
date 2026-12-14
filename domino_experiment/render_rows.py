"""Render one branch from its own baked cache. Use -- <temporary frames folder>."""

import bpy as b, sys
from pathlib import Path
from mathutils import Vector

s = b.context.scene
assert s.rigidbody_world.point_cache.is_baked
d = Path(sys.argv[-1]) / s.name
d.mkdir(parents=True, exist_ok=True)
target = Vector((3.28, 0, 0.41))
c = s.camera
c.location = target + Vector((1.45, -16, 9))
c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()
c.data.ortho_scale = 15.9
s.render.resolution_x = 854
s.render.resolution_y = 120
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 8
s.eevee.taa_render_samples = 5
s.render.use_persistent_data = True
s.render.use_overwrite = False
s.render.filepath = str(d / "frame_####")
s.frame_start = 1
b.ops.render.render(animation=True)
