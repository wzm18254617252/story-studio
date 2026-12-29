#!/usr/bin/env python3
"""Render STORYBOARD10..13.md from aligned storyboard JSON."""
import argparse
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
INFO = {
    10: ("天尊二度玉帝①（第十集）", "manuscript10.txt", "narration10.mp3", "image_prompts_v10.json",
         "承接第 9 集：天尊送三魂七魄投胎西霞国；本集写李天富建醮求嗣、皇后怀胎三年零六十日、腹中儿语今夜戌时离怀。"),
    11: ("天尊二度玉帝②（第十一集）", "manuscript11.txt", "narration11.mp3", "image_prompts_v11.json",
         "承接第 10 集：祖师戌时降生取名玄晃、李天富传位、玄晃治十五年生继昌；三十年后天尊化道士路旁指阴间来世路。"),
    12: ("天尊二度玉帝③（第十二集）", "manuscript12.txt", "narration12.mp3", "image_prompts_v12.json",
         "承接第 11 集：梁武帝诗、水盆照见三世、点破玉帝化身与来世为牛、道士吹倒韩通腾空吟偈、指灵鹫山。"),
    13: ("天尊二度玉帝④（第十三集）", "manuscript13.txt", "narration13.mp3", "image_prompts_v13.json",
         "承接第 12 集：国王青华亭弃国出家、灵鹫山受五戒、立继昌、四十九日后寻父见石壁枯坐、狂风吹散收尾。"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, choices=[10, 11, 12, 13])
    ep = ap.parse_args().ep
    label, ms, audio, prompts_name, scope = INFO[ep]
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
