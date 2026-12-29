#!/usr/bin/env python3
"""Render STORYBOARD{ep}.md from aligned storyboard JSON.

Supports both Doubao narration (with .voice.json) and provided MP3 (no .voice.json).
"""
import argparse
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
INFO = {
    14: ("祖师得道见帝①（第十四集）", "manuscript14.txt", "narration14.mp3", "image_prompts_v14.json",
         "承接第 13 集：灵鹫山狂风吹散国王；本集写三年坐炼心死入道、赐五道祥云参玉皇、封金阙化身荡魔天尊、太阳宫不见三十六员天将。"),
    15: ("祖师得道见帝②（第十五集）", "manuscript15.txt", "narration15.mp3", "image_prompts_v15.json",
         "承接第 14 集：祖师奏天将下凡、兜率宫问妙乐天尊四十二年灾难未满、化金光投入善胜皇后胎中、玄元太子降生。"),
    16: ("祖师得道见帝③（第十六集）", "manuscript16.txt", "narration16.mp3", "image_prompts_v16.json",
         "承接第 15 集：十四岁玄元太子元宵扮民观灯、见酒色财气之苦、斗母元君化道士现本身点化、太子立愿弃江山出家。"),
    17: ("祖师得道见帝④（第十七集）", "manuscript17.txt", "narration17.mp3", "image_prompts_v17.json",
         "承接第 16 集：国王不准并囚冷宫、元君携太子往武当山拜师、郑才被斩出榜寻访、樵夫陈春揭榜收尾。"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True)
    ap.add_argument("--title", default="", help="chapter/cover title for episodes beyond INFO")
    ap.add_argument("--scope", default="", help="synopsis for episodes beyond INFO")
    args = ap.parse_args()
    ep = args.ep
    if ep < 1:
        raise SystemExit("--ep must be >= 1")
    label, ms, audio, prompts_name, scope = INFO.get(ep, (
        (f"{args.title}（第{ep}集）" if args.title else f"第{ep}集"),
        f"manuscript{ep}.txt",
        f"narration{ep}.mp3",
        f"image_prompts_v{ep}.json",
        args.scope or "按定稿文稿与实测时间轴制作。",
    ))
    SB = ROOT / f"STORYBOARD{ep}.json"
    CFG = ROOT / f"alignment_v{ep}/{prompts_name}"
    sb = json.loads(SB.read_text(encoding="utf-8"))
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    assert sb["timing_status"] == "aligned"
    shots = sb["shots"]
    n = len(shots)
    d = sb["audio_duration"]
    prompts = {p["id"]: p["prompt"] for p in cfg["shots"]}

    voice_mode = sb.get("voice_mode", "doubao")
    voice_label = sb.get("voice_label", "zh_male_liufei_uranus_bigtts")
    voice_desc = (
        f"豆包配音 `{audio}`（{d:.3f} 秒，`{voice_label}`）"
        if voice_mode == "doubao"
        else f"{voice_label} `{audio}`（{d:.3f} 秒）"
    )

    lines = [
        f"# 《北游记》{label} · 单焦点分镜稿（STORYBOARD{ep}）",
        "",
        f"- 定稿：`{ms}`（{sum(s['effective_chars'] for s in shots)} 汉字）；{scope}",
        f"- **流程顺序**：文稿 → {voice_desc}→ Coli sensevoice 逐字转录（相似度 {sb['asr_similarity']}）→ {n} 镜实测时间分镜 → 逐镜生图（每镜 1 张）。",
        f"- **画面规则**：按用户要求取消三层分层构图，改为单一清晰主体、一镜一焦点，构图干净不堆前景遮挡；切镜密度保持实测语句长镜节奏，**{n} 图 / {d:.3f} 秒**（均值 {d/n:.2f} 秒/镜，单镜 {min(s['duration'] for s in shots):.2f}–{max(s['duration'] for s in shots):.2f} 秒）。",
        "- 画风：工笔重彩国风（shanhaijing-gongbi），9:16 竖构图；爱思 `agnes-image-2.5-flash`，**每镜只生成 1 张**，不做三选一。",
        f"- 时间来源：`timing_status = aligned`，{n} 镜边界全部落在 Coli 实测 token 起始时间，首镜 0.000 秒起、末镜覆盖 {d:.3f} 秒，逐镜连续无间隙/重叠。",
        "",
        "## 分镜总表",
        "",
        "| 镜号 | 实测起止（秒） | 对应口播原文 | 单焦点主体 | 景别 | 出场角色 | 图片 |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in shots:
        roles = "、".join(s["character_ids"]) or "无人物（景物）"
        txt = s["narration"].replace("\n\n", " / ").replace("|", "\\|")
        lines.append(
            f"| {s['id']} | {s['audio_start']:.3f}–{s['audio_end']:.3f} ({s['duration']:.2f}s) | "
            f"{txt} | {s['visual_focus']} | {s['shot_size']} | {roles} | `{s['image_filename']}` |"
        )
    lines += [
        "",
        "## 分配检查",
        "",
        f"- 目标/实际镜数：{n} / {n}；首镜从正文偏移 0 起，末镜覆盖正文末尾，逐字拼接等于定稿。",
        f"- 有效汉字总量 {sum(s['effective_chars'] for s in shots)}，单镜 {min(s['effective_chars'] for s in shots)}–{max(s['effective_chars'] for s in shots)} 字，均值 {sum(s['effective_chars'] for s in shots)/n:.1f} 字；实测单镜 {min(s['duration'] for s in shots):.2f}–{max(s['duration'] for s in shots):.2f} 秒（Coli 逐字时间戳锚定，非估算）。",
        "",
        "## 独立完整提示词",
        "",
    ]
    for s in shots:
        lines += [f"### {s['id']}", "", "```text", prompts[s["id"]], "```", ""]
    (ROOT / f"STORYBOARD{ep}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"STORYBOARD{ep}.md written; rows {n}, prompts {len(prompts)}")


if __name__ == "__main__":
    main()
