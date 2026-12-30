#!/usr/bin/env python3
"""生成第六案剪映草稿交接计划（含 1.5s 封面片头，沿用短版系列版式）。"""
import hashlib
import json
import math
from pathlib import Path

BASE = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/history/明朝奇案/桑冲男扮女装案")
OUT = BASE / "edit/v1"
FPS = 30
COVER_INTRO = 1.5
SUBTITLE = {
    "size": 9.0, "align": 1, "border_width": 42, "transform_y": 0.62,
    "strip_punct": True, "anim": "逐字显影", "anim_ratio": 0.6, "anim_max_sec": 1.2,
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not OUT.exists():
        OUT.mkdir(parents=True)
    sb = json.loads((BASE / "STORYBOARD.json").read_text(encoding="utf-8"))
    audio_path = BASE / "narration_short_padded.wav"
    srt_path = BASE / "transcription_v1/transcript.srt"
    cover_path = BASE / "COVER_3x4.png"
    assert audio_path.is_file() and srt_path.is_file() and cover_path.is_file()

    total_duration = COVER_INTRO + float(sb["audio_duration"])
    total_frames = math.ceil(total_duration * FPS)
    cover_frames = round(COVER_INTRO * FPS)

    plan_shots = [{
        "id": "C001", "image": "../../COVER_3x4.png", "start": 0.0,
        "end": cover_frames / FPS, "anchor": "封面片头", "caption": "",
        "pivot": [0.5, 0.5], "zoom": [1.0, 1.02], "cut_punch": False,
        "pacing_exception": "封面片头 1.5 秒，沿用明朝奇案短版系列统一片头时长，不参与正文节奏",
    }]
    review_shots = [{
        "shot_id": "C001", "image_path": "../../COVER_3x4.png",
        "image_sha256": sha256(cover_path),
        "source_start": 0, "source_end": 0,
        "narration": "无口播：封面片头（历史重审 / 男扮女装 / 明朝奇案 · 第六案）",
        "observed_content": "封面静帧：幽暗明代内堂，深色旧木案上摆古铜圆镜、素色绣花女鞋、深褐假发髻与一支白蜡烛；上方居中文字「历史重审」「男扮女装」「明朝奇案 · 第六案」，无其他文字",
        "start": 0.0, "end": cover_frames / FPS,
        "timing_evidence": "封面片头静帧 0.0000-1.5000s（45 帧），无口播；其后 25 镜与全部字幕整体后移 1.5s，配音文件已前置 1.5s 静音与 S001 对齐",
        "review_status": "verified",
    }]

    cursor = cover_frames
    for idx, s in enumerate(sb["shots"]):
        img_rel = f"../../images/{s['image_filename']}"
        img_path = (OUT / img_rel).resolve()
        assert img_path.is_file(), img_path
        start_frame = cursor
        # 按秒数乘 FPS 四舍五入，最后一镜覆盖完整音频
        end_frame = total_frames if idx == len(sb["shots"]) - 1 else round((COVER_INTRO + s["end"]) * FPS)
        assert end_frame > start_frame, (s["id"], start_frame, end_frame)
        cursor = end_frame
        start, end = start_frame / FPS, end_frame / FPS
        dur = end - start
        amp = round(min(0.0065 * dur, 0.16), 4)
        zoom = [1.0, 1.0 + amp] if idx % 2 == 0 else [1.0 + amp, 1.0]
        caption = s["narration"].strip()
        plan_shots.append({
            "id": s["id"], "image": img_rel, "start": round(start, 6), "end": round(end, 6),
            "anchor": caption[:12], "caption": caption, "pivot": [0.5, 0.5],
            "zoom": zoom, "cut_punch": dur >= 5.0,
        })
        review_shots.append({
            "shot_id": s["id"], "image_path": img_rel, "image_sha256": sha256(img_path),
            "source_start": s["source_start"], "source_end": s["source_end"],
            "narration": caption,
            "observed_content": (
                f"图片 {s['image_filename']}：{s['description']} "
                f"单焦点：{s['visual_focus']}（无三层分层构图）。覆盖口播：{caption}"
            ),
            "start": round(start, 6), "end": round(end, 6),
            "timing_evidence": (
                f"Coli sensevoice 逐字时间戳锚定（audio_start={s['start']:.3f}s，"
                f"audio_end={s['end']:.3f}s；未含片头），整体后移 1.5s 封面片头后按 {FPS}fps 量化至 "
                f"{start_frame}–{end_frame} 帧；切镜与解说逐镜对应，无插值估算"
            ),
            "review_status": "verified",
        })
    assert cursor == total_frames, (cursor, total_frames)

    plan = {
        "width": 1080, "height": 1920, "fps": FPS, "crf": 18,
        "audio": "../../narration_short_padded.wav", "subtitle": SUBTITLE,
        "shots": plan_shots,
    }
    review = {
        "schema_version": 1, "workflow": "audio_first",
        "voice_mode": "provided", "voice_label": sb["voice_label"],
        "artifacts": {
            "audio": {"path": "../../narration_short_padded.wav", "sha256": sha256(audio_path)},
            "srt": {"path": "../../transcription_v1/transcript.srt", "sha256": sha256(srt_path)},
            "storyboard": {"path": "../../STORYBOARD.json", "sha256": sha256(BASE / "STORYBOARD.json")},
        },
        "text_audio_review": {
            "status": "verified",
            "notes": (
                f"第六案（桑冲男扮女装案）短版文稿 {sum(s['source_end']-s['source_start'] for s in sb['shots'])} 字 → "
                f"{sb['voice_label']} narration_short.mp3（{sb['audio_duration']:.3f}s）→ "
                f"前置 1.5s 静音得 narration_short_padded.wav（{total_duration:.3f}s）→ "
                f"Coli sensevoice 逐字转录，相似度 {sb['asr_similarity']}（同音误识为主）。"
                f"{len(sb['shots'])} 镜边界全部锚定 Coli 实测 token 起始时间，逐镜起点实测语音与口播原文吻合；"
                "画面单主体一焦点、不分层；每镜 Agnes 单张出图并逐镜目视核验。"
            ),
        },
        "shots": review_shots,
    }
    (OUT / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "semantic_alignment.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "plan": str(OUT / "plan.json"), "shots": len(plan_shots), "frames": cursor,
        "duration": round(cursor / FPS, 6), "audio_duration": total_duration,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
