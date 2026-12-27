import bpy, math, random, os
from mathutils import Vector, Matrix, Euler
R=random.Random(7)
def reset(w=1920,h=1200,spp=96,thr=.02,threads=4,look='AgX - Medium High Contrast',exposure=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=thr
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=8; c.diffuse_bounces=4; c.glossy_bounces=4; c.transmission_bounces=6; c.volume_bounces=1; c.transparent_max_bounces=16
    c.sample_clamp_indirect=6; c.caustics_reflective=False; c.caustics_refractive=False
    s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('TH',threads))
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    s.view_settings.view_transform='AgX'; s.view_settings.look=look; s.view_settings.exposure=exposure
    s.render.use_persistent_data=True
    return s
def col(h,a=1):
    h=h.lstrip('#'); v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v)+(a,)
class N:
    """tiny node helper"""
    def __init__(s,tree): s.t=tree; s.n=tree.nodes; s.l=tree.links
    def __call__(s,kind,_in=None,**kw):
        n=s.n.new(kind)
        for k,v in kw.items(): setattr(n,k,v)
        for k,v in (_in or {}).items():
            sock=n.inputs[k]
            if hasattr(v,'is_output'): s.l.new(v,sock)
            else: sock.default_value=v
        return n
    def ramp(s,fac,stops,interp='LINEAR'):
        n=s.n.new('ShaderNodeValToRGB'); e=n.color_ramp; e.interpolation=interp
        while len(e.elements)<len(stops): e.elements.new(.5)
        for el,(p,c) in zip(e.elements,stops): el.position=p; el.color=c if len(c)==4 else (*c,1)
        s.l.new(fac,n.inputs[0]); return n.outputs[0]
    def math(s,op,a,b=0,c=0):
        n=s.n.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'is_output'): s.l.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        n=s.n.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=blend
        for i,v in ((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'): s.l.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[2]
def mat(name,color='#888888',rough=.5,metal=0,emit=None,es=0,bump=0,bscale=20,var=0,vscale=3,var2=None,trans=0,spec=.5,coat=0,sub=0,fn=None,alpha=1,ior=1.45,sheen=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=N(m.node_tree); b=m.node_tree.nodes['Principled BSDF']
    c=col(color) if isinstance(color,str) else color
    I=b.inputs; I['Base Color'].default_value=c; I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
    I['Specular IOR Level'].default_value=spec; I['Coat Weight'].default_value=coat; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior
    I['Alpha'].default_value=alpha; I['Sheen Weight'].default_value=sheen
    if sub: I['Subsurface Weight'].default_value=sub; I['Subsurface Radius'].default_value=(.3,.15,.08); I['Subsurface Scale'].default_value=.2
    if emit: I['Emission Color'].default_value=col(emit); I['Emission Strength'].default_value=es
    co=n('ShaderNodeTexCoord').outputs['Object']
    if var:
        t=n('ShaderNodeTexNoise',{'Vector':co,'Scale':vscale,'Detail':8,'Roughness':.62})
        d=col(var2) if var2 else tuple(x*(1-var) for x in c[:3])+(1,)
        n.l.new(n.mix(n.ramp(t.outputs[0],[(.35,(0,0,0)),(.65,(1,1,1))]),c,d),I['Base Color'])
        n.l.new(n.math('ADD',n.math('MULTIPLY',t.outputs[0],.3),rough-.15),I['Roughness'])
    if bump:
        t=n('ShaderNodeTexNoise',{'Vector':co,'Scale':bscale,'Detail':6,'Roughness':.6})
        bn=n('ShaderNodeBump',{'Height':t.outputs[0],'Strength':bump,'Distance':.05}); n.l.new(bn.outputs[0],I['Normal'])
    if fn: fn(n,b,co)
    return m
def link(o,m=None,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if m: o.data.materials.clear(); [o.data.materials.append(x) for x in (m if isinstance(m,(list,tuple)) else [m])]
    if parent: o.parent=parent
    return o
def mesh(name,v,f,m=None,smooth=False,loc=(0,0,0),rot=(0,0,0),scale=1,mi=None):
    d=bpy.data.meshes.new(name); d.from_pydata(v,[],f); d.update()
    if smooth: d.polygons.foreach_set('use_smooth',[True]*len(d.polygons))
    if mi: d.polygons.foreach_set('material_index',mi)
    o=bpy.data.objects.new(name,d); o.location=loc; o.rotation_euler=rot; o.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale
    return link(o,m)
def bevel(o,w=.02,seg=3):
    b=o.modifiers.new('b','BEVEL'); b.width=w; b.segments=seg; b.limit_method='ANGLE'; b.harden_normals=False
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); 
    w2=o.modifiers.new('w','WEIGHTED_NORMAL'); return o
def box(x,y,z,sx,sy,sz,m,b=.0,rot=(0,0,0),name='box'):
    """centre x,y; z is the base"""
    a,c,d=sx/2,sy/2,sz
    v=[(-a,-c,0),(a,-c,0),(a,c,0),(-a,c,0),(-a,-c,d),(a,-c,d),(a,c,d),(-a,c,d)]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(name,v,f,m,loc=(x,y,z),rot=rot)
    return bevel(o,b) if b else o
def lathe(pts,m,seg=48,loc=(0,0,0),rot=(0,0,0),scale=1,name='lathe',smooth=True,cap=True,ang=30):
    v=[];f=[];n=len(pts)
    for i in range(seg):
        a=2*math.pi*i/seg; ca,sa=math.cos(a),math.sin(a)
        v+=[(r*ca,r*sa,z) for r,z in pts]
    for i in range(seg):
        j=(i+1)%seg
        for k in range(n-1): f.append((i*n+k,j*n+k,j*n+k+1,i*n+k+1))
    if cap:
        if pts[0][0]>1e-4: f.append(tuple(i*n for i in range(seg))[::-1])
        if pts[-1][0]>1e-4: f.append(tuple(i*n+n-1 for i in range(seg)))
    o=mesh(name,v,f,m,smooth,loc,rot,scale)
    if smooth: autosmooth(o,ang)
    return o
def autosmooth(o,ang=30):
    o.data.set_sharp_from_angle(angle=math.radians(ang)); return o
def cyl(x,y,z,r,h,m,seg=32,rot=(0,0,0),r2=None): return lathe([(r,0),(r if r2 is None else r2,h)],m,seg,(x,y,z),rot)
def ball(x,y,z,r,m,seg=48,name='ball'):
    pts=[(r*math.sin(math.pi*i/(seg//2)),-r*math.cos(math.pi*i/(seg//2))) for i in range(seg//2+1)]; pts[0]=(0,-r);pts[-1]=(0,r)
    return lathe(pts,m,seg,(x,y,z),name=name,cap=False,ang=180)
def tube(pts,r,m,closed=False,res=6,cyclic=None,taper=None,smooth=True,name='tube'):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True
    s=c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=closed
    for i,(p,q) in enumerate(zip(s.points,pts)): p.co=(*q,1); p.radius=taper(i/(len(pts)-1)) if taper else 1
    s.use_smooth=smooth
    return link(bpy.data.objects.new(name,c),m)
def ring(loc,R_,r,m,rot=(0,0,0),seg=128,res=8,flat=None):
    pts=[(R_*math.cos(2*math.pi*i/seg),R_*math.sin(2*math.pi*i/seg),0) for i in range(seg)]
    if flat: # rectangular section band (width along z)
        w,t=flat; v=[];f=[]
        for i in range(seg):
            a=2*math.pi*i/seg; ca,sa=math.cos(a),math.sin(a)
            v+=[((R_-t)*ca,(R_-t)*sa,-w),((R_+t)*ca,(R_+t)*sa,-w),((R_+t)*ca,(R_+t)*sa,w),((R_-t)*ca,(R_-t)*sa,w)]
            j=(i+1)%seg
            f+=[(i*4+k,j*4+k,j*4+(k+1)%4,i*4+(k+1)%4) for k in range(4)]
        o=mesh('ring',v,f,m,True,loc,rot); return autosmooth(o,30)
    o=tube(pts,r,m,True,res); o.location=loc; o.rotation_euler=rot; return o
def shape(polys,depth,m,loc=(0,0,0),rot=(0,0,0),bev=0,name='shape',scale=1):
    """extruded 2D polygons (first outer, others holes) in local XY"""
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=depth/2; c.bevel_depth=bev; c.bevel_resolution=2
    for poly in polys:
        s=c.splines.new('POLY'); s.points.add(len(poly)-1); s.use_cyclic_u=True
        for p,q in zip(s.points,poly): p.co=(q[0],q[1],0,1)
    o=bpy.data.objects.new(name,c); o.location=loc; o.rotation_euler=rot; o.scale=(scale,)*3
    return link(o,m)
def arch(cx,y0,w,h,seg=24):
    """arch outline: straight sides then semicircle; h is full height"""
    r=w/2; s=h-r
    return [(cx-r,y0),(cx-r,y0+s)]+[(cx-r*math.cos(math.pi*i/seg),y0+s+r*math.sin(math.pi*i/seg)) for i in range(1,seg)]+[(cx+r,y0+s),(cx+r,y0)]
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def circ(cx,cy,r,n=20,ph=0): return [(cx+r*math.cos(ph+2*math.pi*i/n),cy+r*math.sin(ph+2*math.pi*i/n)) for i in range(n)]
def copy(o,loc=None,rot=None,scale=None,m=None):
    c=o.copy()
    if m: c.data=o.data.copy(); c.data.materials.clear(); c.data.materials.append(m)
    if loc is not None: c.location=loc
    if rot is not None: c.rotation_euler=rot
    if scale is not None: c.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale
    bpy.context.scene.collection.objects.link(c); return c
def join(objs,name='joined'):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); objs[0].name=name; return bpy.context.view_layer.objects.active
def light(kind,loc,energy,color,rot=None,size=1,aim=None,**kw):
    d=bpy.data.lights.new('l',kind); d.energy=energy; d.color=col(color)[:3] if isinstance(color,str) else color
    if kind=='AREA': d.size=size
    elif kind=='SUN': d.angle=size
    else: d.shadow_soft_size=size
    for k,v in kw.items(): setattr(d,k,v)
    o=bpy.data.objects.new('l',d); o.location=loc
    if aim is not None: o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    elif rot: o.rotation_euler=rot
    bpy.context.scene.collection.objects.link(o); return o
def camera(loc,aim,lens,fstop=None,focus=None,shift=(0,0)):
    d=bpy.data.cameras.new('c'); d.lens=lens; d.clip_end=5000; d.shift_x,d.shift_y=shift
    if fstop: d.dof.use_dof=True; d.dof.aperture_fstop=fstop; d.dof.focus_distance=focus or (Vector(aim)-Vector(loc)).length
    o=bpy.data.objects.new('c',d); o.location=loc; o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o; return o
def world(fn):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; n=N(w.node_tree)
    c=fn(n,n('ShaderNodeTexCoord').outputs['Generated']); bg=w.node_tree.nodes['Background']; 
    if c is not None: n.l.new(c,bg.inputs[0])
    return bg
def fog(center,size,density,color='#ffffff',aniso=.5,fn=None):
    o=box(center[0],center[1],center[2],*size,None); m=bpy.data.materials.new('fog'); m.use_nodes=True; t=m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); n=N(t)
    v=n('ShaderNodeVolumePrincipled',{'Density':density,'Color':col(color),'Anisotropy':aniso})
    if fn: n.l.new(fn(n,n('ShaderNodeTexCoord').outputs['Object']),v.inputs['Density'])
    t.links.new(v.outputs[0],t.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m); return o
def leaf(L,W,curl,m,fold=.25,seg=10,tw=0):
    """a curved pointed blade growing along +X, rising then drooping"""
    v=[];f=[]
    for i in range(seg+1):
        t=i/seg; w=W*math.sin(math.pi*min(.98,t*.86+.12))**.8*(1-t**6); a=curl[0]+(curl[1]-curl[0])*t
        if i==0: x=z=0
        else: x+=L/seg*math.cos(a); z+=L/seg*math.sin(a)
        for s in (-1,-.5,0,.5,1): v.append((x-abs(s)*w*fold*math.sin(a),s*w,z+abs(s)*w*fold*math.cos(a)))
    for i in range(seg):
        for k in range(4): f.append((i*5+k,(i+1)*5+k,(i+1)*5+k+1,i*5+k+1))
    return mesh('leaf',v,f,m,True)
def render(path,**kw):
    s=bpy.context.scene; s.render.filepath=path; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_depth='16'
    import time; t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',round(time.time()-t,1),'s',path,flush=True)
