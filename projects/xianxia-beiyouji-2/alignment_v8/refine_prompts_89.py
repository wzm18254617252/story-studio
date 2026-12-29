#!/usr/bin/env python3
"""Targeted prompt fixes for 4 shots after visual review."""
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
FIXES = {
    8: {
        "S003": "\n【硬约束】画面中不得出现任何可读文字、题字、书法或字幕，只用人物动作神态表现对白。",
        "S009": "\n【硬约束】本镜为纯景物镜，画面中绝对不出现任何人物（不得出现国王、道士或女子），只画蓬莱山桃柳、青松、岩瀑、奇花与白鹤。",
    },
    9: {
        "S010": "\n【硬约束】本镜只画一位青灰道袍道士与一位成年红袍金冠国王两人，严禁出现卖桃女子或第三个人物。",
        "S020": "\n【硬约束】本镜只画成年红袍金冠国王一人端坐蒲团，严禁出现道士、卖桃女子或任何第三个人物。",
    },
}


def main():
    for ep, fixes in FIXES.items():
        sb_path = ROOT / f"STORYBOARD{ep}.json"
        cfg_path = ROOT / f"alignment_v{ep}/image_prompts_v{ep}.json"
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        for s, c in zip(sb["shots"], cfg["shots"]):
            if s["id"] in fixes:
                clause = fixes[s["id"]]
                s["prompt"] = s["prompt"].split("\n【硬约束】")[0] + clause
                c["prompt"] = c["prompt"].split("\n【硬约束】")[0] + clause
                print(f"ep{ep} {s['id']} refined")
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
