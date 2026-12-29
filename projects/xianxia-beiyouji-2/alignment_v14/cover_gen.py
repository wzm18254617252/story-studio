#!/usr/bin/env python3
"""Generate single Agnes cover illustration for episode 14..17 (series style)."""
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
    14: COMMON + (
        "南天金殿前祥云之上——一位三十岁面庞英挺沉静的荡魔天尊，头戴七宝冠、身穿玄黑底金色云龙纹黑龙袍、"
        "腰悬七星剑，独立云端拱手受封，衣袂临风，神情清净威严，远处天宫重檐隐现云海。"
        "【硬约束】只画这一位黑龙袍七宝冠的得道者，不得出现玉帝、道士、天将或其他人物；严禁骷髅白骨鬼怪。"
    ) + TAIL,
    15: COMMON + (
        "净洛国御园夜香案前——一位三十余岁端庄温婉的善胜皇后，头戴金凤冠、身穿藕荷色绣凤霞帔配月白滚边，"
        "双手合掌虔诚仰祝，一缕细淡金光自夜空轻轻落向案前，夜色清宁，衣袍完整。"
        "【硬约束】只画这一位皇后，不得出现国王、婴儿、道士或发光圆球、透明腹部；严禁骷髅白骨鬼怪。"
    ) + TAIL,
    16: COMMON + (
        "净洛国元宵花灯长街——一位十四岁清瘦挺拔的少年玄元太子，束发戴小金冠、身穿明黄团龙纹锦袍配石青滚边，"
        "独立灯下望空合掌拜愿，神情坚定澄澈，头顶彩扎花灯映亮面庞。"
        "【硬约束】只画这一位十四岁少年太子，不得出现道士、女仙、国王、汤伯或成年男子；严禁骷髅白骨鬼怪。"
    ) + TAIL,
    17: COMMON + (
        "武当山清幽石壁下——一位十四岁清瘦的少年玄元太子，束发戴小金冠、身穿明黄团龙纹锦袍配石青滚边，"
        "端坐蒲团闭目坐炼，四周青松垂柳与奇花相映，山色如玉，云气澹荡。"
        "【硬约束】只画这一位十四岁少年太子，不得出现斗母元君、国王、樵夫或其他人物；严禁骷髅白骨鬼怪。"
    ) + TAIL,
}

TITLES = {14: "祖师得道见帝①", 15: "祖师得道见帝②", 16: "祖师得道见帝③", 17: "祖师得道见帝④"}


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
    ap.add_argument("--ep", type=int, required=True, choices=[14, 15, 16, 17])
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
