# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy","scipy","shapely","opencv-python-headless","pillow"]
# ///
"""Name -> 3D sticker logo video.
  uv run make.py new <job folder> --name "message|from cats" [--handle @name] [--who "the character"] [--example kitten]   start a job ("|" = new line)
  uv run make.py test <job>       small storyboard picture, about a minute. LOOK at it before rendering
  uv run make.py render <job>     full video with sound -> <job>/logo.mp4
  uv run make.py sound <job>      only make the sound again and put it into the finished logo.mp4, a few seconds
  uv run make.py prompts <job>    write the picture prompts for your character to <job>/prompts
  uv run make.py letters [out]    picture of every letter shape
Set BLENDER to the blender program if it is not found."""
import argparse, glob, json, math, os, random, shutil, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
BG="Art for a die-cut sticker: the subject is alone on a flat pure white (#FFFFFF) background, no shadow, no floor line, no border, no text, white space on all sides. White parts are slightly creamy so they stand out from the background."
PHOTO="Photorealistic cut-out photo, soft frontal light, sharp, not a cartoon, not a 3D render."
PROPS=["a cream envelope with a red wax seal","a pastel pink corded desk phone","a small potted plant","a red-and-white striped box of fries, no lettering","a plush red heart pillow","a glass milk bottle with a blue cap"]
# what the name is written in -> the tool the character holds. "yarn" is a ball, everything else has a tip
LINES={"yarn":None,"paint":"a giant paintbrush as long as its body, bristles dipped in paint of colour #{c}","icing":"a giant cone-shaped piping bag filled with cream of colour #{c}, metal nozzle at the thin end",
 "neon":"a giant glowing marker pen of colour #{c}","pearls":"a giant magic wand as long as its body with one large shiny pearl at the thin end","metal":"a giant fountain pen of polished metal, colour #{c}",
 "candy":"a giant round lollipop on a long white stick; the end of the stick is the writing tip and the candy is at the top","rainbow":"a giant chunky wax crayon with rainbow stripes, as long as its body"}
def prompts(cfg):
    """who = the character, style = how it is drawn, props = six objects; all three come from logo.json"""
    who=cfg.get("who") or sys.exit("logo.json needs \"who\": one or two sentences about the character"); st=cfg.get("style") or PHOTO; pr=cfg.get("props") or PROPS
    if len(pr)!=6: sys.exit("\"props\" needs exactly six objects")
    ref="The FIRST attached picture shows the exact character to use: same face, same hair or coat, same clothes, same colours, same proportions, same picture style."
    q=f"Generate a square image, 1254x1254. {BG} {st}"
    line=cfg.get("line","yarn"); c=cfg.get("accent","F28FA8")
    if line not in LINES: sys.exit(f"\"line\" must be one of: {', '.join(LINES)}")
    tool=cfg.get("pen") or LINES[line]
    return {
     "main":f"{q} {who} Full body, standing, facing the viewer with a happy open mouth, head tilted a little, one hand (or front paw) raised, waving hello.",
     **({"pen":f"{q} {ref} The character holds {tool.format(c=c)}. It writes with it like with a pen: the tool points diagonally down to the lower left, and its writing tip is the lowest and leftmost point of the whole picture. The character is at the upper right and holds the tool with both hands (or paws). Nothing else hangs below it. No drawn line, no drips."} if tool else
     {"yarn":f"{q} {ref} The character hugs a GIANT ball of wool yarn as big as itself, yarn colour #{c}. The ball is in front at the lower left and fills about 60 percent of the width; the character stands behind it to the right, arms and chin resting on top. No loose yarn end."}),
     "sit":f"{q} {ref} The character sits upright facing the viewer, compact pose, happy open mouth, flat level bottom edge, nothing hanging below it.",
     "blink":"Edit the attached picture. Keep everything identical in position, size, clothes and style. Change only the face: both eyes gently closed and the mouth closed in a small content smile. Square image, same framing.",
     "sleep":f"{q} {ref} The character naps curled up in a compact round shape, eyes closed, head on its arms.",
     "box":f"{q} {ref} {cfg.get('box') or 'The character peeks out of a plain brown cardboard box without print: head and both hands (or paws) over the front edge.'}",
     "props":f"Generate a landscape 3:2 image, 1536x1024: SIX separate objects in a tidy 3 by 2 grid with wide white gaps, each centered in its cell, none touching. Top row: (1) {pr[0]}; (2) {pr[1]}; (3) {pr[2]}. Bottom row: (4) {pr[3]}; (5) {pr[4]}; (6) {pr[5]}. {st} {BG}"}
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
    return info(job)
