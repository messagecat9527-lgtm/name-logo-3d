# name-logo-3d

Turn your name into a 3D logo video. Your character writes it in paint, pearls, candy, metal, neon, icing, rainbow or yarn: an avatar, a mascot, a pet. The preview uses the kitten example with yarn.

![preview](preview.gif)

A Claude Code skill, but the scripts also work on their own.

## Quick start

You need [uv](https://docs.astral.sh/uv/), [Blender](https://www.blender.org/download/) and ffmpeg. Blender never opens on your screen.

```bash
git clone https://github.com/messagecat9527-lgtm/name-logo-3d
cd name-logo-3d
uv run make.py new my-logo --name "your|name" --handle @you --example kitten
uv run make.py test my-logo      # look at my-logo/storyboard.jpg
uv run make.py render my-logo    # my-logo/logo.mp4
```

As a Claude Code skill, clone it into `~/.claude/skills/name-logo-3d` and say: *turn my name into a 3D logo*.

## Good to know

- Letters a-z and digits. `|` starts a new line.
- The `@` of your handle is drawn as the X logo. `"handle_icon": "@"` in `my-logo/logo.json` keeps the sign.
- No video AI. Every frame is real 3D, rendered with Blender.
- With sound: a few quiet pops, writing and chimes, made in code and in step with the picture. `"sound": false` in `my-logo/logo.json` turns it off.
- The kitten is only an example. To use your own character, see [SKILL.md](SKILL.md).
- Full quality takes about 8 to 12 minutes on an RTX 5090 and much longer without a GPU. For a quick draft set `"fps": 30, "size": [960, 612]` in `my-logo/logo.json`.
- Tested on Windows. It should run on Mac and Linux, but nobody has tried yet.

Made by [@messagefromcats](https://x.com/messagefromcats)
