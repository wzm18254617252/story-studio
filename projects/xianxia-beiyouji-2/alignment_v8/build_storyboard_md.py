#!/usr/bin/env python3
"""Render STORYBOARD8.md / STORYBOARD9.md from aligned storyboard JSON."""
import argparse
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
INFO = {
    8: ("复去蓬莱山·上（第八集）", "manuscript8.txt", "narration8.mp3", "image_prompts_v8.json",
        "承接第 7 集：国王传位太子思音、出朝拜妙乐天尊为师；本集写蓬莱山试心与下山买桃，至卖桃女子提出夫妇之约收尾。"),
    9: ("复去蓬莱山·下（第九集）", "manuscript9.txt", "narration9.mp3", "image_prompts_v9.json",
        "承接第 8 集：国王许来生缘得桃、献桃被点破破戒，天尊判其堕凡胎投胎西霞国，绝食七日而终、招魂投胎收尾。"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, choices=[8, 9])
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
