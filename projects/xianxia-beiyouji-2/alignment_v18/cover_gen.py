#!/usr/bin/env python3
"""Generate single Agnes cover illustration for episode 18 (series style)."""
import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
TRAEMCP = Path("/Users/wzm/Library/Application Support/Trae CN/User/mcp.json")
KEY = json.loads(TRAEMCP.read_text(encoding="utf-8"))["mcpServers"]["agnes-video"]["env"]["AGNES_API_KEY"]

COMMON = (
    "竖版手机封面，9:16，仿古宣纸米白底，淡雅水墨淡彩国风，留白充分，庄重空灵。\n"
    "中景：淡墨层叠青山、缭绕云海与远处重檐楼阁，灰青山水，一只白鹤掠过云端。\n"
    "下方插画："
)

TAIL = (
    "淡墨淡彩、笔触克制，单一清晰主体、一镜一焦点，不堆前景遮挡，"
    "不出现任何文字、榜文、字幕、水印或现代元素，无边框。"
)

PROMPTS = {
    18: COMMON + (
        "武当山清幽天然青石岩壁下——一位十四岁清瘦的少年玄元太子，头梳阴阳角髻：头顶左右两侧各梳一个对称上翘的小发髻，形如双角、两髻清晰分明（绝非单个居中发髻，不戴金冠）、"
        "身穿明黄色团龙纹锦袍配石青滚边，端然盘坐石上闭目静修，神色澄澈坚定，青松垂柳与澹荡云气相映。"
        "【硬约束】只画这一位十四岁阴阳角髻少年太子，不得出现国王、军将、金甲、樵夫、道士、女仙或其他人物；"
        "山石为天然岩壁而非石碑墓碑；严禁骷髅白骨鬼怪。"
    ) + TAIL,
}

TITLES = {18: "武当山接太子"}


def post_json(payload):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, choices=[18])
    ep = ap.parse_args().ep
    title = TITLES[ep]
    out = ROOT / f"cover/COVER{ep}_{title}_ai_raw.png"
    log = ROOT / f"alignment_v{ep}/cover_gen_log.json"
    payload = {"model": "agnes-image-2.5-flash", "prompt": PROMPTS[ep], "size": "2K", "ratio": "9:16", "n": 1}
    result = None
    for attempt in range(5):
        result = post_json(payload)
        if result and not result.get("_http_error") and (result.get("data") or []):
            break
        print(f"attempt {attempt+1} failed: {str(result)[:300]}", flush=True)
        time.sleep(4 * (attempt + 1))
    items = (result or {}).get("data") or []
    if not items:
        raise RuntimeError("no image: " + str(result)[:600])
    url = items[0]["url"]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read()
    out.write_bytes(raw)
    log.write_text(json.dumps({
        "url": url, "local": str(out), "size": len(raw), "model": payload["model"],
        "prompt": PROMPTS[ep], "n": 1,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("cover art ok ->", out, len(raw), "bytes", flush=True)


if __name__ == "__main__":
    main()
