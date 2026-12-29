#!/usr/bin/env python3
"""Generate single Agnes cover illustration for episode 8 or 9 (series style)."""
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
    8: COMMON + (
        "蓬莱仙山山门石径——一位鹤骨仙风、白发束髻戴白玉簪、身穿青灰宽袖道袍持拂尘的道士在前含笑引路，"
        "身后一位头戴金色帝王冠、身穿朱红团龙纹锦袍的成年君王随后拾级而行，"
        "两旁桃红柳绿、青松奇花，岩间飞瀑，一派万年神仙造化。"
    ) + TAIL,
    9: COMMON + (
        "蓬莱山茅庵内——一位鹤骨仙风、白发束髻戴白玉簪、长须垂胸、身穿青灰宽袖道袍的妙乐天尊端坐蒲团，"
        "面容是慈祥的活人老者，手持一枚鲜红桃子正色点化；"
        "对面一位头戴金色帝王冠、身穿朱红团龙纹锦袍的成年君王跪坐俯首、含泪悔悟，"
        "案上青灯与经卷，窗外云海苍茫。"
        "【硬约束】严禁把道士画成骷髅、白骨、骸骨、僵尸或鬼怪，必须是须发皆白、面色温润的活人老道士；全图只有一位道士与一位君王。"
    ) + TAIL,
}

TITLES = {8: "复去蓬莱山·上", 9: "复去蓬莱山·下"}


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
    ap.add_argument("--ep", type=int, required=True, choices=[8, 9])
    ep = ap.parse_args().ep
    out = ROOT / f"cover/COVER{ep}_{TITLES[ep]}_ai_raw.png"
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
