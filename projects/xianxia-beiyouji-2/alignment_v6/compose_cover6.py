#!/usr/bin/env python3
"""Compose episode-6 cover on the exact series template (COVER5 + 公用封面底座).

Two targeted edits only, so the whole series stays visually identical:
  1) circle numeral 5 -> 6, keeping the original hand-drawn circle and
     "之 / 哥阁国历" typography pixel-identical to COVER3/4/5;
  2) lower illustration swapped to the episode-6 "退蕃军" scene, color-matched
     to the light ink-and-wash palette of the base and feather-blended in.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
BASE = ROOT / "公用封面底座.png"
TEMPLATE = ROOT / "cover/COVER5.png"
ART = ROOT / "cover/COVER6_退蕃军_ai_raw.png"
OUT = ROOT / "cover/COVER6_退蕃军.png"
LOG = ROOT / "alignment_v6/cover_compose_log.json"

# Circle numeral center/radius measured from COVER5.png
CX, CY, R = 871.5, 578.0, 32.5
FONT = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
FONT_SIZE = 58


def replace_circle_numeral(im: Image.Image) -> Image.Image:
    arr = np.array(im.convert("RGB")).astype(float)
    x0, y0, x1, y1 = 838, 545, 906, 612
    patch = arr[y0:y1, x0:x1].copy()
    yy, xx = np.mgrid[y0:y1, x0:x1]
    r = np.hypot(xx - CX, yy - CY)
    lum = patch.mean(2)
    # Digit ink only: inside circle, within old "5" bbox, darker than paper
    mask = r < 30  # clear inside up to circle line; paper gradient is re-interpolated
    p = patch.copy()
    known = ~mask
    for _ in range(400):
        acc = np.zeros_like(p)
        cnt = np.zeros(mask.shape, float)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
            sy0, sy1 = max(0, dy), p.shape[0] + min(0, dy)
            sx0, sx1 = max(0, dx), p.shape[1] + min(0, dx)
            ty0, ty1 = max(0, -dy), p.shape[0] + min(0, -dy)
            tx0, tx1 = max(0, -dx), p.shape[1] + min(0, -dx)
            k = known[sy0:sy1, sx0:sx1]
            acc[ty0:ty1, tx0:tx1] += p[sy0:sy1, sx0:sx1] * k[..., None]
            cnt[ty0:ty1, tx0:tx1] += k
        upd = (cnt > 0) & mask
        p[upd] = acc[upd] / cnt[upd][:, None]
        known |= upd
    arr[y0:y1, x0:x1] = p
    out = Image.fromarray(arr.clip(0, 255).astype("uint8"))
    font = ImageFont.truetype(FONT, FONT_SIZE)
    bb = font.getbbox("6")
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    px = int(round(CX - (bb[0] + w / 2)))
    py = int(round(CY + 1 - (bb[1] + h / 2)))
    ImageDraw.Draw(out).text((px, py), "6", font=font, fill=(37, 36, 34))
    return out


def taper(n: int, edge: int) -> np.ndarray:
    t = np.ones(n, float)
    e = min(edge, n // 2)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, e))
    t[:e] = ramp
    t[-e:] = ramp[::-1]
    return t


def feather_illustration(canvas: Image.Image, art: Image.Image) -> Image.Image:
    # Episode-6 scene: teen king on Jian Guan, imperial edict banner, barbarian army
    crop = art.crop((0, 980, 1472, 2260))
    a = np.array(crop).astype(float)
    # White balance from Agnes warm paper to series rice-paper tone
    src_bg = np.array([245.4, 233.6, 207.2])
    tgt_bg = np.array([236.9, 233.7, 227.9])
    a = a * (tgt_bg / src_bg)
    # Desaturate 35% and gently lift shadows to match the light ink-and-wash base
    gray = a.mean(2, keepdims=True)
    a = gray + (a - gray) * 0.65
    a = a * 0.94 + 16
    crop = Image.fromarray(a.clip(0, 255).astype("uint8"))

    target_w = 950
    nw = target_w
    nh = int(round(crop.height * target_w / crop.width))
    crop = crop.resize((nw, nh), Image.Resampling.LANCZOS)

    # Center the scene in the lower illustration zone, leaving the bottom
    # mountain/cloud margin and the "豆包AI生成" watermark intact.
    x = (canvas.width - nw) // 2
    y = 940
    mask = np.outer(taper(nh, 150), taper(nw, 160))
    mask = Image.fromarray((mask * 255).clip(0, 255).astype("uint8"))
    canvas.paste(crop, (x, y), mask)
    return canvas


def main():
    assert BASE.exists() and TEMPLATE.exists() and ART.exists()
    canvas = Image.open(TEMPLATE).convert("RGB")
    assert canvas.size == (1254, 1881), canvas.size
    canvas = feather_illustration(canvas, Image.open(ART).convert("RGB"))
    canvas = replace_circle_numeral(canvas)
    canvas.save(OUT)
    LOG.write_text(json.dumps({
        "template": str(TEMPLATE.name),
        "base": str(BASE.name),
        "art_source": str(ART.name),
        "output": str(OUT.name),
        "size": list(canvas.size),
        "edits": ["circle_numeral_5_to_6", "lower_illustration_feather_blend"],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("composed ->", OUT, canvas.size)


if __name__ == "__main__":
    main()
