"""Genesis CPU rigid-MPM example. --pilot runs only the first 0.375 s."""

from pathlib import Path
import sys, json, resource
import numpy as np
import torch
import genesis as gs

root = Path(__file__).resolve().parent
pilot = "--pilot" in sys.argv
assert torch.version.cuda is None
gs.init(backend=gs.cpu, logging_level="warning", seed=7)
print("Genesis CPU initialized", flush=True)
dt = 1 / 240
radius = 0.040
side = 0.18
scene = gs.Scene(
    sim_options=gs.options.SimOptions(dt=dt, substeps=12),
    mpm_options=gs.options.MPMOptions(
        grid_density=50,
        particle_size=0.015,
        lower_bound=(-0.22, -0.22, -0.10),
        upper_bound=(0.22, 0.22, 0.42),
    ),
    coupler_options=gs.options.LegacyCouplerOptions(rigid_mpm=True),
    show_viewer=False,
)
scene.add_entity(gs.morphs.Plane())
ball = scene.add_entity(
    gs.morphs.Sphere(pos=(0, 0, 0.345), radius=radius),
    material=gs.materials.Rigid(
        rho=7800,
        needs_coup=True,
        coup_friction=0.22,
        coup_softness=0.0075,
        sdf_cell_size=0.004,
        sdf_min_res=24,
        sdf_max_res=48,
    ),
)
jelly = scene.add_entity(
    gs.morphs.Box(pos=(0, 0, 0.092), size=(side,) * 3),
    material=gs.materials.MPM.Elastic(E=24000, nu=0.32, rho=1000, sampler="regular"),
)
print("Building small scene", flush=True)
scene.build()
assert scene.sim.coupler.legacy_coupler_config.has_rigid_mpm
assert ball.get_pos().device.type == "cpu"


def arr(t):
    return t.detach().cpu().numpy().copy()


print("Coupled", ball.get_mass(), jelly.get_particles_pos().shape, flush=True)


def record(n):
    pos = []
    quat = []
    xyz = []
    vel = []
    for i in range(n + 1):
        if i:
            scene.step()
        if i % 10:
            continue
        pos.append(arr(ball.get_pos()).reshape(3))
        quat.append(arr(ball.get_quat()).reshape(4))
        vel.append(arr(ball.get_vel()).reshape(3))
        pts = arr(jelly.get_particles_pos()).reshape(-1, 3)
        xyz.append(pts)
        assert np.isfinite(pts).all() and np.isfinite(pos[-1]).all()
        if i % 30 == 0:
            print(i, "z", pos[-1][2], "vz", vel[-1][2], "range", pts.min(0), pts.max(0), flush=True)
    return tuple(map(np.stack, (pos, quat, xyz, vel)))


steps = 90 if pilot else 360
p, q, x, v = record(steps)
name = "pilot" if pilot else "impact"
np.savez_compressed(
    root / (name + ".npz"),
    position=p,
    quaternion_wxyz=q,
    particles=x,
    velocity=v,
    seconds=np.arange(len(p)) / 24,
    radius=radius,
)
print("max RSS MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, flush=True)
if not pilot:
    scene.reset()
    ball.set_pos((0.65, 0, 0.345))
    cp, cq, cx, cv = record(90)
    assert np.allclose(cx[0], x[0], atol=1e-6)
    dz = p[: len(cp), 2] - cp[:, 2]
    top = x[0, :, 2] > x[0, :, 2].max() - 0.002
    center = top & (np.linalg.norm(x[0, :, :2], axis=1) < 0.036)
    depth = (cx[:, center, 2] - x[: len(cp), center, 2]).mean(1)
    np.savez_compressed(
        root / "control.npz", position=cp, particles=cx, seconds=np.arange(len(cp)) / 24
    )
    results = dict(
        cpu=True,
        rigid_mpm=True,
        particles=x.shape[1],
        frames=len(p),
        fps=24,
        mass_kg=float(torch.as_tensor(ball.get_mass()).reshape(-1)[0]),
        min_ball_z_m=float(p[:, 2].min()),
        control_z_m=cp[:, 2].tolist(),
        delta_z_m=dz.tolist(),
        center_top_depression_m=depth.tolist(),
        peak_depression_m=float(depth.max()),
        peak_frame=int(depth.argmax() + 1),
        peak_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
    )
    print(results, flush=True)
    assert dz.max() > 0.01 and depth.max() > 0.002 and np.min(p[:, 2]) > radius
    (root / "metrics.json").write_text(json.dumps(results, indent=2))
