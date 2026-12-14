"""Build the 144-frame walk from miku_chibi.blend using Blender 4.5 in background mode.

Pass -- <output-directory> to choose the destination. Existing outputs are protected.
"""
import sys
import bpy as b

from mathutils import Matrix as M, Vector as V, Euler
from math import sin, cos, pi, tau, radians
from pathlib import Path
if not b.app.background:
    raise RuntimeError("Run in Blender background mode (-b)")
args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
out = Path(args[0]).resolve() if args else Path.cwd()
out.mkdir(exist_ok=True, parents=True)
s=b.context.scene
assert len(s.objects)==145 and s.objects.get('Face')
assert not (out/'miku_walk.blend').exists()
assert not (out/'miku_walk_preview.png').exists()
s.frame_start=1;s.frame_end=144;s.render.fps=24;s.render.fps_base=1
s.use_preview_range=False;s.sync_mode='FRAME_DROP'
s.frame_set(1)
s.render.engine='BLENDER_EEVEE_NEXT'
s.render.resolution_x=s.render.resolution_y=1024
s.render.resolution_percentage=100
s.eevee.taa_render_samples=16
s.render.filepath='//walk_frames/walk_'
s.render.image_settings.file_format='PNG'
objs=list(s.objects)
O=s.objects
if b.context.mode!='OBJECT': b.ops.object.mode_set(mode='OBJECT')
b.ops.object.select_all(action='DESELECT')
A=b.data.armatures.new('Walk controls')
rig=b.data.objects.new('Miku | Walk',A)
s.collection.objects.link(rig)
b.context.view_layer.objects.active=rig
rig.select_set(True)
A.display_type='STICK'
rig.show_in_front=True
b.ops.object.mode_set(mode='EDIT')
parents={}
def bone(n,h,t,parent=None):
    q=A.edit_bones.new(n);q.head=h;q.tail=t
    if parent:q.parent=A.edit_bones[parent]
    parents[n]=parent
bone('Travel',(0,0,0),(0,-.48,0))
bone('Body',(0,0,1.19),(0,0,2.18),'Travel')
bone('Head',(0,0,2.18),(0,0,3.57),'Body')
sides=[(-1,'.R'),(1,'.L')]
for a,l in sides:
    bone('Arm'+l,(a*.424,0,2.04),(a*1.142,-.12,1.33),'Body')
    bone('Leg'+l,(a*.226,0,1.22),(a*.27,0,.7),'Travel')
    bone('Shin'+l,(a*.27,0,.7),(a*.308,0,.22),'Travel')
    bone('Foot'+l,(a*.308,0,.22),(a*.308,-.32,.09),'Travel')
    bone('Tail base'+l,(a*1.315,.31,4.02),(a*1.825,.654,2.83),'Head')
    bone('Tail mid'+l,(a*1.825,.654,2.83),(a*2.16,.987,1.54),'Tail base'+l)
    bone('Tail tip'+l,(a*2.16,.987,1.54),(a*1.52,.69,.17),'Tail mid'+l)
b.ops.object.mode_set(mode='OBJECT')
P=rig.pose.bones
rest={p.name:p.bone.matrix_local.copy() for p in P}
T=M.Translation
def rot(x=0,y=0,z=0):
    return Euler(tuple(map(radians,(x,y,z)))).to_matrix().to_4x4()
def pivot(n,R):
    p=rest[n].translation
    return T(p)@R@T(-p)
def bind(o,n):

    o.parent=rig;o.parent_type='BONE';o.parent_bone=n
    o.matrix_parent_inverse=(rest[n]@T((0,P[n].length,0))).inverted()
def smooth(u):
    t=min(1,max(0,u))
    return t*t*(3-2*t)
