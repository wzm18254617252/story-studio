#!/usr/bin/env python3
"""Generate the single episode cover via Trae-configured Agnes image model."""
import json
import urllib.request
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
TRAEMCP = Path("/Users/wzm/Library/Application Support/Trae CN/User/mcp.json")
OUT = ROOT / "cover/COVER6_退蕃军.png"
LOG = ROOT / "alignment_v6/cover_gen_log.json"

KEY = json.loads(TRAEMCP.read_text(encoding="utf-8"))["mcpServers"]["agnes-video"]["env"]["AGNES_API_KEY"]

PROMPT = (
    "竖版手机封面，9:16，仿古宣纸米白底，淡雅水墨淡彩国风，留白充分，庄重有悬念。\n"
    "版式严格沿用系列封面：顶部约占五分之一是硕大遒劲的黑色毛笔书法大字「北游记评书」；"
    "大字正下方居中一个手绘细线圆圈，圈内书法「之」字；再下一行较小黑色楷书「哥阁国历」，"
    "其后紧跟一个同款细线圆圈，圈内清晰数字「6」。大字左右各有一只白鹤展翅飞翔。\n"
    "中景：淡墨层叠青山、缭绕云海与远处重檐楼阁，灰青山水，意境悠远。\n"
    "下方插画：云雾缭绕的剑关石砌城楼前，一位十三岁束发戴金色少年王冠、身穿朱红团龙纹锦袍的"
    "少年君王立于城楼高处凭栏远望，神情沉静英气；城关外远山间隐约可见五万蕃兵旌旗招展与尘烟，"
    "城门旁高悬一张黄绫皇榜，榜下军士与百姓仰望议论。榜面仅有墨痕，不出现可读文字。\n"
    "右下角小字「豆包AI生成」。除上述文字外不出现其他可读文字，无边框，无现代元素，无额外水印。"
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
print("cover ok ->", OUT, len(raw), "bytes")
