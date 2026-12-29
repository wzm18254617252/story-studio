#!/usr/bin/env python3
"""Tighten character uniqueness constraints for episode-7 prompts after visual review.

Root causes found in first-pass images:
  * passing the old 'king' anchor (golden-robed retired king) polluted court shots
    with a second monarch alongside the red-robed Ding King;
  * passing the 'envoy' anchor in battlefield shots made a single foreign general
    the subject and even produced a wrong '西蕃国' gate plaque at Jian Guan.
This script removes those anchors and appends one explicit uniqueness clause
per shot, then lists the shot IDs to regenerate (1 image each).
"""
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
SB = ROOT / "STORYBOARD7.json"
CFG = ROOT / "alignment_v7/image_prompts_v7.json"
BIBLE = ROOT / "alignment_v7/character_bible.json"
REVIEW = ROOT / "alignment_v7/visual_review_v7.json"

TEEN_KING = (
    "【角色唯一性硬约束】殿上君王只有一位：十三岁红袍金冠少年定大王玄明，端坐龙椅；"
    "严禁出现金黄龙袍老国王、严禁出现第二位君王、严禁出现幼童太子。"
    "青灰道袍白发束髻的道士全片只画一位，不得重复出现两个道士。"
)
ADULT_KING = (
    "【角色唯一性硬约束】画面中君王只有一位：成年朱红团龙纹锦袍金冠定大王玄明（不是金黄龙袍、不是老国王）；"
    "严禁出现金黄龙袍国王或第二位君王。青灰道袍白发束髻的道士只画一位。"
    "七岁太子思音仅在本镜说明出场时出现，身穿明黄团龙纹童袍配朱红滚边，不得画成红袍少年或成年王。"
)
TAIZI = (
    "【角色唯一性硬约束】画面中的太子只有一位：七岁明黄团龙纹童袍小金冠太子思音，端坐龙椅；"
    "严禁出现第二个太子、严禁出现朱红龙袍成年王或金黄龙袍老国王。"
)
BATTLE = (
    "【场景与角色硬约束】这是哥阁国剑关，不是西蕃国：城楼门匾、旗号、榜面一律不出现任何可读国名或文字。"
    "主角为青灰道袍白发道士与南军，严禁把头缠头巾的异域蕃将画成单人特写主角，严禁出现第二位道士。"
)
DROP_ENVOY = {"S010", "S011", "S012", "S013", "S014"}
# Shots whose first-pass image had visual defects (wrong monarch, duplicate character, wrong gate, wrong subject)
REGENERATE = [
    "S004", "S005", "S006", "S007", "S008", "S010", "S011", "S012", "S013", "S014",
    "S015", "S016", "S017", "S018", "S019", "S021", "S022", "S023", "S024", "S025",
    "S026", "S027", "S030", "S031", "S037",
]


def clause_for(sid: str) -> str:
    if sid in BATTLE or sid in DROP_ENVOY:
        return BATTLE
    n = int(sid[1:])
    if n <= 18:
        return TEEN_KING
    if n >= 37:
        return TAIZI
    return ADULT_KING


def main():
    sb = json.loads(SB.read_text(encoding="utf-8"))
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    anchors = json.loads(BIBLE.read_text(encoding="utf-8"))["anchor_urls"]
    assert len(sb["shots"]) == len(cfg["shots"]) == 38

    for s, c in zip(sb["shots"], cfg["shots"]):
        assert s["id"] == c["id"]
        sid = s["id"]
        refs = [r for r in c["refs"] if r != "king" and not (r == "envoy" and sid in DROP_ENVOY)]
        base = s["prompt"].split("\n【角色唯一性硬约束】")[0].split("\n【场景与角色硬约束】")[0].split("\n【角色唯一性】")[0]
        clause = clause_for(sid)
        if sid == "S011":
            clause += " 关门缓缓开启，门外是溃散的异域蕃兵，门内是南军，不得出现「西蕃国」匾额。"
        new_prompt = base + "\n" + clause
        s["prompt"] = new_prompt
        c["prompt"] = new_prompt
        c["refs"] = refs
        s["reference_roles"] = refs
        s["reference_images"] = [anchors[r] for r in refs]
        s["prompt_refined"] = True

    SB.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    CFG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REVIEW.write_text(json.dumps({
        "pass": 1,
        "reviewed": [f"S{i:03d}" for i in range(1, 39)],
        "kept": [f"S{i:03d}" for i in range(1, 39) if f"S{i:03d}" not in REGENERATE],
        "regenerate": REGENERATE,
        "findings": [
            "沿用第6集金黄龙袍老国王锚点导致多镜出现第二位君王，已全片移除 king 锚点并加角色唯一性约束",
            "S011 城楼误写「西蕃国」门匾，S012-S014 异域蕃将单人特写喧宾夺主，已移除 envoy 锚点并加剑关场景约束",
            "S015 两个道士、S037 两个太子 + 多个成年王，已加唯一性硬约束",
        ],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("refined prompts for 38 shots; regenerate", len(REGENERATE), "shots")


if __name__ == "__main__":
    main()
