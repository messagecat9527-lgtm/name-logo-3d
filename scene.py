"""blender -b -P scene.py -- <job> <first> <last> <step> <outdir> [percent] [samples]     (make.py calls this)
Everything is computed per frame in plain Python (no keyframes): change the numbers in TIMING and run again."""
import bpy, numpy as np, math, sys, os, random, json
from mathutils import Euler
from pathlib import Path
a=sys.argv[sys.argv.index("--")+1:]; D=Path(a.pop(0)); B=D/"build"; M=json.load(open(B/"meta.json",encoding="utf-8")); CFG=M["cfg"]
F0,F1,STEP=(0,-1,1) if a[-1]=="info" else map(int,a[:3]); OUT=a[3] if len(a)>3 else ""; PCT=int(a[4]) if len(a)>5 else 100; SPP=int(a[5]) if len(a)>5 else 64
FPS=CFG.get("fps",60); TS=M["ts"]; TX,TY=M["tx"],M["ty"]; R=.085*TS; HERO=M["hero"]; YC=HERO/.9
def srgb(h): 
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]; return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
LINE=CFG.get("line","yarn"); R*={"pearls":1.3,"icing":1.12}.get(LINE,1)      # what the name is written in
PAPER,INK,PINK,PEACH,CREAM=map(srgb,(CFG.get("paper","F9E9E1"),CFG.get("ink","3A2E2B"),CFG.get("accent","F28FA8"),"F3B27E","FFF6EA"))
# ---------- timing (s)
POP=(.10,1.15); HOLD=2.35; GATHER=.50; SPIN=(2.80,3.45)
START=3.70
z=np.load(B/"strokes.npz"); strokes=[[z[k] for k in sorted((q for q in z.files if q.startswith(f"{i}_")),key=lambda q:int(q.split("_")[1]))] for i in range(1+max(int(q.split("_")[0]) for q in z.files))]
_len=[float(sum(np.linalg.norm(np.diff(p,axis=0),axis=1).sum() for p in st)) for st in strokes]
_pace=min(max(sum(_len)/11.2,2.4),6.5)/sum(_len); WRITE=[]; _t=START
for i,l in enumerate(_len):
    d=max(l*_pace,.06); WRITE.append((_t,_t+d)); _t+=d+(.24 if l>3 else .13)
