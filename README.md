# name-logo-3d

Turn your name into a 3D logo video. A kitten writes it in yarn.

![preview](preview.gif)

A Claude Code skill, but the scripts also work on their own.

## Quick start

You need [uv](https://docs.astral.sh/uv/), [Blender](https://www.blender.org/download/) and ffmpeg. Blender never opens on your screen.

```bash
git clone https://github.com/messagecat9527-lgtm/name-logo-3d
cd name-logo-3d
uv run make.py new my-logo --name "your|name" --handle @you
uv run make.py test my-logo      # look at my-logo/storyboard.jpg
uv run make.py render my-logo    # my-logo/logo.mp4
```

As a Claude Code skill, clone it into `~/.claude/skills/name-logo-3d` and say: *turn my name into a 3D logo*.

## Good to know

- Letters a-z and digits. `|` starts a new line.
- No video AI. Every frame is real 3D, rendered with Blender.
- The kitten and the objects are AI-made pictures. Swap in your own: see [SKILL.md](SKILL.md).
- Full quality takes about 8 minutes on an RTX 5090 and much longer without a GPU. For a quick draft set `"fps": 30, "size": [960, 612]` in `my-logo/logo.json`.
- Tested on Windows. It should run on Mac and Linux, but nobody has tried yet.

Made by [@messagefromcats](https://x.com/messagefromcats)
