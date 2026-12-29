#!/usr/bin/env python3
"""Compose episode-7 cover on the exact series template (COVER5 + 公用封面底座).

Edits only two regions so the whole series stays visually consistent:
  1) replace the "哥阁国历 + circled 5" line with "天尊点化玉帝" (no circled numeral),
     keeping the top calligraphy, circled "之", cranes, mountains and watermark intact;
  2) feather-blend the single Agnes-generated "天尊点化玉帝" illustration into the
     lower illustration zone, color-matched to the light ink-and-wash base.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
BASE = ROOT / "公用封面底座.png"
TEMPLATE = ROOT / "cover/COVER5.png"
ART = ROOT / "cover/COVER7_天尊点化玉帝_ai_raw.png"
OUT = ROOT / "cover/COVER7_天尊点化玉帝.png"
LOG = ROOT / "alignment_v7/cover_compose_log.json"

FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
FONT_INDEX = 1  # Songti SC Bold
FONT_SIZE = 88
TITLE = "天尊点化玉帝"
CENTER_X = 635  # aligned with the circled "之" center
INK = (32, 31, 29)

# Original "哥阁国历 + ⑤" ink bounding zone
ERASE = (410, 512, 930, 632)


def replace_series_line(im: Image.Image) -> Image.Image:
    """Vertical interpolation removes the old line while preserving paper/mountain gradients."""
    arr = np.array(im.convert("RGB")).astype(float)
    x0, y0, x1, y1 = ERASE
    top = arr[y0 - 1, x0:x1].copy()
    bot = arr[y1, x0:x1].copy()
    t = np.linspace(0, 1, y1 - y0)[:, None, None]
    region = top[None, :, :] * (1 - t) + bot[None, :, :] * t
    arr[y0:y1, x0:x1] = region
    out = Image.fromarray(arr.clip(0, 255).astype("uint8"))

    font = ImageFont.truetype(FONT, FONT_SIZE, index=FONT_INDEX)
    bb = font.getbbox(TITLE)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    px = int(round(CENTER_X - (bb[0] + w / 2)))
    py = int(round(572 - (bb[1] + h / 2)))
    ImageDraw.Draw(out).text((px, py), TITLE, font=font, fill=INK)
    return out


def taper(n: int, edge: int) -> np.ndarray:
    t = np.ones(n, float)
    e = min(edge, n // 2)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, e))
    t[:e] = ramp
    t[-e:] = ramp[::-1]
    return t


def feather_illustration(canvas: Image.Image, art: Image.Image) -> Image.Image:
    crop = art.crop((0, 440, 1472, 2000))
    a = np.array(crop).astype(float)
    src_bg = np.array([245.4, 233.6, 207.2])
    tgt_bg = np.array([236.9, 233.7, 227.9])
    a = a * (tgt_bg / src_bg)
    gray = a.mean(2, keepdims=True)
    a = gray + (a - gray) * 0.70
    a = a * 0.95 + 14
    crop = Image.fromarray(a.clip(0, 255).astype("uint8"))

    target_w = 880
    nw = target_w
    nh = int(round(crop.height * target_w / crop.width))
    crop = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    x = (canvas.width - nw) // 2
    y = 880
    mask = np.outer(taper(nh, 130), taper(nw, 150))
    mask = Image.fromarray((mask * 255).clip(0, 255).astype("uint8"))
    canvas.paste(crop, (x, y), mask)
    return canvas


def main():
    assert BASE.exists() and TEMPLATE.exists() and ART.exists()
    canvas = Image.open(TEMPLATE).convert("RGB")
    assert canvas.size == (1254, 1881), canvas.size
    canvas = feather_illustration(canvas, Image.open(ART).convert("RGB"))
    canvas = replace_series_line(canvas)
    canvas.save(OUT)
    LOG.write_text(json.dumps({
        "template": TEMPLATE.name,
        "base": BASE.name,
        "art_source": ART.name,
        "output": OUT.name,
        "size": list(canvas.size),
        "edits": ["series_line_哥阁国历⑤_to_天尊点化玉帝_no_circle", "lower_illustration_feather_blend"],
        "title_font": "Songti SC Bold 88px centered on circled 之",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("composed ->", OUT, canvas.size)


if __name__ == "__main__":
    main()