def skin(o,names,cut):
    gs=[o.vertex_groups.new(name=n) for n in names]
    for v in o.data.vertices:
        z=(o.matrix_world@v.co).z
        a,c=[smooth(.5+(z-h)/w) for h,w in cut]
        for g,w in zip(gs,[a,c-a,1-c]):
            if w>0:g.add([v.index],w,'REPLACE')
    m=o.modifiers.new('Follow walk','ARMATURE');m.object=rig
    o.modifiers.move(len(o.modifiers)-1,0)
for o in objs:
    c=o.users_collection[0].name[:2]
    n=o.name.split('.')[0]
    l='.L' if o.location.x>0 else '.R'
    if c in ['01','02','06']:bind(o,'Head')
    elif c=='03':
        if n in ['Band','Neon']:bind(o,'Head')
        else:skin(o,[t+l for t in ['Tail base','Tail mid','Tail tip']],[(2.83,1.26),(1.54,1.19)])
    elif c=='04' or n in ['Diamond strap','Binding']:bind(o,'Body')
    elif c=='05':
        if n in ['Boot','Thigh']:skin(o,[t+l for t in ['Leg','Shin','Foot']],[(.70,.31),(.265,.16)])
        elif n=='Sole':bind(o,'Foot'+l)
        elif n=='Boot cuff':bind(o,'Leg'+l)
        elif n=='Boot stud':skin(o,[t+l for t in ['Leg','Shin','Foot']],[(.70,.31),(.265,.16)])
        else:bind(o,'Arm'+l)
    elif o.type=='LIGHT' or (o.type=='CAMERA' and o.name!='front'):bind(o,'Travel')
def points(o):
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    return [e.matrix_world@v.co for v in e.data.vertices]
b.context.view_layer.update()
soles={l:O['Sole'+('.001' if a>0 else '')] for a,l in sides}
solepts={l:points(o) for l,o in soles.items()}
# Roll the back edge of the existing studio plane up for a clean horizon.
floor=O['Sweep']
profile=[(-100,0),(9,0)]+[(9+5*sin(j*pi/32),5-5*cos(j*pi/32)) for j in range(1,17)]+[(14,30)]
verts=[(x,y,z) for y,z in profile for x in (-100,100)]
floor.data.clear_geometry()
floor.data.from_pydata(verts,[],[(j,j+1,j+3,j+2) for j in range(0,len(verts)-2,2)])
for poly in floor.data.polygons:poly.use_smooth=True
floor.data.update()
cam=s.camera=O['front']
cam.data.type='PERSP';cam.data.lens=66;cam.data.sensor_width=36
cam.data.shift_x=cam.data.shift_y=0
cam.rotation_euler=V((0,1,-.108)).to_track_quat('-Z','Y').to_euler()
def solve(n,delta):
    parent=parents[n]
    rel=trans[parent].inverted()@delta if parent else delta
    p=P[n]
    basis=rest[n].inverted()@rel@rest[n]
    prev=p.rotation_quaternion.copy()
    p.matrix_basis=basis
    if p.rotation_quaternion.dot(prev)<0:p.rotation_quaternion.negate()
    for k in ['location','rotation_quaternion','scale']:
        p.keyframe_insert(data_path=k,frame=f,group=n)
    trans[n]=delta
def segment(n,h,t):
    q=rest[n].translation
    d=P[n].bone.tail_local-q
    u=t-h
    m=rest[n].to_3x3().to_4x4()
    return T(h)@d.rotation_difference(u).to_matrix().to_4x4()@m@M.Diagonal((1,u.length/d.length,1,1))@m.inverted()@T(-q)
