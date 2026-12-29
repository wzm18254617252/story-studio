#!/usr/bin/env python3
"""Split the over-long S003 (16.74s) into S003 + S003B at measured token 157 (34.740s).

Incremental edit: keeps all existing shots, images and SHA evidence untouched,
inserts one new shot S003B and one new prompt entry; time realignment is done
by align_timing_v6.py afterwards.
"""
import copy
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
SB = ROOT / "STORYBOARD6.json"
CFG = ROOT / "alignment_v6/image_prompts_v6.json"
SPLIT_WORD = "传表官进来报"
TOKEN_ONSET = 34.740  # Coli token 157, measured

CHAR_LOCKS = {
    "gelitian": "西蕃王哥里天儿，中年异域王者，高鼻深目，黑色卷曲络腮胡须，头缠赭红色头巾并加金饰王冠，身穿赭石色配墨绿边的异域王袍，神情倨傲暴烈。",
    "maodahai": "西蕃文臣毛搭海，中年异域文官，高鼻深目，头缠墨绿头巾，身穿赭石色配墨绿边异域长袍，手持兵符节杖，神情沉稳。",
    "wushu": "西蕃先锋大将剑开破兀术，魁梧异域武将，高鼻深目，黑色卷曲络腮胡，头戴异域铁盔，身穿赭石色鳞甲配朱红披风，勇猛剽悍。",
    "shunqing": "西蕃副将顺清，异域武将，高鼻深目，头戴异域铁盔，身穿青灰鳞甲配墨绿披风。",
}


def main():
    sb = json.loads(SB.read_text(encoding="utf-8"))
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    shots = sb["shots"]
    assert [s["id"] for s in shots].count("S003") == 1
    assert all(s["id"] != "S003B" for s in shots)

    i = next(k for k, s in enumerate(shots) if s["id"] == "S003")
    s3 = shots[i]
    old = s3["narration"]
    cut = old.find(SPLIT_WORD)
    assert cut > 0, SPLIT_WORD
    part_a, part_b = old[:cut], old[cut:]
    assert part_a + part_b == old
    assert abs(s3["audio_start"] - 22.320) < 1e-3
    assert abs(s3["audio_end"] - 39.060) < 1e-3

    # S003 (first half):升殿与两班文武山呼毕
    s3["narration"] = part_a
    s3["source_end"] = s3["source_start"] + len(old.rstrip("\n")) - len(part_b.rstrip("\n"))
    s3["beat_summary"] = "西蕃王哥里天儿升殿，文武两班列立山呼毕"
    s3["composition_layers"] = {
        "foreground": "殿门处传表官躬身待报，门外隐约可见归来的蕃兵",
        "midground": "左班文臣毛搭海、李一云与右班将军剑开破兀术、顺清分列山呼",
        "background": "高台宝座上的西蕃王哥里天儿，赭红头巾金冠、异域王袍",
    }
    s3["effective_chars"] = len(part_a.strip())
    s3["estimated_duration"] = 12.42

    # S003B (second half):传表官急报 + 蕃王宣进来
    s3b = copy.deepcopy(s3)
    s3b["id"] = "S003B"
    s3b["image_filename"] = "images6/S003B.jpg"
    s3b["source_start"] = s3["source_end"]
    s3b["source_end"] = s3["source_start"] + len(old)
    s3b["narration"] = part_b
    s3b["start_anchor"] = "传表官进来报：蕃卒回朝啦！"
    s3b["anchor_occurrence"] = 1
    s3b["visual_anchor"] = "传表官进来报：蕃卒回朝啦！"
    s3b["visual_onset_anchor"] = "传表官进来报：蕃卒回朝啦！"
    s3b["beat_summary"] = "传表官进殿急报「蕃卒回朝」，哥里天儿传旨「宣进来」"
    s3b["description"] = "西蕃王大殿纵深，前景传表官膝行进至丹墀高举插羽急表，中景两班文武惊动侧目，远景高台哥里天儿抬手宣进，殿门外归来蕃兵隐约可见。"
    s3b["composition_layers"] = {
        "foreground": "异域传表官膝行进至丹墀下，双手高举插羽急表躬身禀报「蕃卒回朝」",
        "midground": "毛搭海、兀术等两班文武惊动回望、侧耳倾听",
        "background": "高台宝座上哥里天儿身体前倾、抬手传旨「宣进来」，殿门外一队狼狈归来的蕃兵隐约可见",
    }
    s3b["shot_size"] = "中广景纵深·由殿门向宝座推进"
    s3b["viewpoint"] = "略低机位纵深仰视"
    s3b["character_ids"] = ["gelitian", "maodahai", "wushu"]
    s3b["reference_images"] = s3["reference_images"]
    s3b["reference_roles"] = s3["reference_roles"]
    scene = (
        "架空上古仙侠世界，哥阁国与西蕃国。\n"
        "西蕃国异域风格大殿纵深，前景异域传表官已从殿门膝行进至丹墀下，双手高举插着羽毛的紧急表章、"
        "躬身禀报「蕃卒回朝」，神情仓皇；中景左班文臣{maodahai}、右班将军{wushu}与两班文武惊动回望、侧耳倾听；"
        "远景高台宝座上{gelitian}身体前倾、抬手传旨「宣进来」，神情倨傲暴烈，殿门外一队狼狈归来的异域蕃兵"
        "与尘烟隐约可见。石柱雕饰异域纹样，赭石、石青、朱砂为主色，三层纵深递进构图，与升殿班列镜头形成动作推进。"
        "不出现可读文字，不渲染血腥。\n"
        "人物固定设定：\n"
        + "\n".join(f"{k}：{v}" for k, v in CHAR_LOCKS.items())
        + "\n"
        + cfg["style"]
    )
    s3b["prompt"] = scene
    s3b["audio_start"] = TOKEN_ONSET
    s3b["audio_end"] = 39.060
    s3b["duration"] = round(39.060 - TOKEN_ONSET, 3)
    s3b["effective_chars"] = len(part_b.strip())
    s3b["estimated_duration"] = s3b["duration"]
    s3b["timing_status"] = "measured"
    s3b["timing_anchor"] = "measured_token_157_onset"
    for field in ("generation_status", "image_semantic_status", "image_sha256", "image_url", "observed_content"):
        s3b[field] = None
    s3b["observed_content"] = s3b["description"]

    shots.insert(i + 1, s3b)
    sb["target_shots"] = len(shots)
    sb["density_note"] = "S003 按实测 token 157（34.740s）拆为 S003 + S003B 两镜，共 17 镜；其余镜与原定稿一致。"

    # Update prompt config in the same order
    ci = next(k for k, x in enumerate(cfg["shots"]) if x["id"] == "S003")
    cfg["shots"][ci]["layers"] = s3["composition_layers"]
    p3b = {
        "id": "S003B",
        "roles": s3b["character_ids"],
        "refs": s3b["reference_roles"],
        "layers": s3b["composition_layers"],
        "prompt": s3b["prompt"],
    }
    cfg["shots"].insert(ci + 1, p3b)

    # Verify literal reconstruction of manuscript
    assert "".join(s["narration"] for s in shots) == sb["manuscript"]
    assert all(shots[k]["source_end"] == shots[k + 1]["source_start"] for k in range(len(shots) - 1))
    assert shots[-1]["source_end"] == len(sb["manuscript"])

    SB.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    CFG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("split ok ->", len(shots), "shots; S003", s3["audio_start"], "->", TOKEN_ONSET,
          "; S003B", TOKEN_ONSET, "->", s3b["audio_end"])


if __name__ == "__main__":
    main()
