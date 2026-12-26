import bpy,numpy as np,math,os
HIER=os.path.dirname(os.path.abspath(__file__))
from mathutils import Vector
def M(p): p=np.asarray(p,np.float32); return np.stack([p[...,0],-p[...,2],p[...,1]],-1)   # y oben -> z oben
def netz(name,mat,v=None,f=None,a=None,glatt=True):
    if v is None:
        d=np.load(f'{HIER}/m/{name}.npz');v,f,a=d['v'],d['f'],d['a']
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',M(v).ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype=np.int32))
    me.update();me.validate()
    if a is not None: at=me.attributes.new('riss','FLOAT','POINT');at.data.foreach_set('value',a)
    if glatt: me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def leer():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.render.threads_mode='AUTO';return s
def kamera(s,pos,ziel,brenn=85,blende=None):
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);s.collection.objects.link(o);s.camera=o;p,z=Vector(M(pos)),Vector(M(ziel));o.location=p;o.rotation_euler=(z-p).to_track_quat('-Z','Y').to_euler();c.lens=brenn
    if blende: c.dof.use_dof=True;c.dof.focus_distance=(z-p).length-.35;c.dof.aperture_fstop=blende
    return o
def licht(s,pos,ziel,gr,watt,farbe):
    l=bpy.data.lights.new('l','AREA');l.energy=watt;l.size=gr;l.color=farbe;o=bpy.data.objects.new('l',l);s.collection.objects.link(o);p,z=Vector(M(pos)),Vector(M(ziel));o.location=p;o.rotation_euler=(z-p).to_track_quat('-Z','Y').to_euler();return o
