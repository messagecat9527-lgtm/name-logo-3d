"""<job>/art/* on white -> puffy die-cut sticker meshes, pen strokes and the text layout, all in <job>/build. Called by make.py."""
import numpy as np, cv2, json, sys, shapely
from pathlib import Path
from scipy.ndimage import binary_fill_holes, gaussian_filter, distance_transform_edt, map_coordinates
from scipy.spatial import Delaunay
from shapely.geometry import Polygon, LineString, MultiPolygon
from shapely.ops import unary_union
import letters
D=Path(sys.argv[1]).resolve(); CFG=json.loads((D/"logo.json").read_text(encoding="utf-8")); OUT=D/"build"; OUT.mkdir(exist_ok=True)
def art(n):
    for e in (".png",".jpg",".jpeg",".webp"):
        if (D/"art"/(n+e)).exists():
            return cv2.imdecode(np.fromfile(str(D/"art"/(n+e)),np.uint8),cv2.IMREAD_COLOR)
    raise SystemExit(f"missing picture: {D/'art'/n}.png")
def save(p,im): cv2.imencode(".png",im)[1].tofile(str(p))
BORDER=.10; RIM=.075
PEN=any((D/"art"/("pen"+e)).exists() for e in (".png",".jpg",".jpeg",".webp"))      # art/pen = a tool with a tip, art/yarn = a ball
def cell(c,r): return (c/3,r/2)                                    # props = one 3x2 sheet of objects
# name: (file, crop, world size of the longer side, puff)
ST={"main":("main",None,3.7,.30),"yarn":("pen" if PEN else "yarn",None,2.35,.24),"sit":("sit",None,2.55,.24),"sleep":("sleep",None,2.25,.24),"box":("box",None,2.2,.20),
 "p1":("props",cell(0,0),1.9,.05),"p2":("props",cell(1,0),1.75,.16),"p3":("props",cell(2,0),1.9,.10),
 "p4":("props",cell(0,1),1.9,.14),"p5":("props",cell(1,1),1.45,.26),"p6":("props",cell(2,1),2.0,.16)}
def big(p): return max(p.geoms,key=lambda g:g.area) if isinstance(p,MultiPolygon) else p
def ring(p,ds): 
    r=p.exterior; n=max(int(r.length/ds),8); return np.array([r.interpolate(i/n,normalized=True).coords[0] for i in range(n)])
def mesh(outer,height,grid=.045):
    """outer = shapely polygon; height(xy) = puff on top of the rounded rim -> verts, tris (front only)"""
    outer=Polygon(outer.exterior)
    pts=[ring(outer,.035)]; lev=[0]
    for d in (.012,.035,RIM): 
        q=outer.buffer(-d); 
        for g in getattr(q,"geoms",[q]):
            if g.area>.002: pts.append(ring(g,.035)); lev.append(d)
    core=outer.buffer(-RIM-.02); x0,y0,x1,y1=outer.bounds
    gx,gy=np.meshgrid(np.arange(x0,x1,grid),np.arange(y0,y1,grid*.866)); gx[1::2]+=grid/2
    g=np.c_[gx.ravel(),gy.ravel()]; pts.append(g[shapely.contains_xy(core,g[:,0],g[:,1])])
    P=np.vstack(pts); T=Delaunay(P).simplices; c=P[T].mean(1); T=T[shapely.contains_xy(outer,c[:,0],c[:,1])]
    a,b,cc=P[T[:,0]],P[T[:,1]],P[T[:,2]]; ar=(b[:,0]-a[:,0])*(cc[:,1]-a[:,1])-(b[:,1]-a[:,1])*(cc[:,0]-a[:,0])
    T=T[abs(ar)>1e-7]; ar=ar[abs(ar)>1e-7]; T[ar<0]=T[ar<0][:,::-1]
    d=shapely.distance(outer.exterior,shapely.points(P)); d=np.minimum(d,RIM)
    z=np.sqrt(np.maximum(RIM**2-(RIM-d)**2,0))+height(P)*(d>=RIM*.99)
    return np.c_[P,z],T,len(pts[0])
