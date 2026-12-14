"""Blender 4.5: blender -b --factory-startup -P miku_chibi.py
Writes a new blend and four views next to this script. Use an empty output folder."""
import bpy as B, bmesh, sys
from math import *
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
preview=bool(args)
out=root/'miku_chibi.blend'
if not preview and any(f.exists() for f in [out]+[root/('miku_'+v+'.png') for v in ('front','angle','side','back')]):
    raise FileExistsError('Move previous results first')
if not B.app.background: raise RuntimeError('Run in a separate Blender background process')
B.ops.wm.read_factory_settings(use_empty=True)
s=B.context.scene
s.name='Miku | Mint Resonance'
def group(name):
    global col
    col=B.data.collections.new(name)
    s.collection.children.link(col)
def color(h):
    return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def mat(name,h,r=.42,metal=0,emit=0):
    m=B.data.materials.new(name)
    m.diffuse_color=color(h)
    m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',color(h)),('Roughness',r),('Metallic',metal),('Emission Color',color(h)),('Emission Strength',emit)]:
        p.inputs[k].default_value=v
    return m
hair=mat('Lagoon','007e8c',.4)
light=mat('Seafoam','19c4b7',.32)
deep=mat('Peacock','007685',.36)
ink=mat('Liner','231a2c')
skin=mat('Porcelain','ffdec9',.5,0,.17)
night=mat('Graphite','27283a',.54)
black=mat('Carbon','141522',.39)
trim=mat('Aqua','008b9b',.29,.16)
silver=mat('Satin','969eae',.3,.52)
rose=mat('Signal','ff245c',.34,0,.13)
white=mat('Pearl','fffafa',.38,0,.24)
gold=mat('LED','ffbf54',.32,0,.3)
def finish(o,n,m,sub=0,bev=0):
    o.name=n
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    o.data.materials.append(m)
    for f in o.data.polygons: f.use_smooth=True
    if bev:
        b=o.modifiers.new('Soft edge','BEVEL'); b.width=bev;b.segments=3
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    if sub:
        b=o.modifiers.new('Polish','SUBSURF');b.levels=b.render_levels=sub
    return o
def ball(n,m,p,r):
    B.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=p)
    o=B.context.object;o.scale=r
    return finish(o,n,m)
def box(n,m,p,r,b=.02,rot=(0,0,0)):
    B.ops.mesh.primitive_cube_add(size=2,location=p)
    o=B.context.object;o.scale=r
    B.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler=rot
    return finish(o,n,m,bev=b)
def mesh(n,m,v,f,sub=0):
    d=B.data.meshes.new(n)
    d.from_pydata(v,[],f)
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(d);bm.free()
    return finish(B.data.objects.new(n,d),n,m,sub)
def rings(n,m,rows,k=24,sub=1):
    f=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(len(rows)-1) for j in range(k)]
    f.extend([tuple(range(k)),tuple(range(len(rows)*k-k,len(rows)*k))])
    return mesh(n,m,sum(rows,[]),f,sub)
def loft(n,m,data,k=24,sub=1):
    return rings(n,m,[[(x+w*cos(t*tau/k),y+d*sin(t*tau/k),z) for t in range(k)] for x,y,z,w,d in data],k,sub)
def lock(n,m,data,sub=2,k=14):
    rows=[]
    for i,(x,y,z,w,d) in enumerate(data):
        a=V(data[max(i-1,0)][:3]);b=V(data[min(i+1,len(data)-1)][:3])
        u=(b-a).normalized();v=u.cross(V((0,1,0))).normalized();q=u.cross(v)
        rows.append([V((x,y,z))+v*(w*cos(t*tau/k))+q*(d*sin(t*tau/k)) for t in range(k)])
    return rings(n,m,rows,k,sub)
def line(n,m,pts,r):
    c=B.data.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3;c.use_fill_caps=True
    a=c.splines.new('BEZIER');a.bezier_points.add(len(pts)-1)
    for p,l in zip(a.bezier_points,pts):
        p.co=l[:3];p.handle_left_type=p.handle_right_type='AUTO';p.radius=l[3] if len(l)>3 else 1
    o=B.data.objects.new(n,c);col.objects.link(o);c.materials.append(m)
    return o
group('01 | Face')
Z=3.36
ball('Face',skin,(0,0,Z),(1.19,1,1.09))
def fy(x,z):
    return -sqrt(max(.01,1-(x/1.19)**2-((z-Z)/1.09)**2))
def trace(n,m,pts,r,dep=.025):
    return line(n,m,[(x,fy(x,z)-dep,z,a) for x,z,a in pts],r)
