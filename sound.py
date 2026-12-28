"""<job>/build/timing.json (written by scene.py) -> <job>/sound.wav, in step with the picture. Called by make.py.
Every sound is made here from sines and noise: no samples, no downloads, nothing to license."""
import json, math, random, re, subprocess
import numpy as np
from pathlib import Path
from scipy.signal import stft, istft, fftconvolve, butter, sosfiltfilt
from scipy.io import wavfile
SR=48000
# what the name is written in -> what writing sounds like. logo.json "write_sound" picks another one
WRITING={"paint":"brush","icing":"squish","neon":"hum","pearls":"beads","metal":"nib","candy":"glass","rainbow":"crayon","yarn":"soft"}
SOUNDS=sorted({*WRITING.values(),"pour"})
tt=lambda d:np.arange(max(1,int(d*SR)))/SR
hz=lambda n:440*2**((n-69)/12)
def fade(x,a=.004,b=.02):
    a,b=min(int(a*SR),len(x)//2),min(int(b*SR),len(x)//2); x=x.copy()
    if a: x[:a]*=np.linspace(0,1,a)
    if b: x[-b:]*=np.linspace(1,0,b)
    return x
def hiss(rng,d,centre,width,gain=lambda t:1+0*t):
    """noise around a moving pitch: centre(t) in Hz, width in octaves"""
    n=int(d*SR); f,t,Z=stft(rng.standard_normal(n+2048),SR,nperseg=1024); c=np.broadcast_to(np.asarray(centre(t),float),t.shape)
    Z*=np.exp(-.5*((np.log2(np.maximum(f,20))[:,None]-np.log2(c)[None])/width)**2); x=istft(Z,SR,nperseg=1024)[1][:n]; x=np.pad(x,(0,n-len(x)))
    return x/(np.sqrt(np.mean(x*x))+1e-9)*.2*np.broadcast_to(gain(tt(d)[:n]),n)
def sweep(f): return np.sin(2*math.pi*np.cumsum(f)/SR)
def pop(p,d=.22): t=tt(d); return fade(sweep(p*(.8+.25*(1-np.exp(-t*30))))*np.exp(-t*20),.012,.05)      # round, no click
def bell(p,d=1.1,bright=1.):       # soft chime
    t=tt(d); return fade(sum(a*np.sin(2*math.pi*p*k*t)*np.exp(-t*q) for k,a,q in ((1,1,4.2),(2,.32*bright,7),(3.01,.16*bright,11),(5.4,.07*bright,20))),.018,.15)
def wood(p,d=.35): t=tt(d); return fade((np.sin(2*math.pi*p*t)*np.exp(-t*13)+.35*np.sin(2*math.pi*p*3.93*t)*np.exp(-t*38)),.002)      # marimba
def thud(d=.4): t=tt(d); return fade(sweep(70+45*np.exp(-t*18))*np.exp(-t*10),.015,.08)
def boing(p,d=.55): t=tt(d); return fade(sweep(p*(1+.22*np.exp(-t*5)*np.sin(2*math.pi*2.8*t*2)))*np.exp(-t*7.5),.004)
class Mix:
    def __init__(s,d): s.n=int(d*SR); s.b=np.zeros((s.n,2))
    def add(s,t,x,vol,pan=0.):
        """pan -1 left .. 1 right"""
        i=int(t*SR)
        if i<0: x=x[-i:]; i=0
        x=x[:max(0,s.n-i)]; a=(max(-1,min(1,pan))*.6+1)*math.pi/4; s.b[i:i+len(x)]+=x[:,None]*vol*np.array([math.cos(a),math.sin(a)])*1.414
def writing(m,rng,kind,T,scale):
    """one sound under the whole name; louder while the pen is down"""
    a,b=T["write"][0][0],T["write"][-1][1]; d=b-a+.12; t=tt(d); g=np.zeros(len(t)); x=np.zeros(len(t))
    for (p,q),(x0,x1) in zip(T["write"],T["write_x"]): k=(t+a>=p)&(t+a<=q+.03); g[k]=1; x[k]=np.interp(t[k]+a,[p,q],[x0,x1])
    s=int(.22*SR); w=np.hanning(s); w/=w.sum(); g=np.convolve(g,w,"same"); at=lambda c:np.interp(c,t,g)
    pan=float(np.mean(x[g>.5])) if (g>.5).any() else 0; put=lambda y,v:m.add(a,y[:len(t)]*g[:len(y)],v,pan*.5)
    wob=lambda r,lo:lo+(1-lo)*(.5+.5*np.sin(2*math.pi*r*t+2*np.sin(2*math.pi*.7*t)))      # hand movement
    each=lambda rate:[c for c in np.cumsum(rng.exponential(1/rate,int(d*rate*2)+4)) if c<d and at(c)>.5]
    X=lambda c:float(np.interp(c,t,x))
    if kind=="pour":
        put(hiss(rng,d,lambda t:620+90*np.sin(2.2*t),.55)*wob(1.3,.8),.34)
        for c in each(11): p=rng.uniform(300,620); e=rng.uniform(.06,.12); u=tt(e); m.add(a+c,fade(sweep(p*(1+.35*u/e))*np.exp(-u*3/e),.012,.03),rng.uniform(.03,.08),X(c)*.5)
    elif kind=="brush": put(hiss(rng,d,lambda t:1700+500*np.sin(9*t),.8)*wob(5.2,.35),.34); put(hiss(rng,d,lambda t:420+0*t,.6),.12)
    elif kind=="soft": put(hiss(rng,d,lambda t:750+200*np.sin(7*t),.7)*wob(6.5,.3),.34)
    elif kind=="nib":
        put(hiss(rng,d,lambda t:4300+900*np.sin(11*t),.45)*wob(8,.2),.24)
        for c in each(5): m.add(a+c,bell(hz(scale(rng.integers(12,17))),.35,1.6),.035,X(c))
    elif kind=="crayon": put(hiss(rng,d,lambda t:2400+600*np.sin(8*t),.55)*wob(7,.15)*(.6+.4*np.abs(rng.standard_normal(len(t)))),.32)
    elif kind=="squish":
        put(hiss(rng,d,lambda t:520+260*np.sin(6*t),.5)*wob(4,.3),.42)
        for c in each(9): m.add(a+c,pop(rng.uniform(220,420),.09),.09,X(c))
    elif kind=="hum":
        put(sum(np.sin(2*math.pi*f*t)*v for f,v in ((110,.5),(220,.35),(330,.2),(660,.1)))*wob(9,.75),.16)
        for c in each(8): m.add(a+c,fade(hiss(rng,.03,lambda t:5200+0*t,.6),.001,.015),.35,X(c))
    elif kind in ("beads","glass"):
        k=0
        for c in np.arange(0,d,.085 if kind=="beads" else .12):
            if at(c)>.5: m.add(a+c,bell(hz(scale(10+[0,2,1,3,2,4][k%6])),.4,.7) if kind=="glass" else wood(hz(scale(11+k%4)+12),.12),.05 if kind=="glass" else .13,X(c)); k+=1
        put(hiss(rng,d,lambda t:2600+0*t,.6)*wob(6,.3),.07)
def build(job):
    T=json.loads((job/"build"/"timing.json").read_text(encoding="utf-8")); cfg=json.loads((job/"logo.json").read_text(encoding="utf-8")); seed=int(cfg.get("seed",4)); rng=np.random.default_rng(seed); r=random.Random(seed)
    kind=cfg.get("write_sound") or WRITING.get(cfg.get("line","yarn"),"brush")
    if kind not in SOUNDS: raise SystemExit(f"\"write_sound\" must be one of: {', '.join(SOUNDS)}")
    key=60+r.choice((-3,-1,0,2,4)); scale=lambda i:key+12*(int(i)//5)+(0,2,4,7,9)[int(i)%5]      # major pentatonic: nothing can clash
    E=T["end"]; cut=T["cut"]; land=T["land"][1]; fx=Mix(E+1); mu=Mix(E+1); W=6.7      # W = half the picture, for left and right
    # few sounds, one at a time, soft edges, all about equally loud
    t0=max(cut+.05,T["pop"][0]+.3); st=sorted(T["stickers"],key=lambda s:s[0])[::2]
    for i,(x,dl) in enumerate(st): fx.add(t0+i*.10,pop(hz(scale(3+i))),.17,x/W*.6)
    fx.add(sum(T["spin"])/2-.02,pop(hz(scale(5)),.3),.19)
    wr=Mix(E+1); writing(wr,rng,kind,T,scale); fx.b+=wr.b*.42
    sx=T["seat_x"]/W*.6; fx.add(land-.01,thud(),.15,sx*.5); fx.add(land,bell(hz(scale(8)),1.8,.25),.10,sx)
    for i in range(2): fx.add(T["heart"]+.06+i*.18,bell(hz(scale(10+i*2)),1.8,.25),.075,sx)
    # music box: counted back from the landing, so the last chord falls on it
    if cfg.get("music",False):
        beat=60/r.choice((104,108,112,116)); chords=((0,4,7),(9,12,16),(5,9,12),(7,11,14)); n=int((land-cut)/beat); pat=r.choice(((0,1,2,1),(0,2,1,2),(2,1,0,1)))
        for i in range(-n,0):
            ch=chords[(i//4)%4]; at=land+i*beat; root=key+ch[0]-12
            mu.add(at,bell(hz(key+12+ch[pat[i%4]]),1.0,.6),.105,(-1)**i*.3)
            if i%2==0: mu.add(at+beat/2,bell(hz(key+12+ch[pat[(i+2)%4]]),.8,.5),.06,(-1)**(i//2)*.4)
            if i%4==0: u=tt(4*beat); mu.add(at,fade(np.sin(2*math.pi*hz(root)*u)*np.exp(-u*1.1),.02,.2),.13)
        for i,q in enumerate((0,4,7,12,16)): mu.add(land+i*.05,bell(hz(key+q+(12 if i else 0)),2.4,.7),.12,(i-2)*.25)
        u=tt(2.3); mu.add(land,fade(np.sin(2*math.pi*hz(key-12)*u)*np.exp(-u*1.2),.02,.3),.16)
    # small room, then out at the end of the picture
    x=fx.b+mu.b; u=tt(.8); ir=rng.standard_normal((len(u),2))*np.exp(-u*7.5)[:,None]; ir/=np.sqrt((ir**2).sum(0)); x=x+.09*fftconvolve(x,ir,axes=0)[:len(x)]; x=sosfiltfilt(butter(2,5000,fs=SR,output="sos"),x,axis=0)
    i=round(cut*SR); x=x[i:i+round((T["frames"]/T["fps"]-cut)*SR)].copy(); e=int(.06*SR); x[-e:]*=np.linspace(1,0,e)[:,None]; x[:96]*=np.linspace(0,1,96)[:,None]
    out=job/"sound.wav"; save=lambda y:wavfile.write(out,SR,(np.clip(y,-1,1)*32767).astype(np.int16))
    x*=.5/np.abs(x).max(); save(x)      # quiet and never squashed: the peak stays at -6 dB or lower
    x*=min(1,10**((float(cfg.get("loudness",-26))-loudness(out))/20)); save(x)
    return out,kind
def loudness(f):
    """LUFS, the way players measure it"""
    o=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",str(f),"-af","ebur128","-f","null","-"],capture_output=True,text=True,encoding="utf-8",errors="replace").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS",o)[-1])
