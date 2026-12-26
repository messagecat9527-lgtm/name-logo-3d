# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy","scipy","shapely","opencv-python-headless","pillow"]
# ///
"""Name -> 3D sticker logo video.
  uv run make.py new <job folder> --name "message|from cats" [--handle @name]   start a job ("|" = new line)
  uv run make.py test <job>       small storyboard picture, about a minute. LOOK at it before rendering
  uv run make.py render <job>     full video -> <job>/logo.mp4
  uv run make.py prompts <job>    print the picture prompts, to make your own kitten and objects
  uv run make.py letters [out]    picture of every letter shape
Set BLENDER to the blender program if it is not found."""
import argparse, glob, json, math, os, shutil, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
KIT="A tiny real baby kitten, pale peach-ginger tabby and cream-white, about four weeks old, very fluffy, oversized round head that is half of its total height, low wide-set ears with pink inside, very large round nearly black eyes set wide apart, pink nose, very short stubby legs with round paws. No clothes, no collar."
BG="Cut-out photo for a die-cut sticker: the subject is alone on a flat pure white (#FFFFFF) background, no shadow, no floor line, no border, no text, white space on all sides. Soft frontal light. White fur is slightly creamy so it stands out from the background. Photorealistic, sharp, real fur, not a cartoon, not 3D."
REF="The attached picture (main) shows the exact kitten to use: same animal, same coat pattern, same face, same proportions."
PROMPTS={
 "main":f"Square image. {BG} {KIT} It stands facing the camera, mouth open in a small baby mew, head tilted a little, one front paw lifted as if waving hello.",
 "yarn":f"Square image. {BG} {REF} The kitten hugs a GIANT ball of pastel-pink wool yarn as big as itself. The ball is in front at the lower left, the kitten stands behind it to the right, front paws and chin on top. No loose yarn end.",
 "sit":f"Square image. {BG} {REF} The kitten sits upright, front paws together, looking into the lens, mouth open in a small mew, tail curled to one side, flat level bottom edge.",
 "blink":"Edit the attached picture (sit). Keep everything identical in position, size and fur. Change only the face: both eyes gently closed and the mouth closed in a small content smile.",
 "sleep":f"Square image. {BG} {REF} The kitten sleeps curled up like a warm bread bun, eyes closed, chin on paws.",
 "box":f"Square image. {BG} {REF} The kitten peeks out of a worn brown cardboard box without print: head and two front paws over the front edge.",
 "props":f"Landscape 3:2 image: SIX separate objects in a tidy 3 by 2 grid with wide white gaps, none touching. Top row: (1) a cream envelope with a red wax paw-print seal; (2) a pastel pink corded desk phone; (3) an open tin of sardines. Bottom row: (4) a red-and-white striped box of fries, no lettering; (5) a plush red heart pillow (this one also floats up at the end); (6) a glass milk bottle with a blue cap. {BG}"}
def blender():
    c=[os.environ.get("BLENDER"),shutil.which("blender"),"/Applications/Blender.app/Contents/MacOS/Blender",*sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"),reverse=True)]
    for x in c:
        if x and Path(x).exists(): return x
    sys.exit("Blender not found. Install it from blender.org or set BLENDER.")
def scene(job,*a): return subprocess.Popen([blender(),"-b","-P",str(HERE/"scene.py"),"--",str(job),*map(str,a)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
def wait(ps):
    for p in ps:
        o=p.communicate()[0]
        if "Traceback" in o or "DONE" not in o and "FRAMES" not in o: sys.exit("Blender failed:\n"+o[-2500:])
    return o
def prep(job):
    subprocess.run([sys.executable,str(HERE/"prep.py"),str(job)],check=True)
    return int(wait([scene(job,"info")]).split("FRAMES")[1].split()[0])
def test(job):
    from PIL import Image
    n=prep(job); out=job/"test"; shutil.rmtree(out,ignore_errors=True); step=math.ceil(n/24); a=[(i*step+step//2,n,step*3) for i in range(3)]
    wait([scene(job,f,l,s,out,34,24) for f,l,s in a])
    im=[Image.open(f).convert("RGB") for f in sorted(out.glob("*.png"))]; w,h=im[0].size; s=Image.new("RGB",(w*4,h*math.ceil(len(im)/4)))
    for i,x in enumerate(im): s.paste(x,(i%4*w,i//4*h))
    s.save(job/"storyboard.jpg",quality=88); print(f"{n} frames. Look at {job/'storyboard.jpg'}")
def render(job,procs):
    n=prep(job); out=job/"frames"; shutil.rmtree(out,ignore_errors=True); t=time.time()
    wait([scene(job,i,n,procs,out,100,64) for i in range(procs)])
    got=len(list(out.glob("*.png")))
    if got!=n: sys.exit(f"only {got} of {n} frames")
    cfg=json.loads((job/"logo.json").read_text(encoding="utf-8")); fps=cfg.get("fps",60); cut=round(cfg.get("skip_seconds",.66)*fps)
    subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(fps),"-start_number",str(cut),"-i",str(out/"f%05d.png"),"-c:v","libx264","-preset","slow","-crf","14","-pix_fmt","yuv420p","-vf","scale=out_color_matrix=bt709:out_range=tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-movflags","+faststart",str(job/"logo.mp4")],check=True)
    print(f"{job/'logo.mp4'}  {(n-cut)/fps:.1f} s, rendered in {(time.time()-t)/60:.1f} min")
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("cmd",choices=["new","test","render","prompts","letters"]); p.add_argument("job",nargs="?")
    p.add_argument("--name"); p.add_argument("--handle",default=""); p.add_argument("--procs",type=int,default=3,help="Blender processes at once (about 2 GB of GPU memory each)")
    a=p.parse_args()
    if a.cmd=="letters":
        import letters; f=a.job or "letters.png"; letters.picture(["abcdefghi","jklmnopqr","stuvwxyz","0123456789"],f); return print(f)
    if not a.job: p.error("which job folder?")
    job=Path(a.job).resolve()
    if a.cmd=="new":
        if not a.name: p.error("--name is needed")
        import letters; lines=[l.strip().lower() for l in a.name.split("|") if l.strip()]; letters.layout(lines)
        if (job/"logo.json").exists(): sys.exit(f"{job} already has a logo.json; edit it or pick a new folder")
        shutil.copytree(HERE/"art",job/"art",dirs_exist_ok=True)
        (job/"logo.json").write_text(json.dumps(dict(lines=lines,handle=a.handle,fps=60,size=[1920,1224],paper="F9E9E1",ink="3A2E2B",accent="F28FA8",skip_seconds=.66),indent=1),encoding="utf-8"); print(f"{job}: next, uv run make.py test \"{job}\"")
    elif a.cmd=="prompts":
        for k,v in PROMPTS.items(): print(f"### art/{k}.png\n{v}\n")
    elif a.cmd=="test": test(job)
    else: render(job,max(1,a.procs))
main()
