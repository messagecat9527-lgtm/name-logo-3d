"""Hand-drawn single-line cursive, a-z 0-9. Way-points: x-height 1, baseline 0. "C" = sharp turn, the pen stays down.
To change a letter edit its points, then: uv run make.py letters  (writes a picture of the whole alphabet)."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
C = "C"
BOWL = [(.02,.45),(.14,.84),(.38,1.0),(.60,.84,C),(.38,1.0),(.12,.78),(.04,.40),(.20,.03),(.42,.16),(.62,.95,C)]
LOOP = [(.04,.25),(.34,.90),(.46,1.60),(.34,1.92),(.18,1.50)]
UCUP = [(.04,.36),(.20,1.0,C),(.16,.40),(.32,.0),(.56,.25),(.68,1.0,C)]
G = {
 "a": (BOWL+[(.62,.30),(.76,.0),(.98,.18)],1.0),
 "b": (LOOP+[(.13,.50),(.26,.02),(.50,.08),(.62,.42),(.54,.80,C),(.68,.74),(.92,.90)],.88),
 "c": ([(.02,.45),(.14,.84),(.38,1.0),(.58,.82,C),(.38,1.0),(.12,.78),(.04,.40),(.24,.02),(.54,.04),(.78,.22)],.80),
 "d": (BOWL[:-1]+[(.60,.90),(.68,1.90,C),(.62,.90),(.63,.28),(.76,.0),(.98,.18)],1.0),
 "e": ([(.05,.36),(.32,.50),(.50,.80),(.32,1.0),(.09,.62),(.14,.16),(.40,.0),(.68,.17)],.72),
 "f": ([(.0,.12),(.34,.70),(.58,1.55),(.46,1.95),(.30,1.60),(.25,.5),(.23,-.55),(.34,-.92),(.50,-.62),(.36,-.04,C),(.52,.0),(.78,.3)],.74),
 "g": (BOWL+[(.62,.10),(.57,-.62),(.32,-.95),(.10,-.72),(.36,-.28),(.72,-.02),(.98,.2)],1.0),
 "h": (LOOP+[(.12,.0,C),(.16,.55),(.38,.98),(.57,.74),(.57,.25),(.69,.0),(.90,.16)],.93),
 "i": ([(.04,.36),(.24,1.0,C),(.21,.35),(.34,.0),(.60,.18)],.64),
 "j": ([(.04,.36),(.26,1.0,C),(.24,.10),(.20,-.62),(-.02,-.95),(-.22,-.72),(.04,-.28),(.38,-.02),(.62,.2)],.64),
 "k": (LOOP+[(.12,.0,C),(.16,.48),(.42,.98),(.60,.80),(.44,.54),(.20,.48,C),(.42,.40),(.56,.08),(.70,.0),(.92,.18)],.94),
 "l": ([(.04,.25),(.34,.90),(.48,1.60),(.36,1.92),(.20,1.50),(.16,.50),(.28,.0),(.58,.18)],.60),
 "m": ([(.10,1.0,C),(.10,.0,C),(.13,.55),(.34,.98),(.52,.74),(.52,.0,C),(.55,.55),(.76,.98),(.94,.74),(.94,.25),(1.06,.0),(1.26,.16)],1.30),
 "n": ([(.10,1.0,C),(.10,.0,C),(.13,.55),(.36,.98),(.55,.74),(.55,.25),(.67,.0),(.87,.16)],.91),
 "o": ([(.36,1.0,C),(.10,.78),(.06,.30),(.32,.0),(.62,.26),(.60,.76),(.36,1.0),(.50,.88),(.72,.85),(.94,.94)],.90),
 "p": ([(.06,.40),(.20,1.0,C),(.15,.0),(.10,-.92,C),(.14,.30),(.30,.88),(.52,.98),(.66,.60),(.52,.08),(.26,.08,C),(.50,.0),(.78,.04),(.98,.2)],1.0),
 "q": (BOWL+[(.62,.10),(.60,-.92,C),(.66,-.50),(.80,-.10),(1.0,.2)],1.0),
 "r": ([(.14,.98,C),(.14,.0,C),(.17,.55),(.36,.95),(.60,.92),(.82,.84),(1.06,.93)],.80),
 "s": ([(.16,.52),(.40,1.05,C),(.47,.68),(.58,.30),(.36,.0),(.06,.12,C),(.36,.0),(.62,.03),(.84,.2)],.84),
 "t": ([(.12,.42),(.32,1.0),(.40,1.62,C),(.32,.9),(.30,.25),(.44,.0),(.74,.17)],.76),
 "u": (UCUP+[(.66,.30),(.80,.0),(1.02,.18)],1.04),
 "v": ([(.04,.40),(.16,.98,C),(.26,.40),(.42,.0),(.62,.35),(.74,.98,C),(.82,.86),(.98,.84),(1.16,.93)],1.08),
 "w": (UCUP+[(.65,.40),(.80,.0),(1.02,.30),(1.12,.98,C),(1.20,.86),(1.36,.84),(1.54,.93)],1.46),
 "x": ([(.02,.78),(.18,.98),(.34,.55),(.50,.06),(.66,.0),(.88,.18)],.90),
 "y": (UCUP+[(.66,.10),(.60,-.62),(.36,-.95),(.14,-.72),(.40,-.28),(.76,-.02),(1.02,.2)],1.04),
 "z": ([(.10,.97,C),(.60,.97,C),(.06,.02,C),(.34,.0),(.58,.02),(.84,.18)],.86),
}
D = {  # digits are not joined to their neighbours
 "0": ([(.40,1.60),(.12,1.25),(.06,.60),(.28,.02),(.58,.28),(.70,1.0),(.58,1.50),(.40,1.60)],.86),
 "1": ([(.08,1.22),(.36,1.60,C),(.30,.0)],.58),
 "2": ([(.08,1.25),(.30,1.60),(.62,1.42),(.55,.90),(.06,.02,C),(.70,.02)],.86),
 "3": ([(.10,1.42),(.38,1.60),(.62,1.32),(.30,.88,C),(.64,.62),(.52,.10),(.24,.0),(.02,.22)],.80),
 "4": ([(.48,1.60),(.04,.52,C),(.76,.52)],.88),
 "5": ([(.68,1.58,C),(.24,1.58,C),(.14,.92,C),(.44,1.02),(.66,.60),(.46,.06),(.18,.0),(.0,.18)],.82),
 "6": ([(.60,1.55),(.22,1.05),(.06,.42),(.28,.0),(.60,.24),(.56,.70),(.30,.80),(.08,.48)],.80),
 "7": ([(.08,1.58,C),(.72,1.58,C),(.24,.0)],.82),
 "8": ([(.62,1.36),(.38,1.60),(.16,1.30),(.36,.92),(.58,.44),(.32,.0),(.06,.30),(.30,.80),(.58,1.14),(.62,1.36)],.80),
 "9": ([(.62,1.20),(.42,.82),(.14,1.05),(.24,1.52),(.56,1.52),(.64,1.10),(.50,.40),(.34,.0)],.80),
}
EXTRA = {"i":[[(.28,1.46),(.29,1.48)]],"j":[[(.30,1.46),(.31,1.48)]],"t":[[(.04,1.12),(.36,1.17),(.72,1.20)]],
         "x":[[(.70,.98),(.06,.02)]],"4":[[(.50,.92),(.42,.0)]]}
HIGH = set("orvwb")                       # these end at the top, so the next letter skips its low lead-in
LIFT = set("z")                           # these start with a pen lift
SLANT = .20
CHARS = "".join(G)+"".join(D)
def catmull(p):
    p=np.array(p,float)
    if len(p)==2: return np.linspace(p[0],p[1],40)
    q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); out=[]
    for i in range(len(p)-1):
        p0,p1,p2,p3=q[i:i+4]; e=lambda a,b:max(np.linalg.norm(b-a),1e-4)**.5
        t0=0;t1=t0+e(p0,p1);t2=t1+e(p1,p2);t3=t2+e(p2,p3); t=np.linspace(t1,t2,40,endpoint=False)[:,None]
        a1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1;a2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2;a3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
        b1=(t2-t)/(t2-t0)*a1+(t-t0)/(t2-t0)*a2;b2=(t3-t)/(t3-t1)*a2+(t-t1)/(t3-t1)*a3
        out.append((t2-t)/(t2-t1)*b1+(t-t1)/(t2-t1)*b2)
    return np.vstack(out+[p[-1:]])
def resample(p,ds=.025):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; n=max(int(d[-1]/ds),4)
    u=np.linspace(0,d[-1],n+1); return np.c_[np.interp(u,d,p[:,0]),np.interp(u,d,p[:,1])]
def smooth(p,s=3.0):
    p=resample(p)
    if len(p)<=16: return p
    a,b=p[0],p[-1]; q=np.vstack([2*a-p[1:16][::-1],p,2*b-p[-16:-1][::-1]])
    q=gaussian_filter1d(q,s,axis=0)[15:-15]; q[0],q[-1]=a,b
    return resample(q)
def word(w,x0=0.,y0=0.):
    """-> (strokes, extras, width, x of the top of the last character). A stroke is a list of pieces split at sharp turns."""
    x=0.; runs=[[]]; extras=[]; prev=""; tops=[]
    w=w.lower()
    for n,ch in enumerate(w):
        if ch in D:
            g,adv=D[ch]; x+=.10 if prev and prev not in D else 0
            runs+=[[(p[0]+x,)+tuple(p[1:]) for p in g],[]]
        elif ch in G:
            g,adv=G[ch]
            if ch=="r" and w[n+1:n+2] not in G: g=g[:-1]          # no long tail at the end of a word
            if ch in LIFT: runs+=[[]]
            if prev in HIGH and runs[-1] and g[0][1]<.6: g=g[1:]
            runs[-1]+=[(p[0]+x,)+tuple(p[1:]) for p in g]
        else: raise SystemExit(f"no letter shape for {ch!r}; available: {CHARS}")
        extras+=[[(px+x,py) for px,py in e] for e in EXTRA.get(ch,[])]
        body=[p for p in g if p[0]>=-.3]; t=max(body,key=lambda p:(round(p[1],1),p[0])); tops=[t[0]+x,t[1]]
        x+=adv; prev=ch
    f=lambda q:np.c_[q[:,0]+SLANT*q[:,1]+x0,q[:,1]+y0]; strokes=[]
    for r in runs:
        if not r: continue
        pieces=[];cur=[]
        for i,p in enumerate(r):
            cur.append(p[:2])
            if len(p)>2 and 0<i<len(r)-1: pieces.append(cur);cur=[p[:2]]
        pieces.append(cur); strokes.append([f(smooth(catmull(c))) for c in pieces])
    seat=(tops[0]+SLANT*tops[1]+x0,tops[1]+y0)
    return strokes,[[f(catmull(e) if len(e)==2 and abs(e[0][0]-e[1][0])<.05 else smooth(catmull(e)))] for e in extras],x,seat
def layout(lines,pitch=2.55,gap=.42):
    """lines = ["message","from cats"] -> centred pen strokes in writing order + the seat (top of the last character)"""
    rows=[]
    for n,l in enumerate(lines):
        x=0.; st=[]; ex=[]
        for w in l.split():
            a,e,adv,seat=word(w,x,-n*pitch); st+=a; ex+=e; x+=adv+gap
        rows.append(st+ex)
    # the last line must stick out to the right of the line above, so the character has room to sit
    xs=lambda r:np.concatenate([p[:,0] for s in r for p in s])
    if len(rows)>1:
        d=max(0,xs(rows[-2]).max()+.95-seat[0]); half=d*.5
        rows[-1]=[[p+[d-half,0] for p in s] for s in rows[-1]]; rows[:-1]=[[[p-[half,0] for p in s] for s in r] for r in rows[:-1]]; seat=(seat[0]+d-half,seat[1])
    S=[s for r in rows for s in r]; al=np.vstack([p for s in S for p in s]); c=(al.min(0)+al.max(0))/2
    return [[p-c for p in s] for s in S],(seat[0]-c[0],seat[1]-c[1]),al.max(0)-al.min(0)
def picture(lines,path,k=90):
    import cv2
    S,seat,wh=layout(lines); w,h=int(wh[0]*k+120),int(wh[1]*k+120); im=np.full((h,w,3),255,np.uint8)
    for s in S:
        for p in s: cv2.polylines(im,[np.int32((p*[1,-1]*k+[w/2,h/2])*16)],False,(43,46,58),max(2,int(.17*k)),cv2.LINE_AA,4)
    cv2.circle(im,(int(seat[0]*k+w/2),int(h/2-seat[1]*k)),7,(80,80,240),-1); cv2.imwrite(str(path),im)
