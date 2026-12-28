import bpy, sys, math, random
from mathutils import Vector
import os
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex','')
def reset():
    global sc,col,R,WOOD,STEEL,BRASS,DARK
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene; col=sc.collection; R=random.Random(7)
    WOOD=wood(); STEEL=steel(); BRASS=steel((.75,.5,.2),'brass',(.12,.35)); DARK=M('dark',(.012,.011,.01),.45).m
def img(n,nc=False):
    i=bpy.data.images.load(T+n+'.png',check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
class M:
    def __init__(s,name,base=(.5,.5,.5),rough=.5,metal=0,**k):
        s.m=bpy.data.materials.new(name); 
        try: s.m.use_nodes=True
        except Exception: pass
        s.n=s.m.node_tree.nodes; s.l=s.m.node_tree.links; s.b=next(x for x in s.n if x.type=='BSDF_PRINCIPLED')
        s.b.inputs['Base Color'].default_value=(*base,1); s.b.inputs['Roughness'].default_value=rough; s.b.inputs['Metallic'].default_value=metal
        for a,v in k.items(): s.b.inputs[a.replace('_',' ')].default_value=v
    def node(s,t,**k):
        x=s.n.new(t)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def link(s,a,b): s.l.new(a,b)
    def coord(s,kind='Object',scale=(1,1,1)):
        c=s.node('ShaderNodeTexCoord'); m=s.node('ShaderNodeMapping'); m.inputs['Scale'].default_value=scale; s.link(c.outputs[kind],m.inputs[0]); return m.outputs[0]
    def noise(s,scale,detail=6,stretch=(1,1,1),dist=0):
        n=s.node('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Distortion'].default_value=dist; s.link(s.coord('Object',stretch),n.inputs['Vector']); return n.outputs[0]
    def ramp(s,f,stops):
        r=s.node('ShaderNodeValToRGB'); e=r.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for x,(p,c) in zip(e,stops): x.position=p; x.color=(*c,1) if len(c)==3 else c
        s.link(f,r.inputs[0]); return r.outputs[0]
    def bump(s,f,st=.2,d=.01):
        b=s.node('ShaderNodeBump'); b.inputs['Strength'].default_value=st; b.inputs['Distance'].default_value=d; s.link(f,b.inputs['Height']); s.link(b.outputs[0],s.b.inputs['Normal'])
    def tex(s,n,nc=False,ext='EXTEND'):
        t=s.node('ShaderNodeTexImage',image=img(n,nc),extension=ext); return t
    def emit(s,c,st): s.b.inputs['Emission Color'].default_value=(*c,1); s.b.inputs['Emission Strength'].default_value=st; return s
g3=lambda v:(v,v,v)
def wood():
    w=M('walnut',rough=.32,Coat_Weight=.5,Coat_Roughness=.18); f=w.noise(5,9,(9,9,.55),1.1)
    w.link(w.ramp(f,[(.3,(.028,.011,.005)),(.5,(.12,.048,.018)),(.62,(.055,.02,.009)),(.8,(.17,.072,.03))]),w.b.inputs['Base Color']); w.bump(f,.12,.004); return w.m
def steel(tint=(.62,.6,.56),name='steel',r=(.16,.42)):
    w=M(name,tint,.3,1); f=w.noise(14,5,(40,40,.35)); w.link(w.ramp(f,[(.2,g3(r[0])),(.8,g3(r[1]))]),w.b.inputs['Roughness'])
    g=w.noise(2.2,8); w.link(w.ramp(g,[(.3,tuple(c*.45 for c in tint)),(.6,tint)]),w.b.inputs['Base Color']); w.bump(f,.05,.002); return w.m
def obj(name,mesh,mat):
    o=bpy.data.objects.new(name,mesh); col.objects.link(o)
    if mat: mesh.materials.append(mat)
    return o
def box(c,s,mat,bev=.006,rot=(0,0,0),seg=3):
    x,y,z=[v/2 for v in s]; me=bpy.data.meshes.new('b')
    me.from_pydata([(a*x,b*y,d*z) for a in(-1,1) for b in(-1,1) for d in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    o=obj('box',me,mat); o.location=c; o.rotation_euler=rot
    if bev: m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; me.shade_smooth()
    return o
def plane(c,w,h,mat,rot=(0,0,0),n=1):  # uv 0..1, faces +z
    me=bpy.data.meshes.new('p'); vs=[((i/n-.5)*w,(j/n-.5)*h,0) for j in range(n+1) for i in range(n+1)]
    fs=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
    me.from_pydata(vs,[],fs); u=me.uv_layers.new()
    for l in me.loops: v=vs[l.vertex_index]; u.data[l.index].uv=(v[0]/w+.5,v[1]/h+.5)
    o=obj('plane',me,mat); o.location=c; o.rotation_euler=rot; return o
def lathe(c,prof,mat,n=48,rot=(0,0,0)):
    vs=[];fs=[]
    for r,z in prof:
        for k in range(n): a=2*math.pi*k/n; vs.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(len(prof)-1):
        for k in range(n): fs.append((j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k))
    me=bpy.data.meshes.new('l'); me.from_pydata(vs,[],fs); me.shade_smooth(); o=obj('lathe',me,mat); o.location=c; o.rotation_euler=rot; return o
def cyl(c,r,h,mat,rot=(0,0,0),b=.15):
    e=min(r,h)*b; return lathe(c,[(0,-h/2),(r-e,-h/2),(r,-h/2+e),(r,h/2-e),(r-e,h/2),(0,h/2)],mat,rot=rot)
def area(c,rot,sx,sy,p,color):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=p; l.color=color; o=bpy.data.objects.new('a',l); o.location=c; o.rotation_euler=rot; col.objects.link(o); return o
def point(c,p,color,r=.05):
    l=bpy.data.lights.new('p','POINT'); l.energy=p; l.color=color; l.shadow_soft_size=r; o=bpy.data.objects.new('p',l); o.location=c; col.objects.link(o); return o
def screen(c,w,h,tex,st=4,rot=(math.pi/2,0,0)):
    m=M('scr'+tex,(0,0,0),.12); t=m.tex(tex); m.link(t.outputs[0],m.b.inputs['Emission Color']); m.b.inputs['Emission Strength'].default_value=st; return plane(c,w,h,m.m,rot)
def button(c,r,glyph,color,st,lit=True):
    cyl(c,r*1.28,.02,BRASS,(math.pi/2,0,0)); 
    m=M('btn'+glyph,(.02,.018,.015),.25,Coat_Weight=1); t=m.tex(glyph,True); mx=m.node('ShaderNodeMix',data_type='RGBA')
    mx.inputs[6].default_value=(*[v*(.35 if lit else .0) for v in color],1); mx.inputs[7].default_value=(1,.93,.8,1) if lit else (.3,.2,.1,1)
    m.link(t.outputs[0],mx.inputs[0]); m.link(mx.outputs[2],m.b.inputs['Emission Color']); m.b.inputs['Emission Strength'].default_value=st
    me=plane((c[0],c[1]-.021,c[2]),r*2,r*2,m.m,(math.pi/2,0,0),1); 
    # round it
    n=48; vs=[(math.cos(2*math.pi*k/n)*r,math.sin(2*math.pi*k/n)*r,0) for k in range(n)]; d=bpy.data.meshes.new('disc'); d.from_pydata(vs,[],[tuple(range(n))]); u=d.uv_layers.new()
    for l in d.loops: v=vs[l.vertex_index]; u.data[l.index].uv=(v[0]/r/2+.5,v[1]/r/2+.5)
    d.materials.append(m.m); me.data=d; cyl((c[0],c[1]-.008,c[2]),r*1.04,.024,DARK,(math.pi/2,0,0))
# ---------------- lift: x -.9...9, doors y=0, back y=-1.75
def lift(feet=False):
    gap=0; L={}; flicker=1
    fl=M('lino',rough=.35,Coat_Weight=.25); ck=fl.node('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value=1; fl.link(fl.coord('Object',(5,5,5)),ck.inputs[0])
    ck.inputs[1].default_value=(.24,.2,.14,1); ck.inputs[2].default_value=(.03,.045,.04,1); dirt=fl.noise(4,9)
    mx=fl.node('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mx.inputs[0].default_value=1; fl.link(ck.outputs[0],mx.inputs[6]); fl.link(fl.ramp(dirt,[(.3,g3(.3)),(.62,g3(1))]),mx.inputs[7]); out=mx.outputs[2]
    ro=fl.ramp(dirt,[(.3,g3(.6)),(.7,g3(.28))])
    if feet:
        t=fl.tex('feet',True); fl.link(t.outputs[0],fl.b.inputs['Coat Weight']); a=fl.node('ShaderNodeMix',data_type='RGBA'); fl.link(t.outputs[0],a.inputs[0]); fl.link(out,a.inputs[6]); a.inputs[7].default_value=(.004,.007,.009,1); out=a.outputs[2]
        q=fl.node('ShaderNodeMix',data_type='RGBA'); fl.link(t.outputs[0],q.inputs[0]); fl.link(ro,q.inputs[6]); q.inputs[7].default_value=(.02,.02,.02,1); ro=q.outputs[2]; fl.b.inputs['Coat Roughness'].default_value=.02; fl.bump(t.outputs[0],.5,.004)
    fl.link(out,fl.b.inputs['Base Color']); fl.link(ro,fl.b.inputs['Roughness'])
    f=plane((0,-.85,0),1.8,1.7,fl.m)
    if feet: pass
    for s in(-1,1):
        box((s*.93,-.87,1.2),(.06,1.8,2.4),DARK,0)
        for k in range(3):
            y=-.3-k*.58; box((s*.895,y,.62),(.03,.53,.95),WOOD,.012); box((s*.895,y,1.72),(.03,.53,1.02),WOOD,.012)
            box((s*.876,y,.62),(.014,.4,.8),WOOD,.01); box((s*.876,y,1.72),(.014,.4,.86),WOOD,.01)
        box((s*.88,-.87,1.15),(.04,1.7,.05),BRASS,.008); box((s*.88,-.87,.07),(.03,1.7,.14),STEEL,.006)
        cyl((s*.82,-.87,.98),.019,1.5,BRASS,(math.pi/2,0,0))
        for y in(-.25,-1.45): cyl((s*.855,y,.98),.012,.08,BRASS,(0,math.pi/2,0))
        box((s*.74,-.01,1.2),(.32,.05,2.4),STEEL,.004)           # front returns
        box((s*.575,-.02,1.05),(.03,.09,2.1),BRASS,.006)         # door jamb trims
    box((0,-.01,2.27),(1.8,.05,.36),STEEL,.004); box((0,-.03,2.085),(1.18,.07,.025),BRASS,.005)
    box((0,-1.78,1.2),(1.9,.06,2.4),WOOD,0)
    ceil=M('ceil',(.33,.27,.18),.6); box((0,-.87,2.44),(1.9,1.85,.06),ceil.m,0)
    # display house above door
    box((0,-.055,2.24),(.5,.05,.2),BRASS,.015); L['d0']=screen((0,-.082,2.255),.42,.131,'d0',7); L['d1']=screen((0,-.082,2.255),.42,.131,'d1',7)
    for k in range(2): 
        for s in(-1,1): cyl((s*.225,-.083,2.17+k*.14),.008,.008,DARK,(math.pi/2,0,0))
    # sill + sliding doors
    box((0,.05,-.005),(1.2,.17,.02),STEEL,.003)
    for k in(.02,.05,.08): box((0,k,.006),(1.15,.007,.006),DARK,0)
    for s in(-1,1):
        bef=set(col.objects); x=s*(gap/2+.29); box((x,.065,1.04),(.58,.035,2.08),STEEL,.004)
        for z,h in((.5,.75),(1.52,1.0)): box((x,.044,z),(.42,.012,h),STEEL,.01)
        box((s*(gap/2+.007),.065,1.04),(.012,.04,2.08),DARK,.003)
        e=bpy.data.objects.new('door',None); col.objects.link(e)
        for o in set(col.objects)-bef-{e}: o.parent=e
        L['door'+('R' if s>0 else 'L')]=e
    # panel, right return
    box((.7,-.045,1.32),(.2,.02,.72),BRASS,.012)
    L['p1']=screen((.7,-.057,1.6),.165,.03,'p1',6); L['p2']=screen((.7,-.057,1.6),.165,.03,'p2',6)
    button((.7,-.06,1.42),.036,'btnV',(1,.35,.05),5)
    for k in range(2):
        for j in range(4): cyl((.66+k*.08,-.06,1.31-j*.075),.022,.02,DARK,(math.pi/2,0,0))
    for s in(-1,1):
        for z in(.99,1.65): cyl((.7+s*.085,-.058,z),.006,.006,DARK,(math.pi/2,0,0))
    # milk-glass ceiling light
    lm=M('lamp',(.8,.7,.5),.4).emit((1,.68,.34),9*flicker); box((0,-.9,2.385),(.8,.8,.04),lm.m,.02); box((0,-.9,2.4),(.9,.9,.035),BRASS,.01)
    L['lamp']=lm.b.inputs['Emission Strength']; L['light']=area((0,-.9,2.34),(0,0,0),.75,.75,20,(1,.7,.4)).data; L['btn']=bpy.data.materials['btnbtnV'].node_tree.nodes; return L
# ---------------- floor -1
def glow(tex,c,w,h,st,add=True,alpha=False,tint=(1,1,1)):
    m=bpy.data.materials.new('g'+tex); 
    try: m.use_nodes=True
    except Exception: pass
    n=m.node_tree.nodes; l=m.node_tree.links; n.clear(); t=n.new('ShaderNodeTexImage'); t.image=img(tex); t.extension='CLIP'
    e=n.new('ShaderNodeEmission'); e.inputs[1].default_value=st; mu=n.new('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=1; mu.inputs[7].default_value=(*tint,1); l.new(t.outputs[0],mu.inputs[6]); l.new(mu.outputs[2],e.inputs[0])
    tr=n.new('ShaderNodeBsdfTransparent'); o=n.new('ShaderNodeOutputMaterial')
    if add: k=n.new('ShaderNodeAddShader'); l.new(e.outputs[0],k.inputs[0]); l.new(tr.outputs[0],k.inputs[1])
    else: k=n.new('ShaderNodeMixShader'); l.new(t.outputs[1],k.inputs[0]); l.new(tr.outputs[0],k.inputs[1]); l.new(e.outputs[0],k.inputs[2])
    l.new(k.outputs[0],o.inputs[0]); p=plane(c,w,h,m,(math.pi/2,0,0)); p.visible_shadow=False; return p
def eclipse(x,z,R_,y=150,st=5):
    s=R_/.56*2; glow('corona',(x,y,z),s,s,st); glow('mdisc',(x,y-.5,z),s,s,1,False)
def bedroom():
    w=sc.world=bpy.data.worlds.new('w'); 
    try: w.use_nodes=True
    except Exception: pass
    n=w.node_tree.nodes; l=w.node_tree.links; bg=next((x for x in n if x.type=='BACKGROUND'),None) or n.new('ShaderNodeBackground')
    ow=next((x for x in n if x.type=='OUTPUT_WORLD'),None) or n.new('ShaderNodeOutputWorld'); l.new(bg.outputs[0],ow.inputs[0])
    tc=n.new('ShaderNodeTexCoord'); sep=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'],sep.inputs[0]); rp=n.new('ShaderNodeValToRGB'); e=rp.color_ramp.elements
    ab=n.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; l.new(sep.outputs[2],ab.inputs[0]); l.new(ab.outputs[0],rp.inputs[0])
    for _ in range(2): e.new(.5)
    for x,(p,c) in zip(e,[(0,(.10,.26,.30)),(.08,(.035,.12,.17)),(.3,(.008,.03,.06)),(.8,(.002,.007,.02))]): x.position=p; x.color=(*c,1)
    v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=95; l.new(tc.outputs['Generated'],v.inputs['Vector']); r2=n.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].color=(6,6.5,7,1); r2.color_ramp.elements[0].position=.0; r2.color_ramp.elements[1].position=.085; r2.color_ramp.elements[1].color=(0,0,0,1); l.new(v.outputs['Distance'],r2.inputs[0])
    ad=n.new('ShaderNodeMix'); ad.data_type='RGBA'; ad.blend_type='ADD'; ad.inputs[0].default_value=1; l.new(rp.outputs[0],ad.inputs[6]); l.new(r2.outputs[0],ad.inputs[7]); l.new(ad.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.9
    wa=M('water',(.003,.012,.016),.02,Specular_IOR_Level=.9); n4=wa.node('ShaderNodeTexNoise',noise_dimensions='4D'); n4.inputs['Scale'].default_value=1.3; n4.inputs['Detail'].default_value=4; wa.link(wa.coord('Object',(1,.45,1)),n4.inputs['Vector']); wa.w=n4.inputs['W']; wa.bump(n4.outputs[0],.12,.05); o=plane((0,75.1,-.03),300,150,wa.m)
    B={'boats':[],'pages':[],'water':wa}; eclipse(17,42,30)
    sun=bpy.data.lights.new('m','SUN'); sun.energy=.5; sun.color=(.55,.8,1); sun.angle=.03; so=bpy.data.objects.new('m',sun); so.rotation_euler=(math.radians(60),0,math.radians(150)); col.objects.link(so)
    area((-3.5,1.2,4.2),(math.radians(35),math.radians(-38),0),2,2,55,(.45,.75,1))
    Y=5.0
    wm=M('wall',rough=.85); t=wm.tex('bedwall'); wm.link(t.outputs[0],wm.b.inputs['Base Color']); a=wm.tex('torn',True); wm.link(a.outputs[0],wm.b.inputs['Alpha']); plane((0,Y,1.7),3.1,3.4,wm.m,(math.pi/2,0,0))
    pw=M('paintwood',(.55,.52,.45),.5); pn=pw.noise(3,8); pw.link(pw.ramp(pn,[(.3,(.25,.22,.17)),(.55,(.6,.56,.48))]),pw.b.inputs['Base Color']); PW=pw.m
    box((0,Y-.03,.09),(3.1,.04,.2),PW,.008)
    # bed, foot end toward us
    bx=.25; L=1.95; W=1.15; y0=Y-.12-L
    box((bx,Y-.1,.62),(W+.12,.07,1.15),PW,.03); box((bx,y0-.03,.36),(W+.12,.06,.62),PW,.025)
    for s in(-1,1):
        box((bx+s*(W/2+.02),Y-.1-L/2,.33),(.05,L,.2),PW,.01)
        for y,h in((Y-.1,1.28),(y0-.03,.76)): box((bx+s*(W/2+.03),y,h/2-.05),(.075,.075,h),PW,.015); lathe((bx+s*(W/2+.03),y,h-.05),[(0,.12),(.03,.11),(.048,.07),(.04,.03),(.02,.012),(.035,0)],PW,24)
    sheet=M('sheet',(.72,.72,.68),.9,Sheen_Weight=.3).m; ma=box((bx,Y-.14-L/2,.5),(W,L-.05,.24),sheet,.07,seg=5); ma.modifiers.new('c','COLLISION'); ma.collision.thickness_outer=.012
    pil=box((bx-.03,Y-.42,.7),(.72,.44,.17),sheet,.08,(math.radians(14),0,.06),6); s=pil.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=2; pil.modifiers.new('c','COLLISION')
    q=M('quilt',(.55,.16,.1),.9,Sheen_Weight=.5); c=q.node('ShaderNodeTexChecker'); c.inputs['Scale'].default_value=1; uv=q.node('ShaderNodeTexCoord'); mp=q.node('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(9,11,1); q.link(uv.outputs['UV'],mp.inputs[0]); q.link(mp.outputs[0],c.inputs[0]); c.inputs[1].default_value=(.50,.36,.17,1); c.inputs[2].default_value=(.22,.05,.05,1); q.link(c.outputs[0],q.b.inputs['Base Color']); fb=q.noise(160,3); q.bump(fb,.25,.002)
    # quilt thrown back: rests over the lower part, one corner hangs over the foot end
    du=plane((bx+.1,y0+.52,1.0),1.75,1.5,q.m,(.06,-.05,.16),70); du.data.shade_smooth(); cl=du.modifiers.new('cl','CLOTH'); cl.settings.quality=6; cl.settings.mass=.4; cl.settings.bending_stiffness=1.2; cl.collision_settings.distance_min=.012
    foot=[o for o in col.objects if o.name.startswith('box') and abs(o.location.y-(y0-.03))<.01]
    for o in foot: o.modifiers.new('c','COLLISION')
    so2=du.modifiers.new('so','SOLIDIFY'); so2.thickness=.03; ss=du.modifiers.new('ss','SUBSURF'); ss.levels=ss.render_levels=1
    # night stand + lamp + clock
    nx=-.82; box((nx,Y-.3,.3),(.5,.42,.58),PW,.015); box((nx,Y-.3,.61),(.56,.48,.035),PW,.012)
    for z in(.42,.19): box((nx,Y-.515,z),(.42,.02,.19),PW,.01); cyl((nx,Y-.535,z),.018,.03,BRASS,(math.pi/2,0,0))
    lathe((nx,Y-.3,.63),[(0,0),(.09,0),(.095,.015),(.05,.035),(.028,.07),(.06,.14),(.07,.19),(.045,.25),(.014,.29),(.012,.36)],BRASS)
    sh=M('shade',(.9,.6,.3),.8).emit((1,.55,.2),5); B['shade']=sh.b.inputs['Emission Strength']; lathe((nx,Y-.3,.94),[(.18,0),(.115,.24)],sh.m); B['lampL']=[point((nx,Y-.3,1.04),26,(1,.62,.28),.06).data,point((nx,Y-.62,1.1),16,(1,.6,.28),.12).data]
    # small rain boots
    bo=M('boot',(.8,.5,.03),.18,Coat_Weight=1).m
    for x,r in((-1.02,.2),(-.86,-.1)):
        lathe((x,Y-1.15,-.03),[(.05,0),(.052,.05),(.05,.16),(.058,.25),(.05,.25),(.045,.1)],bo,32); b=lathe((x+.0,Y-1.21,.0),[(0,.075),(.03,.07),(.05,.04),(.055,0),(.055,-.03)],bo,32); b.scale=(.9,1.7,1)
    # paper boats with candles drifting to the horizon
    pa=M('paper',(.85,.82,.72),.8,Subsurface_Weight=.2).m; fl=M('flame',(1,.6,.2)).emit((1,.5,.14),60).m
    def boat(x,y,s,r,lit=True):
        v=[(-1,0,.42),(1,0,.42),(0,-.36,0),(0,.36,0),(-.42,0,-.05),(.42,0,-.05),(-.38,0,.22),(.38,0,.22),(0,0,.8),(0,-.42,.34),(0,.42,.34)]
        f=[(0,4,9),(4,5,9),(5,1,9),(0,10,4),(4,10,5),(5,10,1),(6,7,8)]
        me=bpy.data.meshes.new('boat'); me.from_pydata([tuple(c*s for c in p) for p in v],[],f); grp=bpy.data.objects.new('boatgrp',None); col.objects.link(grp); bef=set(col.objects); o=obj('boat',me,pa); o.location=(x,y,0); o.rotation_euler=(0,.04,r); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.006*s*5
        if lit:
            ca=(x-.4*s*math.cos(r),y-.4*s*math.sin(r)); cyl((*ca,.42*s),.05*s+.004,.3*s,pa); lathe((*ca,.58*s),[(0,0),(.05*s,.06*s),(.035*s,.14*s),(0,.26*s)],fl,12)
            if y<12: point((*ca,.8*s+.05),1.6,(1,.55,.2),.03)
        for q in set(col.objects)-bef: q.parent=grp
        B['boats'].append((grp,x,y))
    def boat2(*a): boat(*a)
    boat(-.42,1.7,.17,.5); boat(.5,2.35,.15,-.6)
    for x,y in((-1.5,3.6),(1.85,4.1),(-2.0,6.2),(2.1,7.0),(1.9,9.5),(-2.6,8.5)): boat(x,y,.17,R.uniform(-1,1))
    for k in range(46): y=10+60*R.random()**1.4; boat((1 if R.random()<.5 else -1)*(1.8+R.random()*y*.4),y,.2,R.uniform(-2,2))
    for k in range(9):  # loose pages in the air
        p=plane((R.uniform(-1.7,1.7),R.uniform(3.2,5.6),R.uniform(3.0,4.1)),.2,.28,pa,(R.uniform(0,3),R.uniform(0,3),R.uniform(0,3)),6)
        B['pages'].append(p)
        for q2 in p.data.vertices: q2.co.z=.9*q2.co.x**2+.3*q2.co.y**2
    # street lamps standing in the sea
    for x,y in((-3.6,13),(5.0,21),(-8.5,30)):
        lathe((x,y,0),[(.12,0),(.1,.4),(.05,.5),(.04,3.6),(.09,3.65),(.02,3.7)],DARK,16); lathe((x,y,3.7),[(0,0),(.12,.03),(.2,.35),(0,.4)],M('sl').emit((1,.6,.25),30).m,16)
        point((x,y,3.4),40,(1,.6,.3),.2)
    return B
def hallway():
    sc.world=bpy.data.worlds.new('w'); L=8
    m=M('hw',rough=.8); t=m.tex('hall',ext='REPEAT'); mp=m.node('ShaderNodeMapping'); u=m.node('ShaderNodeTexCoord'); m.link(u.outputs['UV'],mp.inputs[0]); mp.inputs['Scale'].default_value=(3,1,1); m.link(mp.outputs[0],t.inputs[0]); m.link(t.outputs[0],m.b.inputs['Base Color'])
    e=M('he',rough=.8); t=e.tex('hall'); e.link(t.outputs[0],e.b.inputs['Base Color'])
    plane((-1.15,.12+L/2,1.6),L,2.0,m.m,(math.pi/2,0,math.pi/2)); plane((1.15,.12+L/2,1.6),L,2.0,m.m,(math.pi/2,0,-math.pi/2))
    plane((0,3.6,1.62),2.3,2.0,e.m,(math.pi/2,0,0))
    for s in(-1,1):
        box((s*1.14,.12+L/2,.32),(.04,L,.64),WOOD,.004); box((s*1.12,.12+L/2,.655),(.06,L,.05),WOOD,.01)
    box((0,3.58,.32),(2.3,.04,.64),WOOD,.004); box((0,3.56,.655),(2.3,.07,.05),WOOD,.01)
    ca=M('carpet',(.2,.02,.02),.95,Sheen_Weight=.6); f=ca.noise(220,3); ca.bump(f,.5,.006); g=ca.noise(3,6); ca.link(ca.ramp(g,[(.3,(.09,.012,.012)),(.7,(.23,.03,.025))]),ca.b.inputs['Base Color']); plane((0,L/2+.12,0),2.3,L,ca.m)
    box((0,L/2,2.62),(2.4,L+.4,.05),M('c',(.5,.42,.3),.9).m,0)
    # picture frames left and right of the pale patch where one is missing
    def fr(x,z,w,h,c):
        g=.035
        for a,b,p,q in((0,h/2,w+g,g),(0,-h/2,w+g,g),(-w/2,0,g,h+g),(w/2,0,g,h+g)): box((x+a,3.57,z+b),(p,.035,q),BRASS,.006)
        pm=M('pic',c,.7,Coat_Weight=1); n=pm.noise(4,4); pm.link(pm.ramp(n,[(.35,tuple(v*.3 for v in c)),(.65,c)]),pm.b.inputs['Base Color']); plane((x,3.585,z),w,h,pm.m,(math.pi/2,0,0))
    fr(-.5,1.62,.34,.44,(.25,.3,.2)); fr(.56,1.72,.36,.28,(.3,.22,.14)); fr(.54,1.33,.24,.3,(.2,.24,.3)); fr(-.52,1.18,.26,.2,(.35,.25,.18))
    box((0,3.4,.86),(1.0,.28,.04),WOOD,.012)
    for x in(-.44,.44): 
        for y in(3.3,3.5): box((x,y,.43),(.045,.045,.84),WOOD,.01)
    # ONE umbrella-yellow raincoat hook: a child's boots still under the table
    bo=M('boot',(.8,.5,.03),.18,Coat_Weight=1).m
    for x in(-.1,.06): 
        lathe((x,3.38,0),[(.05,0),(.052,.05),(.05,.16),(.058,.25),(.05,.25),(.045,.1)],bo,32); b=lathe((x,3.32,.03),[(0,.075),(.03,.07),(.05,.04),(.055,0),(.055,-.03)],bo,32); b.scale=(.9,1.7,1)
    lathe((.3,3.4,.88),[(0,0),(.07,0),(.075,.01),(.02,.04),(.05,.12),(.015,.2),(.01,.28)],BRASS); lathe((.3,3.4,1.1),[(.13,0),(.08,.17)],M('shade',(.9,.6,.3),.8).emit((1,.55,.2),6).m); point((.3,3.36,1.18),12,(1,.6,.28),.05); point((.3,3.1,1.25),7,(1,.6,.28),.1)
    area((0,1.6,2.55),(0,0,0),.5,.5,26,(1,.72,.42))
def photo(c,w,h):
    """Framed family photo; returns (parts, mix factor): 0 = with Wren, 1 = without her."""
    bef=set(col.objects); g=.045
    for a,b,p,q in((0,h/2,w+g,g),(0,-h/2,w+g,g),(-w/2,0,g,h+g),(w/2,0,g,h+g)): box((c[0]+a,c[1],c[2]+b),(p,.04,q),BRASS,.008)
    m=M('photo',rough=.4,Coat_Weight=.6,Coat_Roughness=.06); a=m.tex('photo1'); b=m.tex('photo0'); x=m.node('ShaderNodeMix',data_type='RGBA'); m.link(a.outputs[0],x.inputs[6]); m.link(b.outputs[0],x.inputs[7]); dim=m.node('ShaderNodeMix',data_type='RGBA'); dim.inputs[0].default_value=.9; m.link(x.outputs[2],dim.inputs[6]); dim.inputs[7].default_value=(0,0,0,1); m.link(dim.outputs[2],m.b.inputs['Base Color']); m.link(x.outputs[2],m.b.inputs['Emission Color']); m.b.inputs['Emission Strength'].default_value=.62
    plane((c[0],c[1]+.012,c[2]),w,h,m.m,(math.pi/2,0,0)); return set(col.objects)-bef,x.inputs[0]
def votepanel():
    V={}
    sc.world=bpy.data.worlds.new('w')
    p=steel((.55,.36,.14),'brassdark',(.18,.42)); box((0,0,0),(.62,.03,1.12),p,.02); box((0,.03,0),(1.6,.03,2.4),STEEL,0)
    for s in(-1,1):
        for z in(-.51,.51): cyl((s*.26,-.016,z),.014,.01,DARK,(math.pi/2,0,0)); box((s*.26,-.022,z),(.02,.004,.004),p,0,(0,.6*s,0))
    box((0,-.018,.38),(.5,.02,.13),DARK,.01); screen((0,-.03,.38),.46,.079,'p2',7)
    for z,g,c,tx,w in((.12,'btnA',(1,.02,.01),'pa',.36),(-.27,'btnB',(1,.3,.01),'pb',.4)):
        button((0,-.03,z),.098,g,c,1.5); V[g]=(bpy.data.materials['btn'+g].node_tree.nodes,point((0,-.16,z),.55,c,.05).data)
        pm=M('pl'+tx,rough=.35); t=pm.tex(tx); pm.link(t.outputs[0],pm.b.inputs['Base Color']); pm.link(t.outputs[0],pm.b.inputs['Emission Color']); pm.b.inputs['Emission Strength'].default_value=.35; ar=560/140 if tx=='pa' else 640/140
        plane((0,-.019,z-.17),w,w/ar,pm.m,(math.pi/2,0,0))
    area((-.7,-.8,.9),(math.radians(50),math.radians(-30),0),.5,.5,7,(1,.75,.5)); area((.8,-.5,-.4),(math.radians(80),0,math.radians(50)),.3,1,3,(.3,.65,1))
    return V