def photo(name,file,crop,size,puff):
    im=art(file)
    if crop: h,w=im.shape[:2]; x,y=round(crop[0]*w),round(crop[1]*h); im=im[y:y+h//2,x:x+w//3]
    im=cv2.copyMakeBorder(im,60,60,60,60,cv2.BORDER_CONSTANT,value=(255,255,255))
    f=im.astype(np.float32); m=(f.min(2)<236)
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
    n,l,s,_=cv2.connectedComponentsWithStats(m); m=binary_fill_holes(l==1+s[1:,4].argmax())
    m=gaussian_filter(m.astype(float),im.shape[0]/220)>.5
    ys,xs=np.where(m); bb=(xs.min(),ys.min(),xs.max(),ys.max()); k=size/max(bb[2]-bb[0],bb[3]-bb[1]); cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(cs,key=cv2.contourArea)[:,0].astype(float)
    sil=Polygon(np.c_[(c[:,0]-cx)*k,-(c[:,1]-cy)*k]).buffer(0)
    out=big(sil.buffer(BORDER+.12).buffer(-.12)).simplify(.004)       # close narrow gaps, like a real die line
    dist=distance_transform_edt(m)*k; R=.34*min(1,size/2.4)
    hh=np.sqrt(np.clip(1-(1-np.clip(dist/R,0,1))**2,0,1))*puff; hh=gaussian_filter(hh,.045/k)
    H=lambda P: map_coordinates(hh,[cy-P[:,1]/k,cx+P[:,0]/k],order=1,mode="nearest")
    V,T,nb=mesh(out,H)
    h,w=im.shape[:2]; uv=np.c_[(V[:,0]/k+cx+.5)/w,1-(cy-V[:,1]/k+.5)/h]
    save(OUT/f"{name}.png",np.clip(f*255/250,0,255).astype(np.uint8))
    np.savez(OUT/f"{name}.npz",v=V,t=T,nb=nb,uv=uv); print(name,im.shape,len(V),[round(b,2) for b in out.bounds])
    return dict(cx=cx,cy=cy,k=k)
for n,a in ST.items(): photo(n,*a)
# strokes and where everything goes. The camera sees about 13.4 x 8.5 units.
S,seat,wh=letters.layout(CFG["lines"]); _d=CFG.get("seat_shift",[0,0]); seat=(seat[0]+_d[0],seat[1]+_d[1])   # letter units: right, up
TS=min(9.4/wh[0],5.5/wh[1],1.75); HERO=float(np.clip(.80*TS,.80,1.15)); HEROH=2.76*HERO; HANDLE=bool(CFG.get("handle"))
seat=(seat[0]*TS,seat[1]*TS); W,H=wh[0]*TS/2,wh[1]*TS/2
right=max(W,seat[0]+.35+1.0*HERO+.5); top=max(H-.5*TS+1.8*HERO/.9,seat[1]+HEROH+.1); bottom=-H-(1.0 if HANDLE else 0)
if top-bottom>7.9: k=7.9/(top-bottom); TS*=k; W*=k; H*=k; seat=(seat[0]*k,seat[1]*k); right=max(W,seat[0]+.35+HERO+.5); top=max(H-.5*TS+1.8*HERO/.9,seat[1]+HEROH+.1); bottom=-H-(1.0 if HANDLE else 0)
meta=dict(ts=TS,tx=(W-right)/2,ty=-(top+bottom)/2-.05,seat=seat,hero=HERO,half=[W,H],pen=PEN,cfg=CFG)
np.savez(OUT/"strokes.npz",**{f"{i}_{j}":p for i,s in enumerate(S) for j,p in enumerate(s)})
# lettering sticker for the opening
k=min(3.9/wh[0],2.3/wh[1],.75); meta["mini"]=k
u=unary_union([LineString(p*k).buffer(.085*k+BORDER) for s in S for p in s]); u=big(u.buffer(.30).buffer(-.30)).simplify(.004)
V,T,nb=mesh(u,lambda P:np.zeros(len(P))); np.savez(OUT/"script.npz",v=V,t=T,nb=nb,uv=np.zeros((len(V),2)))
json.dump(meta,open(OUT/"meta.json","w"))
# closed-eyes texture: only the face region of blink.png, aligned to sit.png
if True:
    A=art("sit"); B=cv2.resize(art("blink"),A.shape[1::-1])
    g=lambda i:cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    W=np.eye(2,3,dtype=np.float32); msk=np.full(A.shape[:2],255,np.uint8); msk[250:560,280:1000]=0
    try: cc,W=cv2.findTransformECC(g(A),g(B),W,cv2.MOTION_AFFINE,(3,200,1e-6),msk,5); print("blink align",cc,W.round(3).tolist())
    except cv2.error as e: print("ECC failed",e)
    B=cv2.warpAffine(B,W,A.shape[1::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255))
    B=cv2.copyMakeBorder(B,60,60,60,60,cv2.BORDER_CONSTANT,value=(255,255,255)); save(OUT/"blink.png",np.clip(B.astype(np.float32)*255/250,0,255).astype(np.uint8))
