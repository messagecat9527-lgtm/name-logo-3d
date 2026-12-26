---
name: name-logo-3d
description: Turn a name into a cute 3D logo video. Photo stickers of a kitten burst out, then the kitten writes the name in yarn and sits on the last letter. Headless Blender, no video AI. Use when the user says "turn my name into a logo", "3D logo video", "logo animation", "make the cat write <name>", "把名字做成 3D logo", "小猫写名字", or gives a name or handle and wants a logo clip.
---

# name-logo-3d

Needs [uv](https://docs.astral.sh/uv/), ffmpeg and Blender (tested with 5.2). A GPU makes it much faster. Python packages install themselves.

```bash
cd <this skill folder>
uv run make.py new  <job folder> --name "message|from cats" --handle @messagefromcats
uv run make.py test   <job folder>    # storyboard.jpg, under a minute on a fast GPU
uv run make.py render <job folder>    # logo.mp4, 1920x1224, 60 fps, no sound
```

1. **new**: `|` starts a new line. Letters a-z and digits only, shown in lower case. Long names look best on two lines, with the shorter part first. `--handle` is the small line at the bottom and is optional.
2. **test**: open `storyboard.jpg` and look. The name must be easy to read, and nothing may be cut off or cover the letters. Never skip this.
3. **render**: about 8 minutes on an RTX 5090. It runs 3 Blender processes; use `--procs 1` on a small GPU. For a quick draft set `"fps": 30, "size": [960, 612]` in `logo.json`.

`logo.json` also holds the colours (`paper`, `ink`, `accent`) and `skip_seconds`, which cuts the empty start so the video cover is not blank.

## Use another animal or other objects

The kitten in `art/` is AI-made and is the default. To replace it, run `uv run make.py prompts <job>`, make the pictures with any image tool and save them in `<job>/art/` under the same names (png, jpg or webp).

- `main` first. Attach it as the reference for every other pose, so it stays the same animal.
- `yarn`: the ball must sit at the lower left with the animal behind it on the right, because the ball follows the pen.
- `blink` is an edit of `sit` with the eyes closed.
- `props` is one 3x2 sheet. Number 5 (bottom middle) also floats up at the end, so a heart fits there.
- The background must be plain white. There is no cut-out step: white melts into the sticker border.

## How it works

- `letters.py`: every letter is a hand-drawn centre line, not a font. Edit the points to change a shape, then check with `uv run make.py letters`.
- `prep.py`: photo -> outline -> bigger outline (the white border) -> puffed 3D mesh. It also fits the text into the frame.
- `scene.py`: works out every frame in plain Python, without keyframes. Timing is at the top.

## Traps

- Without the overshoot (`back()`), the landing squash and the blink, it looks like a slideshow.
- Do not add drawn cartoon stickers next to the photos. The mix looks wrong.
- A letter that goes back over itself needs its pieces at slightly different heights (`j%3` in `build_line`), or pink and brown flicker.
