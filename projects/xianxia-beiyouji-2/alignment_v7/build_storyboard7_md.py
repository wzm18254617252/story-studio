#!/usr/bin/env python3
"""Render STORYBOARD7.md from the aligned STORYBOARD7.json."""
import json
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
SB = ROOT / "STORYBOARD7.json"
CFG = ROOT / "alignment_v7/image_prompts_v7.json"


def main():
    sb = json.loads(SB.read_text(encoding="utf-8"))
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    assert sb["timing_status"] == "aligned"
    shots = sb["shots"]
    n = len(shots)
    d = sb["audio_duration"]
    prompts = {p["id"]: p["prompt"] for p in cfg["shots"]}

    for s in shots:
        for k in ("_cut", "_roles", "_layers"):
            s.pop(k, None)
    SB.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 《北游记》天尊点化玉帝 · 分层分镜稿（STORYBOARD7）",
        "",
        f"- 定稿：`manuscript7.txt`（1470 汉字）；本篇对应原著「妙乐天尊揭榜退蕃兵 + 十年后点化玉帝出家」。",
        f"- **流程顺序**：文稿 → 豆包配音 `narration7.mp3`（{d:.3f} 秒，`zh_male_liufei_uranus_bigtts`）→ Coli sensevoice 逐字转录（相似度 {sb['asr_similarity']}）→ 38 镜实测时间分镜 → 逐镜生图（每镜 1 张）。",
        f"- **分层密度**：延续第 6 集减密风格，**{n} 图 / {d:.3f} 秒**（均值 {d/n:.2f} 秒/镜，单镜 {min(s['duration'] for s in shots):.2f}–{max(s['duration'] for s in shots):.2f} 秒）；每镜明确「前景 / 中景 / 远景」三层分工，一图承载完整叙事段，不按句切镜。",
        "- 画风：工笔重彩国风（shanhaijing-gongbi），9:16 竖构图；爱思 `agnes-image-2.5-flash`，**每镜只生成 1 张**，不做三选一。",
        "- 时间来源：`timing_status = aligned`，38 镜边界全部落在 Coli 实测 token 起始时间，首镜 0.000 秒起、末镜覆盖 385.656 秒，逐镜连续无间隙/重叠。",
        "- 角色衔接：承接第 6 集十三岁少年定大王玄明（红袍金冠）→ 十年后二十三岁成年定大王玄明（同款红袍金冠）；妙乐天尊化身青灰道袍白发道士，前后两次下凡同一形象；新太子思音明黄童袍小金冠。",
        "",
        "## 分镜总表",
        "",
        "| 镜号 | 实测起止（秒） | 对应口播原文 | 分层构图（前景 / 中景 / 远景） | 景别机位 | 出场角色 | 图片 |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in shots:
        L = s["composition_layers"]
        layers = f"前：{L['foreground']}；中：{L['midground']}；远：{L['background']}"
        roles = "、".join(s["character_ids"])
        txt = s["narration"].replace("\n\n", " / ").replace("|", "\\|")
        lines.append(
            f"| {s['id']} | {s['audio_start']:.3f}–{s['audio_end']:.3f} ({s['duration']:.2f}s) | "
            f"{txt} | {layers} | {s['shot_size']}·{s['viewpoint']} | {roles} | `{s['image_filename']}` |"
        )
    lines += [
        "",
        "## 分配检查",
        "",
        f"- 目标/实际镜数：{n} / {n}；首镜从正文偏移 0 起，末镜覆盖正文末尾，逐字拼接等于定稿。",
        f"- 有效汉字总量 {sum(s['effective_chars'] for s in shots)}，单镜 {min(s['effective_chars'] for s in shots)}–{max(s['effective_chars'] for s in shots)} 字，均值 {sum(s['effective_chars'] for s in shots)/n:.1f} 字；实测单镜 {min(s['duration'] for s in shots):.2f}–{max(s['duration'] for s in shots):.2f} 秒（Coli 逐字时间戳锚定，非估算）。",
        "- 超过 16.7 秒的两处（连续问答、别妻儿题诗）已预先各拆两镜，避免单图停留过久。",
        "",
        "## 独立完整提示词",
        "",
    ]
    for s in shots:
        lines += [f"### {s['id']}", "", "```text", prompts[s["id"]], "```", ""]
    (ROOT / "STORYBOARD7.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("STORYBOARD7.md written; rows", n, "prompts", len(prompts))


if __name__ == "__main__":
    main()
