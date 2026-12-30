#!/usr/bin/env python3
"""生成第六案封面：暗调明代背景（Agnes）+ 系列统一「历史重审」排版。"""
import io
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/history/明朝奇案/桑冲男扮女装案")
TRAEMCP = Path("/Users/wzm/Library/Application Support/Trae CN/User/mcp.json")
KEY = json.loads(TRAEMCP.read_text(encoding="utf-8"))["mcpServers"]["agnes-video"]["env"]["AGNES_API_KEY"]
W, H = 1728, 2304
FONT_PATH = "/System/Library/Fonts/Supplemental/Songti.ttc"
GOLD = (232, 200, 130)
WHITE = (250, 248, 244)

PROMPT = (
    "明代成化年间暗调历史电影海报底图，竖版3:4，无人物、无文字。"
    "深邃幽暗的明代北方老宅内堂，两侧是雕花黑漆木柱与半掩的深色隔扇门，正中一道幽深门洞透出微冷灰光；"
    "画面下方一张宽大深色旧木案，案面中央只摆三件物件：一面背朝上的古铜圆镜、一只素色明代绣花女鞋、"
    "一顶深褐假发髻，旁边一支将尽的白蜡烛立在小铜烛台上，烛火昏黄，微光照亮物件与旧木纹理；"
    "画面上方大面积沉入纯深黑，留出干净深暗的标题区域。"
    "灰褐与旧纸赭黄色调，低饱和度，哑光古典写实油画质感，历史电影剧照般真实，对称稳重，单一清晰主体。"
    "严禁任何文字、匾额、对联、招牌、水印、伪汉字；所有纸面一律空白泛黄；"
    "不出现清代服饰、补服、朝珠、辫发与现代元素；纵向3:4竖版构图。"
)


def post(payload):
    req = urllib.request.Request(
        "https://api.agnes-ai.cn/v1/images/generations",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return {"_http_error": exc.code, "_body": exc.read().decode("utf-8", "replace")}
    except Exception as exc:
        return {"_http_error": 0, "_body": str(exc)}


def fetch_background():
    raw_path = BASE / "images/cover_bg_raw.png"
    if raw_path.is_file():
        return Image.open(raw_path).convert("RGB")
    payload = {"model": "agnes-image-2.5-flash", "prompt": PROMPT, "size": "2K", "ratio": "3:4", "n": 1}
    result = None
    for attempt in range(5):
        result = post(payload)
        if result and not result.get("_http_error") and (result.get("data") or []):
            break
        print(f"attempt {attempt+1} failed: {str(result)[:300]}", flush=True)
        time.sleep(4 * (attempt + 1))
    items = (result or {}).get("data") or []
    if not items:
        raise RuntimeError("cover background failed: " + str(result)[:600])
    url = items[0]["url"]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.save(raw_path, format="PNG")
    return im


def draw_spaced(draw, text, cx, y, font, fill, spacing):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + spacing


def main():
    bg = fetch_background()
    # 等比裁切到 3:4 后缩放到 1728x2304
    tw, th = W, H
    bw, bh = bg.size
    if bw / bh < tw / th:
        new_w = bw
        new_h = round(bw * th / tw)
    else:
        new_h = bh
        new_w = round(bh * tw / th)
    left, top = (bw - new_w) // 2, (bh - new_h) // 2
    # 优先保留下方木案与物件，裁切偏上
    top = max(0, min(top, bh - new_h))
    bg = bg.crop((left, top, left + new_w, top + new_h)).resize((W, H), Image.Resampling.LANCZOS)

    # 标题区加深暗幕，保证「历史重审」与大字标题清晰（沿用系列深黑顶区效果）
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(0, 1020):
        alpha = int(155 * max(0.0, 1 - y / 1020) ** 0.55)
        od.line((0, y, W, y), fill=(6, 6, 6, alpha))
    bg = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")

    draw = ImageDraw.Draw(bg)
    cx = W // 2
    f_top = ImageFont.truetype(FONT_PATH, 78, index=1)     # Songti SC Bold
    f_title = ImageFont.truetype(FONT_PATH, 242, index=1)  # 主标题
    f_sub = ImageFont.truetype(FONT_PATH, 62, index=1)     # 明朝奇案 · 第六案

    draw_spaced(draw, "历史重审", cx, 362, f_top, GOLD, 34)
    draw_spaced(draw, "男扮女装", cx, 430, f_title, WHITE, 6)
    draw.rectangle((cx - 60, 788, cx + 60, 794), fill=GOLD)
    draw_spaced(draw, "明朝奇案 · 第六案", cx, 840, f_sub, WHITE, 4)

    out = BASE / "COVER_3x4.png"
    bg.save(out, format="PNG")
    (BASE / "images/cover_3x4.png").write_bytes(out.read_bytes())
    print("cover ok ->", out, bg.size, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
