---
name: name-logo-3d
description: Turn a name into a cute 3D logo video. Stickers of a character burst out, then the character writes the name (in paint, pearls, candy, neon, metal, yarn...) and sits on the last letter. Works with any character (an avatar, a mascot, a pet, a product). Headless Blender, no video AI. Use when the user says "turn my name into a logo", "3D logo video", "logo animation", "make a name logo for a friend", "make my character write <name>", "把名字做成 3D logo", "给朋友做名字 logo", or gives a name or handle and wants a logo clip.
---

# name-logo-3d

Needs [uv](https://docs.astral.sh/uv/), ffmpeg and Blender (tested with 5.2). A GPU makes it much faster. Python packages install themselves.

```bash
cd <this skill folder>
uv run make.py new    <job folder> --name "your|name" --handle @you --who "the character" --line paint
uv run make.py prompts <job folder>   # picture prompts -> make the pictures -> <job folder>/art
uv run make.py test   <job folder>    # storyboard.jpg, under a minute on a fast GPU
uv run make.py render <job folder>    # logo.mp4, 1920x1224, 60 fps, with sound
uv run make.py sound  <job folder>    # only the sound again, a few seconds, the picture stays
```

1. **new**: `|` starts a new line. Letters a-z and digits only, shown in lower case. Long names look best on two lines, with the shorter part first. `--handle` is the small line at the bottom and is optional. Its `@` is drawn as the X logo; for another site set `"handle_icon": "@"` in `logo.json` to keep the sign.
2. **test**: open `storyboard.jpg` and look. The name must be easy to read, and nothing may be cut off or cover the letters. Never skip this.
3. **render**: about 8 to 12 minutes on an RTX 5090. It runs 3 Blender processes; use `--procs 1` on a small GPU. For a quick draft set `"fps": 30, "size": [960, 612]` in `logo.json`.

`logo.json` also holds the colours (`paper`, `ink`, `accent`) and `skip_seconds`, which cuts the empty start so the video cover is not blank. If the character hides the last letter (it happens with a low last letter such as r), add `"seat_shift": [0.44, 0.17]` (right, up, in letter units).

## Pick the character first

There is no default character. Never put in a cat or another animal unless the user asks for it.

- **Logo for a person**: use the character from their own profile picture as it is: same face, hair, clothes, print and drawing style. Do not turn it into an animal or redesign it.
- **The user has a mascot or pet**: use that picture.
- **Nothing given**: ask. `--example kitten` copies ready pictures, for a quick try only.

Fill in `logo.json`: `who` (the character), `style` (default is photo; for a drawn avatar write "same hand-drawn style as the attached picture"), `props` (six objects), `box` (optional, another idea for the fourth pose). Take `paper`, `ink`, `accent` and the props from the person's profile picture and banner.

## Pick what the name is written in

Not every logo is yarn. Choose something from the character's own world, and say in one line why. Do not repeat the last logo's choice.

| `line` | Looks like | Tool in the character's hands | Fits |
|---|---|---|---|
| `paint` | glossy paint | giant paintbrush | artists, almost anybody |
| `pearls` | a row of pearls | magic wand | elegant, jewellery, princess |
| `metal` | polished metal in the accent colour | fountain pen | business, luxury, robots |
| `candy` | slanted stripes | lollipop | sweet, playful, Christmas |
| `rainbow` | soft rainbow | wax crayon | kids, joy |
| `icing` | ridged cream | piping bag | food, bakers |
| `neon` | glowing tube | marker pen | gaming, tech, night; set a dark `paper` and a light `ink` |
| `yarn` | twisted wool | ball of wool | cats, knitting |

- `--line random` picks one that is not yarn and not used by the other logos in the same folder.
- **Add one idea of your own each time.** Set `pen` in `logo.json` to any tool with a thin end (a fishing rod, a rocket with a trail, a guitar, a wand), or invent the six `props` and the `box` pose from the person's posts and hobbies. Keep it to one or two ideas; the name must stay easy to read.
- `line_color` changes the final colour. `seed` shuffles where the props fly and how they spin; `new` sets a random one, so every opening is different.

## Sound

`render` adds it by itself: a few pops, a soft writing sound, one chime on landing and two for the heart. Keep it that simple, quiet and smooth (soft attacks, nothing sticks out); layers and music were too much. It is made in code from the same clock as the picture, so it is always in step and there is nothing to license.

- The writing sound follows `line` (paint = brush, metal = nib, neon = hum, pearls = beads, candy = glass, rainbow = crayon, icing = squish, yarn = soft). Own tool, own sound: set `write_sound` in `logo.json`, for example `pour` for a coffee pot or a teapot.
- `"sound": false` makes a silent film, `"music": true` adds a music box, `"loudness"` is in LUFS (default -26, quiet). `seed` also changes the key.
- An older logo without sound: `uv run make.py sound <job>`.

## Make the pictures

`uv run make.py prompts <job>` writes the prompts. Make them with any image tool and save them in `<job>/art/` under the same names (png, jpg or webp).

- `main` first, with the profile picture as the reference. Then attach `main` as the first reference for every other pose, so it stays the same character.
- `pen` (every line except yarn): the tool points to the lower left and its tip is the lowest, leftmost point. The script finds the tip by itself, so nothing may hang below it.
- `yarn` (only for `yarn`): the ball sits at the lower left with the character behind it on the right. If both files exist, `pen` is used.
- `blink` is an edit of `sit` with the eyes closed.
- `props` is one 3x2 sheet. Number 5 (bottom middle) also floats up at the end, so a heart, star or moon fits there.
- The real profile picture fits as a printed instant photo in one props cell: paste it on a cream frame, not pure white, or the frame melts away.
- The background must be plain white. There is no cut-out step: white melts into the sticker border.

## How it works

- `letters.py`: every letter is a hand-drawn centre line, not a font. Edit the points to change a shape, then check with `uv run make.py letters`.
- `prep.py`: photo -> outline -> bigger outline (the white border) -> puffed 3D mesh. It also fits the text into the frame.
- `scene.py`: works out every frame in plain Python, without keyframes. Timing is at the top. Its `info` run writes the clock to `build/timing.json`.
- `sound.py`: reads that clock and makes `sound.wav` with numpy. New movement in `scene.py`? Add its time to `timing.json` and a sound here.

## Traps

- Without the overshoot (`back()`), the landing squash and the blink, it looks like a slideshow.
- One style for everything: a drawn character needs drawn props, a photo character needs photo props. The mix looks wrong.
- A letter that goes back over itself needs its pieces at slightly different heights (`j%3` in `build_line`), or pink and brown flicker.
