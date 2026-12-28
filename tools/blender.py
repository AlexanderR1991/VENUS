"""Run in Blender 4.3 from the repository root after tools/pack.py."""
from pathlib import Path
from math import radians, tau, sin, cos
import json
import bpy
import numpy as np
from mathutils import Vector

root=Path.cwd()
out=root/'models/VENUS-01.blend'
out.parent.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='VENUS 01 · Magellan'
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1_000_000
sc.unit_settings.length_unit='KILOMETERS'
sc.view_settings.view_transform='Standard'
sc.render.resolution_x,sc.render.resolution_y=1920,1080
sc.render.resolution_percentage=100
sc.render.fps=24
sc.frame_start,sc.frame_end=1,480
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.world=bpy.data.worlds.new('Weltraum')
sc.world.color=(0.003,0.005,0.009)

def add(name,data=None,parent=None):
    ob=bpy.data.objects.new(name,data)
    sc.collection.objects.link(ob)
    ob.parent=parent
    return ob

W,H,R=720,360,6.051
z=np.fromfile(root/'cache/heights.f32',dtype='<f4')
assert z.size==W*H and -3500 < np.nanmin(z)<0 and 9000 < np.nanmax(z)<12000
z=np.r_[z,np.float32(np.nan),np.float32(np.nan)]
valid=np.isfinite(z)
height=np.where(valid,z,0).astype(np.float32)
lat=np.pi*(.5-(np.arange(H)[:,None]+.5)/H)
lon=tau*((np.arange(W)[None,:]+.5)/W-.5)
unit=np.stack(np.broadcast_arrays(np.cos(lat)*np.sin(lon),-np.cos(lat)*np.cos(lon),np.sin(lat)),axis=-1).reshape(-1,3)
unit=np.vstack([unit,[0,0,1],[0,0,-1]]).astype(np.float32)
def coords(factor):
    return unit*(R+height[:,None]*(factor/1e6))

grid=np.arange(W*H,dtype=np.int32).reshape(H,W)
east=np.roll(grid,-1,axis=1)
quads=np.stack([grid[:-1],grid[1:],east[1:],east[:-1]],-1).reshape(-1,4)
top=np.column_stack([np.full(W,W*H),grid[0],east[0]])
bottom=np.column_stack([np.full(W,W*H+1),east[-1],grid[-1]])
mesh=bpy.data.meshes.new('GTDR · 0.5°')
mesh.from_pydata(coords(1).tolist(),[],quads.tolist()+top.tolist()+bottom.tolist())
mesh.update()
assert not mesh.validate(verbose=True)
assert len(mesh.vertices)-len(mesh.edges)+len(mesh.polygons)==2
mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
planet=add('Venus · Radar + Höhe',mesh)
planet['Referenzradius_m']=6051000
planet['Modell']='1 BU = 1000 km. gueltig = 0 bezeichnet die Referenzkugel in Datenlücken.'
planet['Radar']='C3-Übersicht im Solid-Modus. Sieben FMAP-Fenster in der Materialvorschau und im Render.'
for name,data in [('hoehe_m',height),('gueltig',valid.astype(np.float32))]:
    attr=mesh.attributes.new(name,'FLOAT','POINT')
    attr.data.foreach_set('value',data)

