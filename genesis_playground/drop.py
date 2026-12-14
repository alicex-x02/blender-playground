"""Headless CPU smoke test. Positions are measured in metres."""

import json
from pathlib import Path
import genesis as gs
import torch
from importlib.metadata import version

assert torch.version.cuda is None
gs.init(backend=gs.cpu, logging_level="warning", seed=1)
scene = gs.Scene(sim_options=gs.options.SimOptions(dt=1 / 120, substeps=2), show_viewer=False)
scene.add_entity(gs.morphs.Plane())
ball = scene.add_entity(gs.morphs.Sphere(pos=(0, 0, 0.5), radius=0.05))
scene.build()
z = []
for i in range(121):
    z.append(float(ball.get_pos().reshape(-1)[2]))
    if i < 120:
        scene.step()
result = dict(
    genesis=version("genesis-world"),
    torch=torch.__version__,
    backend=gs.backend.name,
    device=str(ball.get_pos().device),
    dt=1 / 120,
    radius=0.05,
    z=z,
)
print(result["backend"], result["device"], z[0], z[24], min(z), z[-1], flush=True)
assert (
    result["device"] == "cpu"
    and abs(z[24] - (0.5 - 4.905 * 0.2**2)) < 0.01
    and abs(z[-1] - 0.05) < 0.005
)
Path(__file__).with_name("drop.json").write_text(json.dumps(result, indent=2))