def info(job): return int(wait([scene(job,"info")]).split("FRAMES")[1].split()[0])
def sound(job):
    """sound.wav from the clock in build/timing.json, then into logo.mp4; the picture is copied, not encoded again"""
    import sound as snd
    v=job/"logo.mp4"; wav,kind=snd.build(job); tmp=job/"logo_with_sound.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(v),"-i",str(wav),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","256k","-movflags","+faststart",str(tmp)],check=True)
    os.replace(tmp,v); print(f"sound: {kind}, {wav}")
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
    if cfg.get("sound",True): sound(job)
    print(f"{job/'logo.mp4'}  {(n-cut)/fps:.1f} s, rendered in {(time.time()-t)/60:.1f} min")
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("cmd",choices=["new","test","render","sound","prompts","letters"]); p.add_argument("job",nargs="?")
    p.add_argument("--name"); p.add_argument("--handle",default=""); p.add_argument("--who",default="",help="the character, in one or two sentences"); p.add_argument("--example",default="",help="use ready pictures from examples/, e.g. kitten"); p.add_argument("--line",choices=[*LINES,"random"],help="what the name is written in (needed for new); choose what fits the character"); p.add_argument("--procs",type=int,default=3,help="Blender processes at once (about 2 GB of GPU memory each)")
    a=p.parse_args()
    if a.cmd=="letters":
        import letters; f=a.job or "letters.png"; letters.picture(["abcdefghi","jklmnopqr","stuvwxyz","0123456789"],f); return print(f)
    if not a.job: p.error("which job folder?")
    job=Path(a.job).resolve()
    if a.cmd=="new":
        if not a.name: p.error("--name is needed")
        a.line=a.line or ("yarn" if a.example else p.error(f"--line is needed: {', '.join(LINES)}. Choose what fits the character; yarn is for cats and knitted things"))
        if a.line=="random":           # not yarn, and not what the neighbouring logos already use
            used={json.loads(f.read_text(encoding="utf-8")).get("line","yarn") for f in job.parent.glob("*/logo.json")}; pool=[x for x in LINES if x!="yarn"]; a.line=random.choice([x for x in pool if x not in used] or pool); print("written in:",a.line)
        import letters; lines=[l.strip().lower() for l in a.name.split("|") if l.strip()]; letters.layout(lines)
        if (job/"logo.json").exists(): sys.exit(f"{job} already has a logo.json; edit it or pick a new folder")
        ex=HERE/"examples"/a.example
        if a.example and not ex.is_dir(): sys.exit(f"no example {a.example!r}; there is: {', '.join(x.name for x in (HERE/'examples').iterdir())}")
        (job/"art").mkdir(parents=True,exist_ok=True)
        if a.example: shutil.copytree(ex,job/"art",dirs_exist_ok=True)
        (job/"logo.json").write_text(json.dumps(dict(lines=lines,handle=a.handle,who=a.who,line=a.line,seed=random.randrange(10000),style=PHOTO,props=PROPS,fps=60,size=[1920,1224],paper="F9E9E1",ink="3A2E2B",accent="F28FA8",skip_seconds=.66),indent=1,ensure_ascii=False),encoding="utf-8"); print(f"{job}: next, uv run make.py {'test' if a.example else 'prompts'} \"{job}\"")
    elif a.cmd=="prompts":
        out=job/"prompts"; out.mkdir(exist_ok=True)
        for k,v in prompts(json.loads((job/"logo.json").read_text(encoding="utf-8"))).items(): (out/f"{k}.txt").write_text(v,encoding="utf-8"); print(f"### {k} -> art/{k}.png\n{v}\n")
    elif a.cmd=="test": test(job)
    elif a.cmd=="sound":
        if not (job/"logo.mp4").exists(): sys.exit("no logo.mp4 yet, run render first")
        info(job); sound(job)
    else: render(job,max(1,a.procs))
main()