_t=WRITE[-1][1]; LAND=(_t+.05,_t+.75); HANDLE=LAND[1]-.10; HEART=LAND[1]+.50; END=LAND[1]+2.75; OUTRO=.45
NF=int(END*FPS)
# ---------- easing
cl=lambda x:min(1.,max(0.,x))
def back(x,s=1.9): x=cl(x)-1; return 1+(s+1)*x**3+s*x*x
def inback(x,s=1.6): x=cl(x); return (s+1)*x**3-s*x*x
def io(x): x=cl(x); return x*x*(3-2*x)
def spring(t,f=2.6,d=5.5): return 0 if t<0 else math.exp(-d*t)*math.sin(2*math.pi*f*t)
lerp=lambda p,q,k:p+(q-p)*k
# ---------- scene
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(name,color=None,img=None,rough=.45,coat=.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; p=n.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value=rough; p.inputs["Coat Weight"].default_value=coat; p.inputs["Coat Roughness"].default_value=.25; p.inputs["Specular IOR Level"].default_value=.25
    if img:
        t=n.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(str(img)); t.extension="EXTEND"; n.links.new(t.outputs[0],p.inputs["Base Color"])
    else: p.inputs["Base Color"].default_value=color
    return m
def newobj(name,v,f,m,uv=None,par=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); 
    if uv is not None:
        l=me.uv_layers.new(name="uv"); idx=np.empty(len(me.loops),int); me.loops.foreach_get("vertex_index",idx); l.data.foreach_set("uv",np.asarray(uv,float)[idx].ravel())
    me.shade_smooth(); me.materials.append(m); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
    if par: o.parent=par
    return o
def card(name,m=None):
    d=np.load(B/f"{name}.npz"); v,t,nb,uv=d["v"],d["t"],int(d["nb"]),d["uv"]; n=len(v)
    # front + mirrored back, stitched on the outer ring
    v2=v.copy(); v2[:,2]=-v2[:,2]; ring=[(i,n+i,n+(i+1)%nb,(i+1)%nb) for i in range(nb)]
    f=[tuple(x) for x in t]+[tuple(x[::-1]+n) for x in t]+[tuple(q[::-1]) for q in ring]
    return newobj(name,np.vstack([v+[0,0,.05],v2-[0,0,.05]]),f,m or mat(name,img=B/f"{name}.png",rough=.42,coat=.12),np.vstack([uv,uv]))
def tube(p,r,s0,M=18,bead=False):
    """round-capped tube along a flat path -> verts, quads, uv(arc length, angle); bead = a row of balls"""
    p=np.asarray(p,float)
    if bead and np.linalg.norm(np.diff(p,axis=0),axis=1).sum()<2*r: c=(p[0]+p[-1])/2; p=np.array([c-[0,r],c+[0,r]])      # the dot of an i is one ball
    if bead: d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; n=max(1,round(d[-1]/(2*r))); u=np.linspace(0,d[-1],n*14+1); p=np.c_[np.interp(u,d,p[:,0]),np.interp(u,d,p[:,1])]
    d=np.gradient(p,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; L=s[-1]
    ph=np.linspace(0,math.pi/2,6)[:-1]
    P=np.vstack([p[0]-d[0]*r*np.cos(q) for q in ph]+[p]+[p[-1]+d[-1]*r*np.cos(q) for q in ph[::-1]])
    Dv=np.vstack([np.repeat(d[:1],5,0),d,np.repeat(d[-1:],5,0)]); rad=np.r_[r*np.sin(ph)+1e-4,np.full(len(p),r),(r*np.sin(ph)+1e-4)[::-1]]
    if bead: q=np.linspace(0,n*2,len(p))%2-1; rad[5:-5]=r*np.sqrt(np.maximum(1-q*q,.05)); rad[:5]=rad[-5:]=1e-3
    S=np.r_[-r*np.cos(ph),s,L+r*np.cos(ph[::-1])]+s0
    th=np.linspace(0,2*math.pi,M+1); nx=np.c_[-Dv[:,1],Dv[:,0]]
    V=np.stack([P[:,None,0]+nx[:,None,0]*rad[:,None]*np.cos(th),P[:,None,1]+nx[:,None,1]*rad[:,None]*np.cos(th),rad[:,None]*np.sin(th)],-1).reshape(-1,3)
    UV=np.stack([np.repeat(S[:,None],M+1,1),np.repeat(th[None]/(2*math.pi),len(P),0)],-1).reshape(-1,2)
    i,j=np.meshgrid(np.arange(len(P)-1),np.arange(M),indexing="ij"); k=(i*(M+1)+j).ravel()
    return V,np.c_[k,k+M+1,k+M+2,k+1],UV,L
def line_mat():
    """one material per kind of line; the fresh end has the accent colour and turns into the final colour"""
    rough,coat=dict(yarn=(.55,0),paint=(.16,.9),icing=(.42,.25),neon=(.3,0),pearls=(.2,1),metal=(.24,0),candy=(.18,.8),rainbow=(.3,.4)).get(LINE) or sys.exit(f"Traceback: unknown line {LINE!r}")
    pale=[.65*c+.35 for c in PINK[:3]]+[1]; done,fresh=dict(neon=(PINK,pale),pearls=(CREAM,PINK),metal=(PINK,pale)).get(LINE,(INK,PINK))
    if CFG.get("line_color"): done=srgb(CFG["line_color"])
    m=mat("line",done,rough=rough,coat=coat); n=m.node_tree; N=n.nodes; K=n.links.new; p=N["Principled BSDF"]
    uv=N.new("ShaderNodeUVMap"); uv.uv_map="uv"; sx=N.new("ShaderNodeSeparateXYZ"); K(uv.outputs[0],sx.inputs[0])
    head=N.new("ShaderNodeValue"); ink=N.new("ShaderNodeValue")
    def math_(op,x,y=None,clamp=False):
        q=N.new("ShaderNodeMath"); q.operation=op; q.use_clamp=clamp
        for i,z in enumerate((x,y)):
            if z is None: continue
            if isinstance(z,(int,float)): q.inputs[i].default_value=z
            else: K(z,q.inputs[i])
        return q.outputs[0]
    s=sx.outputs[0]
    pk=math_("MULTIPLY",math_("SUBTRACT",s,ink.outputs[0]),12,True)
    mx=N.new("ShaderNodeMix"); mx.data_type="RGBA"; K(pk,mx.inputs[0]); mx.inputs[6].default_value=done; mx.inputs[7].default_value=fresh; K(mx.outputs[2],p.inputs["Base Color"])
    if LINE=="candy":          # slanted stripes
        st=math_("GREATER_THAN",math_("SINE",math_("ADD",math_("MULTIPLY",s,16),math_("MULTIPLY",sx.outputs[1],2*math.pi))),0); q=N.new("ShaderNodeMix"); q.data_type="RGBA"; K(st,q.inputs[0]); q.inputs[6].default_value=CREAM; q.inputs[7].default_value=PINK; K(q.outputs[2],p.inputs["Base Color"])
    if LINE=="rainbow":
        q=N.new("ShaderNodeCombineColor"); q.mode="HSV"; K(math_("FRACT",math_("MULTIPLY",s,.055)),q.inputs[0]); q.inputs[1].default_value=.62; q.inputs[2].default_value=.9; K(q.outputs[0],p.inputs["Base Color"])
    if LINE=="neon": n.links.remove(p.inputs["Base Color"].links[0]); p.inputs["Base Color"].default_value=(0,0,0,1); K(mx.outputs[2],p.inputs["Emission Color"]); p.inputs["Emission Strength"].default_value=1.05
    if LINE=="metal": p.inputs["Metallic"].default_value=.85
    if LINE in ("yarn","icing"):        # twisted threads, or the ridges of a piping nozzle
     a_,b_=(42,4) if LINE=="yarn" else (14,12); tw=math_("SINE",math_("ADD",math_("MULTIPLY",s,a_),math_("MULTIPLY",sx.outputs[1],b_*math.pi)))
     bp=N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=.55; bp.inputs["Distance"].default_value=.018; K(tw,bp.inputs["Height"]); K(bp.outputs[0],p.inputs["Normal"])
    tr=N.new("ShaderNodeBsdfTransparent"); ms=N.new("ShaderNodeMixShader"); K(math_("GREATER_THAN",s,head.outputs[0]),ms.inputs[0]); K(p.outputs[0],ms.inputs[1]); K(tr.outputs[0],ms.inputs[2]); K(ms.outputs[0],N["Material Output"].inputs[0])
    return m,head.outputs[0],ink.outputs[0]
def build_line(k,r,m,name):
    V,Fc,U,pen,off,s0=[],[],[],[],0,0.
    for st in strokes:
        a0=s0
        for j,p in enumerate(st): v,f,u,L=tube(p*k,r,s0,bead=LINE=="pearls"); v[:,2]+=.012*(j%3)*r/.095; V.append(v);Fc.append(f+off);U.append(u);off+=len(v);s0+=L
        q=np.vstack(st)*k; pen.append((a0,s0,q))
    return newobj(name,np.vstack(V),np.vstack(Fc),m,np.vstack(U)),pen
YM,HEAD,INKPOS=line_mat()
line,pen=build_line(TS,R,YM,"line"); line.location=(TX,TY,.055)
def pen_at(t):
    """-> pen xy, arc length"""
    for i,(t0,t1) in enumerate(WRITE):
        s0,s1,q=pen[i]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; L*=(s1-s0)/L[-1]
        if t<t0:
            if i==0: return q[0],s0-1
            e=pen[i-1][2][-1]; k=io((t-WRITE[i-1][1])/(t0-WRITE[i-1][1])); return lerp(e,q[0],k)+np.array([0,.5*math.sin(math.pi*k)]),s0-1e-3-R*1.01
        if t<=t1:
            x=(t-t0)/(t1-t0); x=.25*io(x)+.75*x; s=x*L[-1]; return np.array([np.interp(s,L,q[:,0]),np.interp(s,L,q[:,1])]),s0+s
    return pen[-1][2][-1],pen[-1][1]+1
def pen_smooth(t,w=.055):
    o=np.linspace(-2.2,2.2,13); g=np.exp(-o*o/2); return sum(k*pen_at(t+x*w)[0] for x,k in zip(o,g))/g.sum()
# opening stickers: x, y, tilt, spin turns, delay
cards={n:card(n) for n in ("main","yarn","sit","sleep","box","p1","p2","p3","p4","p5","p6")}
white=mat("white",[.98,.98,.98,1],rough=.42,coat=.12); script=card("script",white); lt,_=build_line(M["mini"],.10*M["mini"],mat("ink",INK,rough=.5),"script_line"); lt.parent=script; lt.location.z=.135; cards["script"]=script
LAY={"main":(0,-.25,.0,1,0),"sleep":(-4.5,2.2,.10,1,.05),"p1":(-1.95,2.5,-.12,-1,.10),"script":(3.45,2.3,-.06,1,.02),"p2":(-2.75,.2,.08,1,.08),"p4":(-5.0,-.35,.12,-1,.12),
     "p3":(-3.1,-2.35,-.10,1,.06),"box":(2.95,-.65,-.05,-1,.09),"p6":(5.05,-.35,.14,1,.13),"p5":(1.45,-2.95,.0,0,.1),"sleep2":None}
LAY.pop("sleep2"); LAY["p5"]=(3.95,-2.75,-.16,1,.11)
rnd=random.Random(CFG.get("seed",4))
if "seed" in CFG:                 # every logo opens differently: the props change places, tilt and spin their own way
    ks=["p1","p2","p3","p4","p5","p6"]; sp=[LAY[k] for k in ks]; rnd.shuffle(sp); LAY.update({k:(x,y,rnd.uniform(-.16,.16),rnd.choice((-1,1)),dl) for k,(x,y,_,_,dl) in zip(ks,sp)})
# confetti
conf=[]
cm=[mat(f"c{i}",c,rough=.5) for i,c in enumerate((PINK,PEACH,CREAM,PINK,INK))]
for i in range(18):
    v,f,u,_=tube([(-.13+x*.02,0) for x in range(14)],.05,0,10); o=newobj(f"conf{i}",v,f,cm[i%5]); conf.append((o,i/18*2*math.pi+rnd.uniform(-.15,.15),rnd.uniform(2.1,3.4),rnd.uniform(.7,1.15)))
# handle letters
_f=CFG.get("font") or "C:/Windows/Fonts/ARLRDBD.TTF"; font=bpy.data.fonts.load(_f) if os.path.exists(_f) else None; handle=[]; x=0; im=mat("handle",INK,rough=.5); PM=mat("handle_at",PINK,rough=.5)
XLOGO=[[(18.244,2.25),(21.552,2.25),(14.325,10.51),(22.827,21.75),(16.17,21.75),(10.956,14.933),(4.99,21.75),(1.68,21.75),(9.41,12.915),(1.254,2.25),(8.08,2.25),(12.793,8.481)],[(16.35,19.95),(19.45,19.95),(7.65,3.95),(4.55,3.95)]]      # outline and hole (a bit wider than the original, so it stays open when small), 24 x 24, y down
def x_logo(h=.45):
    """the X logo in place of the @ (logo.json: "handle_icon": "@" keeps the sign)"""
    cu=bpy.data.curves.new("x","CURVE"); cu.dimensions="2D"; cu.fill_mode="BOTH"; k=h/19.5
    for ring in XLOGO:
        sp=cu.splines.new("POLY"); sp.points.add(len(ring)-1); sp.use_cyclic_u=True
        for q,(px,py) in zip(sp.points,ring): q.co=((px-12.04)*k,(21.75-py)*k,0,1)
    return cu
for i,ch in enumerate(CFG.get("handle","")):
    if i==0 and ch=="@" and CFG.get("handle_icon","x")=="x": cu=x_logo(); cu.extrude=.018; cu.bevel_depth=.003; cu.bevel_resolution=2
    else: cu=bpy.data.curves.new("h","FONT"); cu.body=ch; cu.font=font or cu.font; cu.size=.54; cu.extrude=.03; cu.offset=-.014; cu.bevel_depth=.010; cu.bevel_resolution=2; cu.align_x="CENTER"
    o=bpy.data.objects.new("h",cu); sc.collection.objects.link(o); cu.materials.append(PM if ch=="@" and cu.name[0]!="x" else im); bpy.context.view_layer.update(); w=o.dimensions.x
    handle.append([o,x+w/2]); x+=w+(.13 if ch=="@" else .075)
for h in handle: h[1]-=x/2
# little heart that floats up from the character
hm=cards["p5"].copy(); sc.collection.objects.link(hm)
# blink texture swap
sm=cards["sit"].data.materials[0]; simg=[n for n in sm.node_tree.nodes if n.type=="TEX_IMAGE"][0]; OPEN=simg.image; SHUT=bpy.data.images.load(str(B/"blink.png")) if (B/"blink.png").exists() else OPEN
# floor, light, camera
newobj("floor",[(-40,-40,0),(40,-40,0),(40,40,0),(-40,40,0)],[(0,1,2,3)],mat("paper",PAPER,rough=.9))
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(1,.985,.97,1); w.node_tree.nodes["Background"].inputs[1].default_value=.62
su=bpy.data.lights.new("sun","SUN"); su.energy=1.62; su.angle=math.radians(5); su.color=(1,.985,.96); so=bpy.data.objects.new("sun",su); sc.collection.objects.link(so); so.rotation_euler=Euler((math.radians(-40),math.radians(-14),0))
cam=bpy.data.cameras.new("cam"); co=bpy.data.objects.new("cam",cam); sc.collection.objects.link(co); sc.camera=co; cam.sensor_width=36; cam.lens=52
rd=sc.render; rd.engine="CYCLES"; rd.resolution_x,rd.resolution_y=CFG.get("size",[1920,1224]); rd.resolution_percentage=PCT; rd.use_persistent_data=True; rd.image_settings.file_format="PNG"; rd.image_settings.compression=30
sc.view_settings.view_transform="Standard"; cy=sc.cycles; cy.samples=SPP; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.02; cy.use_denoising=True; cy.max_bounces=4; cy.transparent_max_bounces=24
pr=bpy.context.preferences.addons["cycles"].preferences; cy.denoiser="OPENIMAGEDENOISE"
for kind in ("OPTIX","CUDA","HIP","METAL","ONEAPI"):              # first GPU type that works, else the processor
    try: pr.compute_device_type=kind; pr.get_devices()
    except Exception: continue
    if any(d.type==kind for d in pr.devices):
        for d in pr.devices: d.use=d.type==kind
        cy.device="GPU"; cy.denoising_use_gpu=True; break
if a[-1]=="info":                  # the clock and the left-right places, for sound.py
    xs=[[float(np.vstack(st)[i][0]*TS+TX) for i in (0,-1)] for st in strokes]
    json.dump(dict(fps=FPS,frames=NF,cut=round(CFG.get("skip_seconds",.66)*FPS)/FPS,pop=POP,hold=HOLD,spin=SPIN,write=WRITE,write_x=xs,land=LAND,handle=HANDLE,handle_x=[h[1]+TX for h in handle],heart=HEART,end=NF/FPS,outro=OUTRO,
        stickers=[[v[0],v[4]] for v in LAY.values()],seat_x=M["seat"][0]+TX+.38*HERO),open(B/"timing.json","w")); print("FRAMES",NF); sys.exit()
# ---------- animation
def put(o,x,y,z,s=1,rx=0,ry=0,rz=0,sx=1,sy=1):
    on=bool(s>.004); o.hide_render=bool(not on)
    for c in o.children: c.hide_render=not on
    if on: o.location=(x,y,z); o.scale=(s*sx,s*sy,s); o.rotation_euler=(rx,ry,rz)
BALL=np.array([-.42,-.36])*YC      # where the line comes out of the "yarn" (= writing) sticker: the centre of the yarn ball
if M.get("pen"): _d=np.load(B/"yarn.npz"); _v=_d["v"][:int(_d["nb"]),:2]; BALL=(_v[_v.sum(1).argmin()]+.13)*YC      # any other tool: its lower left tip
RISE=1.55-max(0,-BALL[1]-.36*YC)      # a long tool already holds the character high: jump less, stay in the picture
SITS=HERO; SITX,SITY=M["seat"][0]+TX+.38*HERO,M["seat"][1]+TY+1.30*SITS
def frame(f):
    t=f/FPS; hide=lambda *n:[put(cards[k],0,0,0,0) for k in n]
    out=1-inback((t-(END-OUTRO))/OUTRO,1.2)          # everything shrinks away at the end -> loops to empty
    # opening burst and gather
    for n,(x,y,tl,tn,dl) in LAY.items():
        k=(t-POP[0]-dl)/(POP[1]-POP[0]); e=back(k,.9); g=inback((t-HOLD-dl*1.2)/GATHER,1.2)
        if n=="main": continue
        ang=(1-e)*-2.6+g*1.5; r=e*(1-g); s=max(0,back(k*1.15,1.7))*(1-g) if k>0 else 0
        X=(x*math.cos(ang)-y*math.sin(ang))*r; Y=(x*math.sin(ang)+y*math.cos(ang))*r; ph=dl*60
        put(cards[n],X,Y,.62+.25*(1-e)+.05*math.sin(t*2.6+ph),s*(.9 if n=="script" else 1),ry=(1-back(k,1.1))*tn*2*math.pi+g*tn*math.pi,rz=tl+(1-e)*1.2+.035*math.sin(t*3.0+ph))
    # hero: pops up, spins, comes out of the spin hugging the yarn
    k=(t-POP[0])/(POP[1]-POP[0]); x,y,*_=LAY["main"]; mid=(SPIN[0]+SPIN[1])/2; k2=io((t-SPIN[0])/(SPIN[1]-SPIN[0])); start=pen_smooth(WRITE[0][0]-.1)*1+[TX,TY]-BALL
    if t<SPIN[1] and k2<.25:
        s=max(0,back(k,1.8)) if k>0 else 0; sq=.05*spring(t-POP[1]+.15); wv=.05*math.sin((t-1.2)*7)*io((t-1.2)/.3)*io((HOLD-t)/.3)
        put(cards["main"],x,y,.85,s*lerp(1,.72,k2*4),ry=k2*2*math.pi,rz=(1-back(k,1.4))*2.8+wv,sx=1-sq,sy=1+sq)
    else: hide("main")
    if (k2>=.25) and t<LAND[0]+.32:
        mv=io((t-SPIN[1]+.05)/(WRITE[0][0]-SPIN[1]-.05)); P=pen_smooth(t)+[TX,TY]-BALL; P=lerp(np.array([x,y]),P,mv)
        v=(pen_smooth(t+.04)-pen_smooth(t-.04))/.08; tilt=-max(-.22,min(.22,v[0]*.03))*mv
        hop=.35*math.sin(math.pi*mv) if mv<1 else 0; l=cl((t-LAND[0])/.32); s=lerp(1.25,YC,cl((k2-.25)/.75))*(1+.12*spring(t-SPIN[1]+.1))
        if l>0: P=P+np.array([.35*l,RISE*math.sin(l*math.pi/2)])
        put(cards["yarn"],P[0],P[1]+hop,.78+l*.5,s*lerp(1,.9,l),ry=(k2*2*math.pi if k2<1 else 0)+l*l*math.pi/2,rz=tilt+.03*math.sin(t*22)*mv*(1-l),sx=1+.0*v[0],sy=1)
        last=P
    else: hide("yarn")
    # jump and land on the last letter
    t1=LAND[0]+.32
    if t>=t1:
        l=cl((t-t1)/(LAND[1]-t1)); p0=pen[-1][2][-1]+[TX+.35,TY+RISE]-BALL; X=lerp(p0[0],SITX,io(l)); Y=lerp(p0[1],SITY,l*l); q=spring(t-LAND[1],2.8,5.0) if l>=1 else 0
        br=.012*math.sin((t-LAND[1])*4.2)*io((t-LAND[1]-.8)/.5); sy=1-.16*q+br+(.06*(1-l) if l<1 else 0); b=min([abs(t-c) for c in (LAND[1]+.90,LAND[1]+1.80,LAND[1]+2.0)])<.065
        simg.image=SHUT if b else OPEN
        put(cards["sit"],X*out,(Y-(1-sy)*1.24*SITS)*out,(.50+.35*(1-l))*out+.02,out*lerp(1.0,SITS,l),ry=-(1-l)**1.5*math.pi/2,rz=.03*math.sin((t-LAND[1])*2.1)*io((t-LAND[1]-.6)/.5),sx=1+(1-sy)*.7,sy=sy)
    else: hide("sit")
    # heart
    h=t-HEART; hs=.50*max(0,back(h/.45,2.4)) if h>0 else 0; put(hm,(SITX+1.0)*out,(SITY+1.45+.10*math.sin(t*2.4))*out,.75*out+.02,hs*out*(1+.06*max(0,math.sin(t*8))**4),rz=-.2+.06*math.sin(t*2))
    # line
    _,s=pen_at(t); _,si=pen_at(t-.26); HEAD.default_value=s; INKPOS.default_value=si+(9 if si>pen[-1][1] else 0)
    line.hide_render=bool(t<WRITE[0][0]-.02 or out<.004); line.scale=(out,)*3; line.location=(TX*out,TY*out,.055*out)
    # confetti from the spin
    for o,an,r,sz in conf:
        c=(t-mid)/.62; e=1-(1-cl(c))**3; s=math.sin(math.pi*cl(c)**.7)*sz if 0<c<1 else 0
        put(o,x+math.cos(an)*(.9+r*e),y+math.sin(an)*(.9+r*e),.5,max(0,s),rz=an)
    # handle
    for i,(o,hx) in enumerate(handle):
        c=(t-HANDLE-i*.035)/.42; e=back(c,2.6); s=max(0,min(1.15,c*3))*out if c>0 else 0
        put(o,(hx+TX)*out,(TY-M["half"][1]-.62-(1-e)*.55)*out,.05*out+.35*(1-cl(c*1.4))*out,s,rx=(1-e)*1.6)
    # camera: slow push-in, tiny drift
    zz=19.4-.35*io(t/END); co.location=(.12*math.sin(t*.5),-.9+.06*math.sin(t*.4),zz); co.rotation_euler=(math.atan2(.9,zz),0,0)
if OUT: os.makedirs(OUT,exist_ok=True)
for f in range(F0,F1+1,STEP):
    if f>=NF: break
    frame(f); rd.filepath=os.path.join(OUT,f"f{f:05d}.png"); bpy.ops.render.render(write_still=True)
print("DONE",NF)