# One shared pole per hemisphere. UVs are face-corner values.
uv=mesh.uv_layers.new(name='Radar')
idx=np.empty(len(mesh.loops),dtype=np.int32)
mesh.loops.foreach_get('vertex_index',idx)
u=(idx%W+.5)/W
v=1-(idx//W+.5)/H
n=4*len(quads)
u[:n].reshape(H-1,W,4)[:,-1,2:]+=1
for side in range(2):
    seg=slice(n+side*3*W,n+(side+1)*3*W)
    tri=u[seg].reshape(W,3)
    tri[-1,2-side]+=1
    tri[:,0]=tri[:,1:].mean(axis=1)
    v[seg].reshape(W,3)[:,0]=1-.5/4096 if not side else .5/4096
uv.data.foreach_set('uv',np.column_stack([u,v]).astype(np.float32).ravel())
planet.shape_key_add(name='Messhöhe × 1')
key=planet.shape_key_add(name='Relief × 25 · zur Ansicht')
key.data.foreach_set('co',coords(25).ravel())
key.value=0

mat=bpy.data.materials.new('Magellan · Falschfarbe')
mat.use_nodes=True
nodes,links=mat.node_tree.nodes,mat.node_tree.links
nodes.clear()
def node(kind,x,y):
    a=nodes.new(kind)
    a.location=(x,y)
    return a
def tex(path,x,y):
    im=bpy.data.images.load(str(root/'atlas'/path))
    im.colorspace_settings.name='Non-Color'
    im.pack()
    im.filepath_raw='//../atlas/'+path
    assert im.packed_file
    t=node('ShaderNodeTexImage',x,y)
    t.image=im
    return t

base=tex('radar.jpg',-1100,680)
base.label='Magellan C3 · Übersicht'
assert list(base.image.size)==[8192,4096]
prev=base.outputs[0]
coord=node('ShaderNodeTexCoord',-2050,200)
sites=json.loads((root/'atlas/registered.json').read_text())
for i,s in enumerate(sites):
    t=s['tile']
    y=300-375*i
    sub=node('ShaderNodeVectorMath',-1800,y)
    sub.operation='SUBTRACT'
    sub.inputs[1].default_value=((180+t['west'])/360,(90+t['south'])/180,0)
    links.new(coord.outputs['UV'],sub.inputs[0])
    mul=node('ShaderNodeVectorMath',-1570,y)
    mul.operation='MULTIPLY'
    mul.inputs[1].default_value=(360/(t['east']-t['west']),180/(t['north']-t['south']),1)
    links.new(sub.outputs[0],mul.inputs[0])
    tile=tex('tiles/'+t['stem']+'.png',-1320,y)
    tile.label=s['name']
    tile.extension='CLIP'
    tile.interpolation='Closest'
    links.new(mul.outputs[0],tile.inputs[0])
    ok=node('ShaderNodeMath',-985,y)
    ok.operation='GREATER_THAN'
    ok.inputs[1].default_value=.001
    links.new(tile.outputs[0],ok.inputs[0])
    mix=node('ShaderNodeMixRGB',-720,y)
    links.new(ok.outputs[0],mix.inputs[0])
    links.new(prev,mix.inputs[1])
    links.new(tile.outputs[0],mix.inputs[2])
    prev=mix.outputs[0]
    planet[s['name']]=f"{abs(s['lat'])}° {'N' if s['lat']>=0 else 'S'} · {s['lon']}° E · {s['id']}"
ramp=node('ShaderNodeValToRGB',-435,-620)
ramp.color_ramp.elements[0].color=(.006,.011,.021,1)
ramp.color_ramp.elements[1].color=(1,.87,.69,1)
for p,color in [(.22,(.057,.019,.01,1)),(.48,(.40,.17,.061,1)),(.72,(.80,.46,.23,1))]:
    ramp.color_ramp.elements.new(p).color=color
links.new(prev,ramp.inputs[0])
shader=node('ShaderNodeBsdfPrincipled',-90,-620)
links.new(ramp.outputs[0],shader.inputs['Base Color'])
links.new(ramp.outputs[0],shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value=.17
shader.inputs['Roughness'].default_value=.94
links.new(shader.outputs[0],node('ShaderNodeOutputMaterial',260,-620).inputs[0])
nodes.active=base
mesh.materials.append(mat)

rig=add('Orbit · 20 s · Leertaste')
cam=add('Kamera',bpy.data.cameras.new('Kamera'),rig)
sc.camera=cam
cam.data.type,cam.data.ortho_scale='ORTHO',25.8
a=radians(27)
cam.location=(0,-25*cos(a),25*sin(a))
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
sun=add('Licht · Darstellung',bpy.data.lights.new('Licht','SUN'),rig)
sun.data.energy=3.3
sun.rotation_euler=Vector((.65,.85,-.8)).to_track_quat('-Z','Y').to_euler()
for frame,angle in [(1,12),(481,372)]:
    rig.rotation_euler.z=radians(angle)
    rig.keyframe_insert(data_path='rotation_euler',index=2,frame=frame)
for curve in rig.animation_data.action.fcurves:
    for pt in curve.keyframe_points: pt.interpolation='LINEAR'
sc.frame_set(1)
bpy.context.view_layer.objects.active=planet
planet.select_set(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.color_type='TEXTURE'
            space.shading.light='STUDIO'
            space.region_3d.view_distance=18
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=12
print('VALID Blender',len(mesh.vertices),len(mesh.polygons),int(valid.sum()),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out))
assert sum(1 for i in bpy.data.images if i.packed_file)==8
assert len(bpy.context.scene.objects['Venus · Radar + Höhe'].data.vertices)==W*H+2
print('VALID reopen',out.stat().st_size)