def decal(n,m,x,z,w,h,dep):
    rows=[]
    for a in [.001,.25,.55,.8,1]:
        row=[]
        for i in range(48):
            X=x+w*a*cos(i*tau/48);H=z+h*a*sin(i*tau/48)
            row.append((X,fy(X,H)-dep,H))
        rows.append(row)
    return mesh(n,m,sum(rows,[]),[(i*48+j,i*48+(j+1)%48,(i+1)*48+(j+1)%48,(i+1)*48+j) for i in range(4) for j in range(48)])
iris=mat('Iris','007988')
pupil=mat('Deep teal','062734',.27)
nt=iris.node_tree
coord=nt.nodes.new('ShaderNodeTexCoord')
sep=nt.nodes.new('ShaderNodeSeparateXYZ')
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=color('65efe1')
ramp.color_ramp.elements[1].color=color('111426')
ramp.color_ramp.elements.new(.48).color=color('037889')
nt.links.new(coord.outputs['Generated'],sep.inputs[0])
nt.links.new(sep.outputs[2],ramp.inputs[0])
nt.links.new(ramp.outputs[0],next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED').inputs[0])
blush=mat('Cheek','ffacaa',.55)
for a in [-1,1]:
    x=a*.465
    for name,m,w,h,d,dz,dx in [('Sclera',white,.263,.265,.008,0,0),('Rim',ink,.208,.259,.016,.005,0),('Iris',iris,.19,.24,.024,.005,0),('Pupil',pupil,.133,.18,.032,.025,0),('Gleam',white,.038,.045,.042,.101,-.092),('Spark',white,.019,.025,.042,-.129,.096)]:
        decal(name,m,x+dx,3.081+dz,w,h,d)
    trace('Iris light',light,[(x-.087,2.925,.22),(x-.022,2.884,.89),(x+.047,2.894,.16)],.018,.038)
    trace('Lash',ink,[(a*u,z,r) for u,z,r in [(.213,3.158,.12),(.313,3.303,.9),(.508,3.363,1.23),(.69,3.271,1.44),(.744,3.111,.94),(.708,2.959,.07)]],.034,.042)
    trace('Flick',ink,[(a*.65,3.305,1),(a*.743,3.309,.61),(a*.795,3.355,.01)],.03,.044)
    trace('Brow',deep,[(a*.21,3.439,.19),(a*.43,3.512,.94),(a*.657,3.485,.05)],.018)
trace('Smile',mat('Lips','bc554e'),[(-.166,2.713,.21),(0,2.674,1),(.166,2.713,.21)],.011)
ball('Nose',skin,(0,fy(0,2.959)+.027,2.959),(.037,.032,.032))
group('02 | Crown')
loft('Bob',hair,[(0,y,z,w,d) for z,y,w,d in [(2.43,.45,.39,.26),(2.59,.44,.9,.49),(2.98,.395,1.205,.72),(3.41,.31,1.34,.9),(3.85,.182,1.33,.967),(4.15,.04,1.14,.934),(4.48,.045,.77,.66),(4.60,.06,.32,.29),(4.62,.06,.04,.04)]],48,2)
for a in [-1,1]:
    lock('Temple',hair,[(a*.68,-.49,4.22,.16,.18),(a*1.001,-.48,3.95,.25,.24),(a*1.123,-.48,3.49,.225,.22),(a*1.09,-.535,3.02,.179,.15),(a*.955,-.58,2.713,.108,.09),(a*.80,-.54,2.526,.006,.004)])
lock('Sweep L',hair,[(-.08,-.28,4.53,.124,.11),(-.421,-.625,4.29,.294,.206),(-.711,-.784,3.919,.298,.219),(-.92,-.688,3.413,.199,.176),(-.928,-.604,2.988,.119,.126),(-.808,-.566,2.705,.005,.005)])
lock('Sweep R',hair,[(-.283,-.314,4.436,.074,.089),(.045,-.677,4.274,.393,.271),(.472,-.871,3.903,.362,.254),(.854,-.834,3.697,.308,.195),(.965,-.719,3.343,.217,.171),(.971,-.667,2.963,.108,.106),(.926,-.619,2.792,.005,.005)])
lock('Part',hair,[(-.029,-.26,4.488,.091,.15),(.421,-.521,4.318,.254,.227),(.813,-.67,4.041,.248,.186),(1.066,-.627,3.656,.18,.162),(1.142,-.525,3.221,.006,.005)])
lock('Forelock',hair,[(-.186,-.328,4.514,.081,.077),(-.279,-.815,4.342,.19,.145),(-.278,-1.062,4.066,.217,.164),(-.209,-1.112,3.762,.189,.134),(-.08,-1.137,3.432,.124,.098),(.071,-1.129,3.212,.063,.066),(.181,-1.086,3.068,.003,.003)])
cap=B.data.objects['Bob']
B.context.view_layer.objects.active=cap
B.ops.object.modifier_apply(modifier='Polish')
for v in cap.data.vertices:
    x,y,z=v.co
    h=min(1,max(0,(y-.38)*1.7))*min(1,max(0,(4.52-z)*3))
    u=sin(9*(z-.45*x*x+.1*cos(x*3)))
    v.co.y+=h*(.004*u-.004*(1-u)**2+.007)
    v.co.z-=max(0,2.95-z)*(.14+.042*cos(16*x))
group('03 | Twin tails')
for a in [-1,1]:
    def strand(name,m,pts):
        lock(name,m,[(a*(x-.152*min(1,max(0,3.92-z))),y+min(1,max(0,(4-z)/2.9))*.712,z,w,d) for x,y,z,w,d in pts])
    strand('Cascade',hair,[(1.03,.26,4.008,.132,.175),(1.355,.32,4.291,.169,.205),(1.58,.39,4.295,.213,.257),(1.747,.45,3.857,.238,.312),(1.927,.46,3.0,.264,.326),(2.156,.46,2.345,.36,.422),(2.362,.381,1.543,.53,.517),(2.35,.224,.953,.507,.451),(2.142,.068,.541,.348,.313),(1.80,-.047,.278,.139,.18),(1.608,-.142,.206,.004,.004)])
    strand('Ribbon',hair,[(1.454,.193,4.254,.084,.099),(1.674,.144,3.92,.1,.123),(1.832,.158,3.27,.135,.106),(2.012,.096,2.396,.173,.14),(2.204,-.107,1.761,.207,.155),(2.241,-.237,1.221,.224,.176),(2.118,-.251,.704,.177,.138),(1.797,-.229,.327,.058,.087),(1.616,-.142,.206,.001,.002)])
    strand('Inner wisp',deep,[(2.07,.427,2.85,.006,.008),(2.01,.472,2.133,.182,.228),(1.86,.461,1.617,.202,.277),(1.806,.39,1.221,.14,.16),(1.692,.279,.883,.084,.083),(1.488,.207,.702,.002,.002)])
    strand('Flute',hair,[(1.903,.32,3.54,.061,.093),(2.095,.299,2.741,.142,.16),(2.477,.144,1.953,.177,.168),(2.634,.032,1.403,.192,.21),(2.539,-.056,.839,.13,.143),(2.149,-.128,.484,.001,.002)])
    strand('Reverse fold',hair,[(1.573,.57,4.073,.07,.071),(1.814,.683,3.631,.129,.126),(1.981,.721,2.942,.165,.126),(2.137,.812,2.152,.189,.176),(2.264,.843,1.517,.208,.163),(2.177,.643,.909,.183,.114),(1.858,.225,.396,.003,.004)])
    rot=(0,a*-.38,0)
    box('Band',black,(a*1.208,.203,4.065),(.098,.389,.437),.046,rot)
    box('Neon',rose,(a*1.208,.203,4.065),(.031,.397,.445),.015,rot)
group('04 | Uniform')
def body(n,m,data):
    return loft(n,m,[(0,0,z,w,d) for z,w,d in data],32)
body('Neck',skin,[(2.07,.165,.17),(2.52,.178,.17)])
def jacket(n,m,profile):
    rows=[]
    for z,w,d,amp in profile:
        row=[]
        for i in range(64):
            t=i*tau/64
            q=abs(cos(t))
            lift=amp*(.155*max(0,1-q*2.7)+.057*q)
            row.append((w*cos(t),d*sin(t),z+lift))
        rows.append(row)
    rings(n,m,rows,64,1)
jacket('Vest',silver,[(1.205,.674,.505,1),(1.254,.653,.489,1),(1.462,.461,.352,.33),(1.64,.394,.317,0),(1.799,.459,.367,0),(1.984,.474,.353,0),(2.126,.411,.31,0),(2.199,.204,.193,0)])
jacket('Piping',trim,[(1.197,.68,.511,1),(1.21,.683,.515,1),(1.247,.665,.503,1),(1.257,.656,.495,1)])
for a in [-1,1]:
    line('Stitch',night,[(a*.076,-.471,1.361),(a*.189,-.456,1.316),(a*.299,-.435,1.29),(a*.49,-.339,1.312)],.009)
    line('Dart',night,[(a*.285,-.247,2.071),(a*.294,-.28,1.84),(a*.25,-.254,1.63),(a*.447,-.354,1.306)],.007)
for j in range(2):
    box('Tie bar',black,(0,-.531+j*.019,1.516+j*.069),(.085,.013,.021),.007)
for a in [-1,1]:
    lock('Collar',night,[(a*.15,-.135,2.205,.116,.05),(a*.228,-.226,2.113,.112,.052),(a*.189,-.344,1.934,.004,.003)])
box('Clasp',gold,(.289,-.278,1.917),(.067,.022,.033),.008)
lock('Tie',trim,[(0,-.315,2.146,.087,.044),(0,-.375,2.07,.119,.058),(0,-.39,2.013,.051,.035),(0,-.37,1.98,.061,.036),(0,-.414,1.76,.084,.041),(0,-.509,1.415,.137,.05),(0,-.539,1.382,.133,.046),(0,-.562,1.234,.001,.002)],1)
def skirt(n,m,rows):
    data=[]
    for z,r in rows:
        row=[]
        for j in range(144):
            t=j*tau/144
            q=r+(.032*cos(16*t)+.012*sin(32*t))*(1.58-z)*2
            row.append((q*cos(t),q*.774*sin(t),z+.009*cos(16*t)))
        data.append(row)
    rings(n,m,data,144,1)
skirt('Pleats',night,[(1.057,.686),(1.074,.691),(1.18,.637),(1.49,.443),(1.5,.441)])
skirt('Hem',trim,[(1.08,.695),(1.091,.696),(1.13,.671),(1.14,.666)])
for a in [-1,1]:
    group('05 | Limbs '+('L' if a==1 else 'R'))
    def limb(n,m,data):
        loft(n,m,[(a*x,y,z,w,d) for x,y,z,w,d in data])
    limb('Thigh',skin,[(.29,0,.653,.148,.15),(.247,0,1.02,.185,.188),(.209,0,1.31,.184,.18)])
    def boot(n,m,data):
        limb(n,m,[(.294-z*.05+(.84-z)*(.174 if a==1 else .038),y,z,w,d) for z,y,w,d in data])
    boot('Boot',night,[(.047,-.095,.19,.276),(.096,-.1,.213,.301),(.197,-.11,.21,.303),(.258,-.041,.178,.206),(.339,0,.143,.14),(.595,0,.178,.18),(.842,0,.192,.19),(.891,0,.183,.193)])
    boot('Sole',trim,[(.003,-.1,.195,.284),(.027,-.1,.222,.307),(.09,-.1,.219,.307),(.102,-.1,.202,.295)])
    boot('Boot cuff',trim,[(.812,0,.196,.21),(.862,0,.197,.212)])
    limb('Arm',skin,[(.326,0,2.109,.132,.117),(.47,0,2.046,.159,.152),(.58,-.01,1.876,.148,.133),(.693,-.03,1.691,.108,.114)])
    def arm(n,m,data):
        lock(n,m,[(a*( .47+t*.78),-t*.132,2.02-t*.799,w,d) for t,w,d in data],1,24)
    arm('Sleeve',black,[(.276,.173,.167),(.31,.185,.188),(.497,.142,.155),(.805,.27,.237),(.846,.256,.234)])
    arm('Cuff',trim,[(.765,.283,.265),(.791,.291,.273),(.836,.298,.278),(.845,.291,.274)])
    arm('Lining',black,[(.843,.255,.237),(.856,.259,.24),(.859,.253,.234)])
    arm('Top band',night,[(.267,.18,.176),(.332,.199,.191)])
    ball('Palm',skin,(a*1.155,-.135,1.327),(.133,.091,.081)).rotation_euler.y=a*.35
    for j in range(4):
        y=-.209+j*.047
        line('Finger',skin,[(a*1.187,y,1.311,1.24),(a*1.262,y-.007,1.283+j*.009,1),(a*(1.354-.013*(j-1)**2),y-.025,1.291+j*.015,.74)],.027)
        ball('Tip',skin,(a*(1.354-.013*(j-1)**2),y-.025,1.291+j*.015),(.021,.021,.021))
    ball('Thumb',skin,(a*1.15,-.216,1.271),(.042,.05,.072)).rotation_euler.y=-a*.56
    for z in [.363,.606]:
        x=.294-z*.05+(.84-z)*(.174 if a==1 else .038)
        ball('Boot stud',deep,(a*x,-(.163 if z>.5 else .151),z),(.025,.017,.026))
    if a==1:
        def marking(points):
            line('01',rose,[(.563+u*.812-v*.582,-.143,1.942+u*.582+v*.812) for u,v in points],.011)
        marking([(-.027+.024*cos(t*tau/12),.043*sin(t*tau/12)) for t in range(13)])
        marking([(.012,.023),(.039,.043),(.039,-.042)])
    box('Console',night,(a*.97,-.282,1.514),(.104,.032,.144),.016,(0,-a*.69,0))
    for j in range(4):
        t=(j-1.5)*.051
        box('Meter',[trim,gold,rose,trim][j],(a*(.97-.637*t),-.318,1.514+.77*t),(.06-j*.007,.009,.011),.005,(0,-a*.69,0))
# Folded checker strap emerging from under the jacket
path=[(.14,-.527,1.252),(.247,-.551,1.157),(.366,-.571,1.072),(.517,-.547,1.019),(.672,-.486,1.002),(.755,-.347,1.027),(.716,-.181,1.107),(.58,-.06,1.241)]
for j,(p,q) in enumerate(zip(path,path[1:])):
    def pair(pt):
        x,y,z=pt
        return [(x-.024,y,z-.061),(x+.024,y,z+.061)]
    pts=pair(p)+pair(q)
    for k,idx in enumerate([(0,1,2),(1,3,2)]):
        o=mesh('Diamond strap',[deep,night][(j+k)%2],[pts[i] for i in idx],[(0,1,2)])
        o.modifiers.new('Fabric','SOLIDIFY').thickness=.009
for k in (0,1):
    line('Binding',trim,[pair(pt)[k] for pt in path],.008)
group('06 | Audio')
for a in [-1,1]:
    ball('Earpad',black,(a*1.218,-.065,3.241),(.206,.327,.412))
    box('Headphone',night,(a*1.36,-.059,3.263),(.09,.228,.315),.084)
    box('Audio LED',rose,(a*1.45,-.059,3.263),(.01,.137,.043),.009)
line('Mic',black,[(1.291,-.275,3.164),(1.153,-.599,2.91),(.852,-.787,2.75),(.552,-.85,2.735)],.025)
box('Receiver',night,(.516,-.862,2.735),(.114,.063,.057),.042)
for c in s.collection.children:
    if c.name[:2] in ['01','02','03','06']:
        for o in c.objects: o.location.z-=.077
group('07 | Studio')
s.world=B.data.worlds.new('Softbox');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.43,.48,.56,1)
paper=mat('Paper','eeeef1',.79,0,.59)
B.ops.mesh.primitive_plane_add(size=200)
finish(B.context.object,'Sweep',paper)
def point(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
for p,en,size in [((-3,-4,8),765,4),((5,-3,5),414,4),((1,4,7),811,3)]:
    B.ops.object.light_add(type='AREA',location=p)
    o=B.context.object;o.data.energy=en;o.data.size=size;o.data.use_shadow=p[1]<0;point(o,(0,0,2.4))
cams={}
for name,ang in zip(['front','angle','side','back'],[0,45,90,180]):
    t=radians(ang)
    B.ops.object.camera_add(location=(12*sin(t),-12*cos(t),3.53))
    o=B.context.object;o.name=name;o.data.type='ORTHO';o.data.ortho_scale=5.94
    shift=.43 if name=='side' else (.77 if name=='angle' else 0)
    o.location.y+=shift
    if name=='side': o.data.ortho_scale=5.48
    point(o,(0,shift,2.269));cams[name]=o
s.camera=cams['front']
s.render.engine='BLENDER_EEVEE_NEXT'
s.render.resolution_x=s.render.resolution_y=512 if preview else 1024
s.render.resolution_percentage=100
s.eevee.use_fast_gi=True
s.eevee.fast_gi_distance=.38
s.eevee.taa_render_samples=6 if preview else 32
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG'
for area in B.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active;v.shading.color_type='MATERIAL';v.overlay.show_overlays=False
        v.region_3d.view_perspective='CAMERA'
B.ops.object.select_all(action='DESELECT')
for obj in s.objects:
    if obj.type in {'MESH','CURVE'}: obj.select_set(True)
B.context.view_layer.objects.active=cap
B.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
B.ops.object.select_all(action='DESELECT')
B.context.view_layer.objects.active=B.data.objects['Face']
if not preview: B.ops.wm.save_as_mainfile(filepath=str(out))
for name in (args[1:] if preview else cams):
    s.camera=cams[name]
    s.render.filepath=str((Path(args[0]+name+'.png') if preview else root/('miku_'+name+'.png')))
    B.ops.render.render(write_still=True)
print('DONE',len(s.objects))