stride=1.12
for f in range(1,145):
    trans={}
    u=(f-1)/24
    t=tau*u
    y=-stride*u
    travel=T((0,y,0))
    solve('Travel',travel)
    body=travel@T((.053*sin(t),0,-.034-.034*cos(2*t-.34)))@pivot('Body',rot(2+.72*sin(2*t),1.9*sin(t-.35),-3.2*cos(t)))
    solve('Body',body)
    head=body@pivot('Head',rot(-1.8+1.13*sin(2*t-.96),-1.05*sin(t-.91),2.13*cos(t-.55)))
    solve('Head',head)
    for a,l in sides:
        phase=(u+(0 if a==1 else .5))%1
        swing=max(0,2*phase-1)
        lift=sin(pi*swing)**2
        pitch=-13*sin(tau*swing)*lift
        # Fixed world foot during stance, smooth transfer during swing.
        dy=stride*(phase-.25-smooth(swing))
        foot=pivot('Foot'+l,rot(pitch))
        z=.001+.165*lift-min((foot@v).z for v in solepts[l])
        foot=travel@T((-a*(.105 if a>0 else .035),dy,z))@foot
        ankle=foot@rest['Foot'+l].translation
        hip=body@rest['Leg'+l].translation
        knee=hip.lerp(ankle,.52)
        knee.y-=.064+.159*lift+.029*sin(t)**2
        knee.x+=a*.009
        solve('Leg'+l,segment('Leg'+l,hip,knee))
        solve('Shin'+l,segment('Shin'+l,knee,ankle))
        solve('Foot'+l,foot)
        solve('Arm'+l,body@pivot('Arm'+l,rot(a*21*cos(t-.14),-a*(2.5+2.3*cos(2*t)),0)))
        base=head
        for j,n in enumerate(['Tail base','Tail mid','Tail tip']):
            w=t-.7-.55*j
            base=base@pivot(n+l,rot([3.3,1.9,1.5][j]+(1.9+j*.46)*sin(2*w+.42)+a*1.21*cos(w),2.45*sin(w)-a*(1.6+1.85*cos(2*w)),a*1.32*sin(w)))
            solve(n+l,base)
    dist=12.62-1.16*(f-1)/143
    cam.location=(0,y-dist,2.235+.108*dist)
    cam.keyframe_insert(data_path='location',frame=f)
    if (f-1)%12==0:s.timeline_markers.new(('L' if (f-1)%24==0 else 'R')+' contact',frame=f)
rig.animation_data.action.name='Light steps | 24fps'
cam.animation_data.action.name='Front dolly'
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active;v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.overlay.show_overlays=False
        v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=1;v.region_3d.view_camera_offset=(0,0)
b.ops.object.select_all(action='DESELECT')
s.frame_set(1)
print('RIG',len(P),len(s.objects),flush=True)
from bpy_extras.object_utils import world_to_camera_view
tails=[o for o in objs if o.name.startswith(('Cascade','Ribbon','Flute','Reverse fold','Inner wisp'))]
mins=[];hs=[];slips=[];bounds=[];last={};rotations=[]
for f in range(1,145):
    s.frame_set(f)
    v=[]
    for a,l in sides:
        pts=points(soles[l]);v.extend(pts)
        mins.append(min(p.z for p in pts))
        m=soles[l].matrix_world.copy()
        if (f-1+(0 if a>0 else 12))%24 in range(1,13) and l in last:
            slips.append((m.translation-last[l].translation).length)
        last[l]=m
        if f in [1,7,13,19]:print(f,l,tuple(round(k,3) for k in m.translation),round(min(p.z for p in pts),3))
    h=[p for o in tails for p in points(o)]
    hs.append(min(p.z for p in h))
    if f%3==1:
        v+=h+points(O['Bob'])+points(O['Neon'])+points(O['Neon.001'])
        for k in range(3):
            for fn in (min,max):
                p=world_to_camera_view(s,cam,fn(v,key=lambda pt:pt[k]))
                bounds.extend([p.x,p.y])
print('STATS',min(mins),max(mins),max(slips),min(hs),max(hs),min(bounds),max(bounds),flush=True)
s.frame_set(1)
if min(mins) < -0.001 or max(slips) > 0.001 or min(hs) < 0:
    raise RuntimeError("Check foot contacts and hair clearance before export")
b.ops.wm.save_as_mainfile(filepath=str(out/'miku_walk.blend'))
s.frame_set(114)
s.render.filepath=str(out/'miku_walk_preview.png')
b.ops.render.render(write_still=True)
