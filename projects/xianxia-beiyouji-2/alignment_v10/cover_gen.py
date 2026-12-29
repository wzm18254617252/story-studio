#!/usr/bin/env python3
"""Generate single Agnes cover illustration for episode 10..13 (series style)."""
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
    10: COMMON + (
        "西霞国求嗣醮坛上——一位中年雍容端丽的莫善玄皇后，头戴金凤冠、身穿石青色绣凤霞帔配朱红滚边，"
        "双手拈香虔诚礼拜，香烟袅袅升起，坛前香案素净，神情庄重企盼。"
    ) + TAIL,
    11: COMMON + (
        "西霞国王道旁——一位鹤骨仙风、须发皆白、白发束髻戴白玉簪、长须垂胸、身穿青灰宽袖道袍持拂尘的活人老道士，"
        "从容抬手指向前方云路；对面一位头戴金色帝王冠、身穿朱红团龙纹锦袍的三十岁成年国王玄晃下辇拱手施礼、凝神倾听。"
        "【硬约束】道士必须是面色温润的活人老者，严禁骷髅白骨鬼怪；全图只有一位道士与一位朱红袍成年国王，不得出现少年或孩童。"
    ) + TAIL,
    12: COMMON + (
        "西霞国御道半空——一位鹤骨仙风、须发皆白、白发束髻戴白玉簪、身穿青灰宽袖道袍持拂尘的活人老道士足踏祥云腾起半空，"
        "神情慈悲而威严；下方一位头戴金色帝王冠、身穿朱红团龙纹锦袍的成年国王玄晃伏地望空下拜、悔悟求归依。"
        "【硬约束】道士必须是面色温润的活人老者，严禁骷髅白骨鬼怪；全图只有一位道士与一位朱红袍成年国王，不得出现他人。"
    ) + TAIL,
    13: COMMON + (
        "灵鹫山四面青松、白鹤舞于左侧、猿啼于右的深八丈大石壁内——一位头戴金色帝王冠、身穿朱红团龙纹锦袍的三十岁成年国王玄晃"
        "盘坐蒲团之上苦修，面容清癯骨瘦如柴、双目微阖入定，石壁清寂，云气缭绕，氛围苍凉空灵。"
        "【硬约束】只画这一位清癯成年国王枯坐，不得出现皇后、太子、道士或其他人物。"
    ) + TAIL,
}

TITLES = {10: "天尊二度玉帝①", 11: "天尊二度玉帝②", 12: "天尊二度玉帝③", 13: "天尊二度玉帝④"}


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
    ap.add_argument("--ep", type=int, required=True, choices=[10, 11, 12, 13])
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
