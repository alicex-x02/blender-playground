"""Replay the recorded Genesis states in a native Genesis viewer under WSLg."""
import time
from pathlib import Path
import numpy as np
import torch
import genesis as gs

data=np.load(Path(__file__).with_name('impact.npz'))
pos,quat,xyz=[torch.from_numpy(data[k]) for k in ('position','quaternion_wxyz','particles')]
gs.init(backend=gs.cpu, logging_level='warning', seed=7)
scene=gs.Scene(
    show_viewer=True,
    viewer_options=gs.options.ViewerOptions(
        res=(720,540), camera_pos=(.47,-.76,.58), camera_lookat=(0,0,.17),
        camera_fov=30, refresh_rate=24, update_on_setters=False, run_in_thread=True),
    sim_options=gs.options.SimOptions(dt=1/240,substeps=12),
    mpm_options=gs.options.MPMOptions(grid_density=50,particle_size=.015,
        lower_bound=(-.22,-.22,-.10),upper_bound=(.22,.22,.42)))
scene.add_entity(gs.morphs.Plane())
ball=scene.add_entity(gs.morphs.Sphere(pos=(0,0,.345),radius=float(data['radius'])),
    material=gs.materials.Rigid(rho=7800,coup_friction=.22,coup_softness=.0075,
        sdf_cell_size=.004,sdf_min_res=24,sdf_max_res=48),
    surface=gs.surfaces.Default(color=(.62,.67,.74)))
gel=scene.add_entity(gs.morphs.Box(pos=(0,0,.092),size=(.18,)*3),
    material=gs.materials.MPM.Elastic(E=24000,nu=.32,rho=1000,sampler='regular'),
    surface=gs.surfaces.Default(color=(.01,.76,.69),vis_mode='particle'))
print('building',flush=True)
scene.build()
assert torch.allclose(gel.get_particles_pos().reshape(-1,3),xyz[0],atol=1e-6)
i=0
while scene.viewer.is_alive():
    t=time.monotonic()
    ball.set_pos(pos[i])
    ball.set_quat(quat[i])
    gel.set_particles_pos(xyz[i])
    scene.viewer.update(force=True)
    if i in (0,6,10,36) and not getattr(scene,'_replay_logged',False):
        print('sample',i+1,'z',ball.get_pos().flatten()[2].item(),'particle error',
              (gel.get_particles_pos().reshape(-1,3)-xyz[i]).abs().max().item(),flush=True)
        if i==36: scene._replay_logged=True
    i=(i+1)%len(pos)
    time.sleep(max(0,(.35 if i==0 else 1/18)-(time.monotonic()-t)))
