#!/usr/bin/env python3
"""Generate the single episode-7 cover illustration via Trae-configured Agnes."""
import json
import urllib.request
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
TRAEMCP = Path("/Users/wzm/Library/Application Support/Trae CN/User/mcp.json")
OUT = ROOT / "cover/COVER7_天尊点化玉帝_ai_raw.png"
LOG = ROOT / "alignment_v7/cover_gen_log.json"

KEY = json.loads(TRAEMCP.read_text(encoding="utf-8"))["mcpServers"]["agnes-video"]["env"]["AGNES_API_KEY"]

PROMPT = (
    "竖版手机封面，9:16，仿古宣纸米白底，淡雅水墨淡彩国风，留白充分，庄重空灵。\n"
    "中景：淡墨层叠青山、缭绕云海与远处重檐楼阁，灰青山水，一只白鹤掠过云端。\n"
    "下方插画：云海与金殿石阶交界的仙境场景——一位鹤骨仙风、白发束髻戴白玉簪、"
    "身穿青灰宽袖道袍的道士立于云阶之上，手持拂尘，神情慈悲而庄严，微微抬手点化；"
    "对面阶下，一位头戴金色帝王冠、身穿朱红团龙纹锦袍的成年君王正走下金阶、"
    "倒身欲拜，神情由繁华回转清明；背景是渐隐的宫阙金碧与终南山青翠远峰，云气缭绕。\n"
    "淡墨淡彩、笔触克制，不出现任何文字、榜文、字幕、水印或现代元素，无边框。"
)

payload = {
    "model": "agnes-image-2.5-flash",
    "prompt": PROMPT,
    "size": "2K",
    "ratio": "9:16",
    "n": 1,
}
req = urllib.request.Request(
    "https://api.agnes-ai.cn/v1/images/generations",
    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=180) as resp:
    result = json.loads(resp.read().decode("utf-8", "replace"))
items = result.get("data") or []
if not items:
    raise RuntimeError("no image returned: " + json.dumps(result, ensure_ascii=False)[:600])
url = items[0]["url"]
r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(r, timeout=120) as resp:
    raw = resp.read()
OUT.write_bytes(raw)
LOG.write_text(json.dumps({
    "url": url, "local": str(OUT), "size": len(raw), "model": payload["model"],
    "prompt": PROMPT, "n": 1,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("cover art ok ->", OUT, len(raw), "bytes")
