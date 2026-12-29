#!/usr/bin/env python3
"""Compose episode 10..13 covers on the exact series template (COVER5 + 公用封面底座).

Main line: 「天尊二度玉帝」 + circled numeral 1..4 on the right, matching
the 「哥阁国历⑤」 layout of COVER5.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
BASE = ROOT / "公用封面底座.png"
TEMPLATE = ROOT / "cover/COVER5.png"
FONT = "/System/Library/Fonts/Supplemental/Songti.ttc"
FONT_INDEX = 1  # Songti SC Bold
NUM_FONT = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
CENTER_X = 635  # aligned with circled "之" center
INK = (32, 31, 29)
ERASE = (380, 512, 950, 632)
TITLES = {10: ("天尊二度玉帝", "1", "①"), 11: ("天尊二度玉帝", "2", "②"),
          12: ("天尊二度玉帝", "3", "③"), 13: ("天尊二度玉帝", "4", "④")}


def replace_series_line(im: Image.Image, title: str, num: str):
    arr = np.array(im.convert("RGB")).astype(float)
    x0, y0, x1, y1 = ERASE
    top = arr[y0 - 1, x0:x1].copy()
    bot = arr[y1, x0:x1].copy()
    t = np.linspace(0, 1, y1 - y0)[:, None, None]
    arr[y0:y1, x0:x1] = top[None, :, :] * (1 - t) + bot[None, :, :] * t
    out = Image.fromarray(arr.clip(0, 255).astype("uint8"))
    draw = ImageDraw.Draw(out)

    max_w = (x1 - x0) - 14
    size = 88
    while size >= 64:
        font = ImageFont.truetype(FONT, size, index=FONT_INDEX)
        bb = font.getbbox(title)
        tw = bb[2] - bb[0]
        d = int(round(size * 0.72))
        gap = int(round(size * 0.10))
        if tw + gap + d <= max_w:
            break
        size -= 2
    else:
        raise RuntimeError("title too wide for series line")
    th = bb[3] - bb[1]
    total = tw + gap + d
    left = CENTER_X - total / 2
    tx = int(round(left - bb[0]))
    ty = int(round(572 - (bb[1] + th / 2)))
    draw.text((tx, ty), title, font=font, fill=INK)

    cx = left + tw + gap + d / 2
    cy = 572 + size * 0.02
    draw.ellipse((cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2), outline=INK, width=2)
    nfont = ImageFont.truetype(NUM_FONT, int(round(d * 0.76)))
    nb = nfont.getbbox(num)
    nx = cx - (nb[0] + (nb[2] - nb[0]) / 2)
    ny = cy - (nb[1] + (nb[3] - nb[1]) / 2)
    draw.text((nx, ny), num, font=nfont, fill=INK)
    return out, size


def taper(n: int, edge: int) -> np.ndarray:
    t = np.ones(n, float)
    e = min(edge, n // 2)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, e))
    t[:e] = ramp
    t[-e:] = ramp[::-1]
    return t


def feather_illustration(canvas: Image.Image, art: Image.Image) -> Image.Image:
    w, h = art.size
    crop = art.crop((0, int(round(h * 0.168)), w, int(round(h * 0.762))))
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, choices=[10, 11, 12, 13])
    ep = ap.parse_args().ep
    title, num, circled = TITLES[ep]
    art_path = ROOT / f"cover/COVER{ep}_{title}{circled}_ai_raw.png"
    out_path = ROOT / f"cover/COVER{ep}_{title}{circled}.png"
    log = ROOT / f"alignment_v{ep}/cover_compose_log.json"
    assert BASE.exists() and TEMPLATE.exists() and art_path.exists()
    canvas = Image.open(TEMPLATE).convert("RGB")
    assert canvas.size == (1254, 1881), canvas.size
    canvas = feather_illustration(canvas, Image.open(art_path).convert("RGB"))
    canvas, size = replace_series_line(canvas, title, num)
    canvas.save(out_path)
    log.write_text(json.dumps({
        "template": TEMPLATE.name,
        "base": BASE.name,
        "art_source": art_path.name,
        "output": out_path.name,
        "size": list(canvas.size),
        "edits": ["series_line_哥阁国历⑤_to_" + title, "lower_illustration_feather_blend"],
        "title_font": f"Songti SC Bold {size}px + circled {num} (Times New Roman Bold) centered on circled 之",
        "style_reference": "COVER_哥阁国历2.png",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("composed ->", out_path, canvas.size, "font", size)


if __name__ == "__main__":
    main()
