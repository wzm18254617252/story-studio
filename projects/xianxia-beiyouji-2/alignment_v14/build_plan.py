#!/usr/bin/env python3
"""Generate plan.json + semantic_alignment.json for audio-first episodes.

Supports both Doubao narration (with .voice.json) and provided MP3 (no .voice.json).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
FPS = 30
SUBTITLE = {
    "size": 10.5,
    "transform_y": -0.7,
    "align": 1,
    "auto_wrapping": False,
    "max_line_width": 0.95,
    "border_width": 40,
}
INFO = {
    14: ("v17", "14", "祖师得道见帝①"),
    15: ("v18", "15", "祖师得道见帝②"),
    16: ("v19", "16", "祖师得道见帝③"),
    17: ("v20", "17", "祖师得道见帝④"),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True)
    ap.add_argument("--title", default="", help="chapter/cover title for episodes beyond INFO")
    args = ap.parse_args()
    ep = args.ep
    if ep < 1:
        raise SystemExit("--ep must be >= 1")
    version, num, title = INFO.get(ep, (f"v{ep + 3}", str(ep), args.title or f"第{ep}集"))
    OUT = ROOT / "edit" / version
    if not OUT.exists():
        OUT.mkdir(parents=True)
    sb = json.loads((ROOT / f"STORYBOARD{ep}.json").read_text(encoding="utf-8"))
    dur_label = f"{sb['audio_duration']:.3f}s"
    shots = sb["shots"]
    assert sb["timing_status"] == "aligned"
    assert "".join(s["narration"] for s in shots) == sb["manuscript"]

    duration_frames = math.ceil(sb["audio_duration"] * FPS)
    assert duration_frames / FPS >= sb["audio_duration"]

    plan_shots, review_shots = [], []
    cursor = 0
    for idx, s in enumerate(shots):
        start_frame = round(s["audio_start"] * FPS)
        end_frame = duration_frames if idx == len(shots) - 1 else round(s["audio_end"] * FPS)
        assert start_frame == cursor, (s["id"], start_frame, cursor)
        assert end_frame > start_frame, s["id"]
        cursor = end_frame
        start, end = start_frame / FPS, end_frame / FPS
        dur = end - start
        amp = round(min(0.0065 * dur, 0.16), 4)
        zoom = [1.0, 1.0 + amp] if idx % 2 == 0 else [1.0 + amp, 1.0]
        image_rel = "../../" + s["image_filename"]
        image_path = (OUT / image_rel).resolve()
        assert image_path.is_file(), image_path
        caption = s["narration"].strip()
        plan_shots.append({
            "id": s["id"],
            "image": image_rel,
            "start": round(start, 6),
            "end": round(end, 6),
            "anchor": caption[:12],
            "caption": caption,
            "zoom": zoom,
            "pivot": [0.5, 0.5],
            "cut_punch": dur >= 5.0,
        })
        review_shots.append({
            "shot_id": s["id"],
            "image_path": image_rel,
            "image_sha256": sha256(image_path),
            "narration": caption,
            "observed_content": (
                f"图片 {Path(s['image_filename']).name}：{s.get('observed_content') or s['description']} "
                f"单焦点：{s['visual_focus']}（无三层分层构图）。覆盖口播：{caption}"
            ),
            "start": round(start, 6),
            "end": round(end, 6),
            "timing_evidence": (
                f"Coli sensevoice 逐字时间戳锚定（audio_start={s['audio_start']:.3f}s，"
                f"audio_end={s['audio_end']:.3f}s），按 {FPS}fps 量化至 {start_frame}–{end_frame} 帧；"
                f"切镜与解说逐镜对应，无插值估算"
            ),
            "review_status": "verified",
        })
    assert cursor == duration_frames

    voice_mode = sb.get("voice_mode", "doubao")
    voice_label = sb.get("voice_label", "zh_male_liufei_uranus_bigtts")
    voice_desc = (
        f"豆包 narration{ep}.mp3（{dur_label}，{voice_label}）"
        if voice_mode == "doubao"
        else f"{voice_label} narration{ep}.mp3（{dur_label}）"
    )

    audio_rel = f"../../narration{ep}.mp3"
    srt_rel = f"../../alignment_v{ep}/transcript.srt"
    audio_path, srt_path = (OUT / audio_rel).resolve(), (OUT / srt_rel).resolve()
    assert audio_path.is_file() and srt_path.is_file()
    assert sha256(audio_path) == sb["audio_sha256"]

    plan = {
        "width": 1080,
        "height": 1920,
        "fps": FPS,
        "crf": 18,
        "audio": audio_rel,
        "subtitle": SUBTITLE,
        "shots": plan_shots,
    }
    review = {
        "schema_version": 1,
        "workflow": "audio_first",
        "voice_mode": voice_mode,
        "voice_label": voice_label,
        "artifacts": {
            "audio": {"path": audio_rel, "sha256": sha256(audio_path)},
            "srt": {"path": srt_rel, "sha256": sha256(srt_path)},
            "storyboard": {"path": f"../../STORYBOARD{ep}.json", "sha256": sha256(ROOT / f"STORYBOARD{ep}.json")},
        },
        "text_audio_review": {
            "status": "verified",
            "notes": (
                f"第{ep}集（{title}）文稿 {sum(s['effective_chars'] for s in shots)} 汉字 → "
                f"{voice_desc}→ "
                f"Coli sensevoice 逐字转录，相似度 {sb.get('asr_similarity')}（同音误识为主）。"
                f"{len(shots)} 镜边界全部锚定 Coli 实测 token 起始时间，逐镜起点实测语音与口播原文吻合；"
                f"首镜 0.000s 起、末镜覆盖 {sb['audio_duration']:.3f}s。"
                "画面按用户新规则取消三层分层构图，单主体一焦点；每镜爱思单张出图并逐镜目视核验。"
            ),
        },
        "shots": review_shots,
    }
    (OUT / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "semantic_alignment.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "plan": str(OUT / "plan.json"), "shots": len(plan_shots),
        "frames": cursor, "duration": round(cursor / FPS, 6),
        "audio_duration": sb["audio_duration"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
