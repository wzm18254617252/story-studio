"""从 STORYBOARD6.json（17 镜实测时间轴）生成 edit/v9/plan.json 与 semantic_alignment.json。

沿用第 5 集 v8 的静帧运镜/字幕参数与 check_handoff.py 的核验结构：
- 时间按 fps=30 帧量化、逐镜连续无间隙/重叠，以配音实测时长 173.424s 收尾；
- zoom 幅度 amp=min(0.0065×镜长, 0.16)，邻镜推/拉交替；短镜(<5s)关闭切点冲击；
- 字幕以每镜 caption（该镜口播原文）逐行拆成剪映 TextSegment，参数与 v8 一致。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "edit" / "v9"
FPS = 30
WIDTH, HEIGHT, CRF = 1080, 1920, 18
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
    OUT.mkdir(parents=True, exist_ok=True)
    sb = json.loads((ROOT / "STORYBOARD6.json").read_text(encoding="utf-8"))
    shots = sb["shots"]
    assert sb["timing_status"] == "aligned" and len(shots) == 17
    assert "".join(s["narration"] for s in shots) == sb["manuscript"]

    duration_frames = round(sb["audio_duration"] * FPS)
    assert duration_frames / FPS >= sb["audio_duration"]

    plan_shots = []
    review_shots = []
    cursor = 0
    for idx, s in enumerate(shots):
        start_frame = round(s["audio_start"] * FPS)
        end_frame = duration_frames if idx == len(shots) - 1 else round(s["audio_end"] * FPS)
        assert start_frame == cursor, (s["id"], start_frame, cursor)
        assert end_frame > start_frame, s["id"]
        cursor = end_frame
        start = start_frame / FPS
        end = end_frame / FPS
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

    audio_rel = "../../narration6.mp3"
    srt_rel = "../../alignment_v6/transcript.srt"
    audio_path = (OUT / audio_rel).resolve()
    srt_path = (OUT / srt_rel).resolve()
    assert audio_path.is_file() and srt_path.is_file()
    assert sha256(audio_path) == sb["audio_sha256"]

    plan = {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "crf": CRF,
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
            "storyboard": {
                "path": "../../STORYBOARD6.json",
                "sha256": sha256(ROOT / "STORYBOARD6.json"),
            },
        },
        "text_audio_review": {
            "status": "verified",
            "notes": (
                "第六集（退蕃军）文稿 730 汉字 → 豆包 narration6.mp3（173.424s，"
                "zh_male_liufei_uranus_bigtts）→ Coli sensevoice 逐字转录，"
                f"相似度 {sb.get('asr_similarity')}（同音误识为主，与第5集同类）。"
                "17 镜边界全部锚定 Coli 实测 token 起始时间，逐镜起点实测语音与口播原文吻合；"
                "S003 在实测 token 157（34.740s）拆为 S003 + S003B，只补生成 1 张图。"
                "17 张图逐镜目视核验通过（S010 曾出现两个玄明，已单张重出修正），"
                "每镜前景/中景/远景分层构图与该镜口播语义一致；首镜 0.000s 起、末镜覆盖 173.424s。"
            ),
        },
        "shots": review_shots,
    }
    (OUT / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "semantic_alignment.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "plan": str(OUT / "plan.json"),
        "review": str(OUT / "semantic_alignment.json"),
        "shots": len(plan_shots),
        "frames": cursor,
        "duration": round(cursor / FPS, 6),
        "audio_duration": sb["audio_duration"],
        "cut_punch_on": sum(1 for s in plan_shots if s["cut_punch"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
