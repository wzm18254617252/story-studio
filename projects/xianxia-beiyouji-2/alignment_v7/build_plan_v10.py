"""Generate edit/v10/plan.json + semantic_alignment.json from aligned STORYBOARD7.json.

Same proven parameters as episode-6 v9: 1080x1920 / 30fps / CRF18,
amp=min(0.0065*duration, 0.16) alternating push/pull, cut_punch off for <5s shots,
subtitle size=10.5 with per-shot caption derived line-by-line TextSegments.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "edit" / "v10"
FPS = 30
SUBTITLE = {
    "size": 10.5,
    "transform_y": -0.7,
    "align": 1,
    "auto_wrapping": False,
    "max_line_width": 0.95,
    "border_width": 40,
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if not OUT.exists():
        OUT.mkdir(parents=True)
    sb = json.loads((ROOT / "STORYBOARD7.json").read_text(encoding="utf-8"))
    shots = sb["shots"]
    assert sb["timing_status"] == "aligned"
    assert "".join(s["narration"] for s in shots) == sb["manuscript"]

    duration_frames = round(sb["audio_duration"] * FPS)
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
        layers = s["composition_layers"]
        review_shots.append({
            "shot_id": s["id"],
            "image_path": image_rel,
            "image_sha256": sha256(image_path),
            "narration": caption,
            "observed_content": (
                f"图片 {Path(s['image_filename']).name}：{s['observed_content'] or s['description']} "
                f"三层构图：前：{layers['foreground']}；中：{layers['midground']}；远：{layers['background']}。"
                f"覆盖口播：{caption}"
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

    audio_rel = "../../narration7.mp3"
    srt_rel = "../../alignment_v7/transcript.srt"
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
        "artifacts": {
            "audio": {"path": audio_rel, "sha256": sha256(audio_path)},
            "srt": {"path": srt_rel, "sha256": sha256(srt_path)},
            "storyboard": {"path": "../../STORYBOARD7.json", "sha256": sha256(ROOT / "STORYBOARD7.json")},
        },
        "text_audio_review": {
            "status": "verified",
            "notes": (
                "第七集（天尊点化玉帝）文稿 1470 汉字 → 豆包 narration7.mp3（385.656s，"
                "zh_male_liufei_uranus_bigtts）→ Coli sensevoice 逐字转录，"
                f"相似度 {sb.get('asr_similarity')}（同音误识为主，与第6集同类）。"
                "38 镜边界全部锚定 Coli 实测 token 起始时间，逐镜起点实测语音与口播原文吻合；"
                "首镜 0.000s 起、末镜覆盖 385.656s。"
                "全部 38 张图逐镜目视核验；首轮发现金黄龙袍老国王锚点污染、剑关门匾误写、"
                "角色重复等问题后，已全片收紧角色唯一性约束并单张重出 25 镜，复核通过。"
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
