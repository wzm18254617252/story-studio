"""剪映草稿导出脚本：把已核验的 plan.json 变成一个可编辑的剪映专业版工程。

【这个文件是干什么的】
这是"剪映草稿"分支的最终执行脚本。它读取 plan.json（时间轴计划），
调用第三方库 pyJianYingDraft 直接生成剪映工程文件，用户打开剪映即可预览和导出。
它【不编码视频】（逐帧编码是 render.py 的事），只生成工程结构与关键帧。

【输入 / 输出】
输入：某个版本目录下的 plan.json（含每镜图片/视频、start/end 时间、zoom 运镜、音频、字幕）
输出：
  - 剪映草稿目录下的一个新草稿文件夹（含 draft_info.json / draft_content.json / materials/）
  - plan.json 同目录下的 jianying_draft.json（草稿路径、时长、镜头数等结果记录）
  - plan.json 同目录下的 resolved_plan.json（脚本补齐/修正后的完整计划）

【🎛️ 用户常改的设置】
- 画幅、帧率、码率：在 plan.json 的 width / height / fps / crf 字段（默认 1080×1920 / 30fps）
- 草稿名字：命令行 --name 参数，不传则用"项目名_版本名"自动生成
- 字幕：默认开启、逐行出现且与分镜对应。首选每个 shot 的 caption（该镜原文），
  字幕时间严格落在该镜 start/end 内；没有 caption 时兼容 plan.json 的 subtitles SRT。
  --no-subtitles 显式关闭。没有字幕来源时不伪造，只在结果里记录缺口。
- 覆盖旧草稿：--overwrite（会先把旧草稿改名备份，不会直接删除）
- 草稿存放位置：--drafts-root 参数，或环境变量 JY_PROJECTS_ROOT（详见 studio_runtime.py）"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from studio_runtime import activate_runtime, choose_drafts_root

if __name__ == "__main__":
    activate_runtime()

from PIL import Image
import pyJianYingDraft as draft
from motion import resolve_plan_motion, zoom_at
from render import load_plan, probe

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def safe_name(name: str) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name)).strip().strip(". ")
    if not value or value in {".", ".."} or ".." in value:
        raise ValueError("Use a nonempty draft name without parent-directory components")
    if re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", value):
        raise ValueError("Reserved filesystem name")
    return value


def file_hash(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def copy_material(source: str, directory: Path) -> Path:
    path = Path(source)
    target = directory / (file_hash(path)[:24] + path.suffix.lower())
    if not target.exists():
        shutil.copy2(path, target)
    return target


def media_size(path: str) -> tuple[int, int]:
    if Path(path).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}:
        with Image.open(path) as image:
            return image.size
    stream = next(item for item in probe(path)["streams"] if item.get("codec_type") == "video")
    return int(stream["width"]), int(stream["height"])


def cover_scale(src_w: int, src_h: int, width: int, height: int) -> float:
    contain = min(width / src_w, height / src_h)
    return max(width / src_w, height / src_h) / contain * 1.04


def ken_burns(zoom: float, pivot: list[float], cover: float) -> tuple[float, float, float]:
    scale = cover * zoom
    extra = max(0.0, scale - 1.0)
    return scale, (0.5 - pivot[0]) * 2 * extra, (0.5 - pivot[1]) * 2 * extra


def motion_samples(shot: dict, fps: int) -> list[tuple[int, float]]:
    """Sample the shared easing at each output frame; no video is encoded."""
    frames = shot["frames"]
    duration = frames / fps
    points = [
        (int(round(frame * 1_000_000 / fps)),
         zoom_at(shot, frame / max(1, frames - 1) * duration, duration))
        for frame in range(frames)
    ]
    end = int(round(duration * 1_000_000)) - 1
    if end > points[-1][0]:
        points.append((end, points[-1][1]))
    return points


def apply_motion(segment, shot: dict, fps: int, cover: float) -> None:
    # 把 motion.py 算出的运镜曲线写进剪映片段：每一帧一个缩放关键帧，
    # 必要时再加水平/垂直位移关键帧（pivot 不在画面正中时才会用到）。
    # 注意这里只是写关键帧数据，剪映自己负责插值渲染，不产生编码开销。
    points = motion_samples(shot, fps)
    poses = [ken_burns(z, shot["pivot"], cover) for _, z in points]
    scale, x, y = poses[0]
    segment.clip_settings.scale_x = segment.clip_settings.scale_y = scale
    segment.clip_settings.transform_x, segment.clip_settings.transform_y = x, y
    need_x = any(abs(p[1]) > 1e-8 for p in poses)
    need_y = any(abs(p[2]) > 1e-8 for p in poses)
    for (stamp, _), (scale, x, y) in zip(points, poses):
        segment.add_keyframe(draft.KeyframeProperty.uniform_scale, stamp, scale)
        if need_x:
            segment.add_keyframe(draft.KeyframeProperty.position_x, stamp, x)
        if need_y:
            segment.add_keyframe(draft.KeyframeProperty.position_y, stamp, y)
    if shot.get("cut_punch_anim"):
        if shot.get("has_punch_in"):
            segment.add_animation(draft.IntroType.动感缩小, duration=round(shot["punch_in_dur"] * 1_000_000))
        if shot.get("has_punch_out"):
            segment.add_animation(draft.OutroType.放大, duration=round(shot["punch_out_dur"] * 1_000_000))


def srt_seconds(stamp: str) -> float:
    match = re.match(r"^(\d+):(\d{2}):(\d{2})[,.](\d{3})(?:\s|$)", stamp.strip())
    if not match:
        raise ValueError("Invalid SRT timestamp")
    hours, minutes, seconds, ms = map(int, match.groups())
    return hours * 3600 + minutes * 60 + seconds + ms / 1000


def parse_srt(path: Path) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()):
        lines = block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines = lines[1:]
        if not lines or "-->" not in lines[0]:
            continue
        start, end = map(srt_seconds, lines[0].split("-->", 1))
        text = "\n".join(lines[1:]).strip()
        if text and end > start:
            cues.append({"start": start, "end": end, "text": text})
    if not cues:
        raise ValueError("No usable subtitle cues")
    return cues


_SPLIT_PATTERN = re.compile(r'[，。！？、；：—\-…\n]+')

# 字幕需要彻底去标点时使用（plan.subtitle.strip_punct）
_ALL_PUNCT = re.compile(r'[，。！？、；：—\-…“”‘’"\'（）《》〈〉·・,\.!\?;:]')


def _strip_punct(text: str) -> str:
    return _ALL_PUNCT.sub('', text).strip()


def _split_subclauses(text: str, max_chars: int = 18) -> list[str]:
    """把一条字幕按中文标点拆成短子句；单句仍嫌长就硬切到 max_chars 防止溢出单行。

    每行一个子句、独立时长，读完消失换一行。max_line_width 已关闭自动换行，
    剪映侧会保持单行显示。
    """
    text = text.strip().strip('。！？，')
    if not text:
        return []
    # 按标点切，保留标点（split 的捕获组）
    parts = re.split(r'([，。！？、；：—\-…])', text)
    clauses: list[str] = []
    buf = ''
    for part in parts:
        if not part:
            continue
        buf += part
        if re.fullmatch(r'[，。！？、；：—\-…]+', part) and buf.strip():
            clauses.append(buf.strip())
            buf = ''
    if buf.strip():
        clauses.append(buf.strip())
    # 没有标点或者拆出的句都太长——兜底：按等长均分硬切，避免出现「捅倒」这类一两个字的残句
    # 断点优先落在虚词之后（在/了/的/被/把/从/对…），避免把「衙署」这类双字词劈开
    soft = '在了的被把从对向和与是有就也都又而但却着过让给'
    final: list[str] = []
    for c in clauses:
        if len(c) <= max_chars:
            final.append(c)
            continue
        n = -(-len(c) // max_chars)  # ceil
        base, extra = divmod(len(c), n)
        pos = 0
        for k in range(n):
            if k == n - 1:
                size = len(c) - pos  # 末块吃掉剩余全部，避免前面调整断点后漏字
            else:
                size = base + (1 if k < extra else 0)
                target = pos + size
                best = None
                for delta in (0, 1, -1, 2, -2, 3, -3):
                    cand = target + delta
                    if pos + 3 <= cand <= len(c) - 3 and c[cand - 1] in soft:
                        best = cand
                        break
                if best:
                    size = best - pos
            chunk = c[pos:pos + size].strip()
            pos += size
            if chunk:
                final.append(chunk)
    return final


def allocate_lines(lines: list[str], start_us: int, end_us: int, min_us: int = 800_000) -> list[dict]:
    """把一组短句在该镜 [start_us, end_us] 内逐行分配：首尾相接、覆盖整镜、不越镜。

    每行一个子句，按字数比例分配时长；单行保底 min_us，若镜太短则退化为均分，
    最后一行吃掉余量确保恰好落在 end_us。这样字幕窗口与画面分镜严格对齐。
    """
    if not lines or end_us <= start_us:
        return []
    span = end_us - start_us
    total_chars = sum(len(s) for s in lines)
    # 先按字数比例分配，单行保底；若保底总和超过整镜则退回按行数均分
    weights = [max(1, len(s)) for s in lines]
    if min_us * len(lines) >= span:
        weights = [1] * len(lines)
    total_w = sum(weights)
    raw = [span * w / total_w for w in weights]
    # 对过短行补到 min_us，同时从过长行扣回，保持总量不变
    for i, value in enumerate(raw):
        if value < min_us and span >= min_us * len(lines):
            raw[i] = min_us
    # 重新归一到 span（补偿上面补短行造成的溢出）
    scale = span / sum(raw)
    allocated = [v * scale for v in raw]
    result = []
    cursor = start_us
    for i, text in enumerate(lines):
        if i == len(lines) - 1:
            seg_end = end_us
        else:
            seg_end = min(end_us, cursor + round(allocated[i]))
            if seg_end <= cursor:
                seg_end = cursor + 1
        result.append({"text": text.strip(), "start": cursor / 1_000_000, "end": seg_end / 1_000_000})
        cursor = seg_end
    return result


def build_shot_subtitles(plan: dict) -> tuple[list[dict], str]:
    """从每个分镜的 caption 派生字幕：字幕窗口严格落在该镜显示区间内。

    返回 (subtitles, source)。subtitle 项含 shot_id，便于核验与分镜的对应关系。
    只要存在任一 caption 就采用分镜字幕；否则返回空表，由调用方决定是否回退 SRT。
    """
    fps = plan["fps"]
    sub_conf = plan.get("subtitle") or {}
    strip_punct = bool(sub_conf.get("strip_punct", False))
    # 字号越大单行可容纳的字越少，按 7.5 号 18 字为基准等比收缩
    base_size = float(sub_conf.get("size", 7.5)) or 7.5
    max_chars = max(8, int(18 * 7.5 / base_size))
    subtitles: list[dict] = []
    for shot in plan["shots"]:
        caption = shot.get("caption")
        if not caption:
            continue
        lines = _split_subclauses(str(caption), max_chars=max_chars)
        if strip_punct:
            lines = [_strip_punct(x) for x in lines]
            lines = [x for x in lines if x]
        if not lines:
            continue
        s_us = round(shot["start_frame"] * 1_000_000 / fps)
        e_us = round(shot["end_frame"] * 1_000_000 / fps)
        for item in allocate_lines(lines, s_us, e_us):
            item["shot_id"] = shot["id"]
            subtitles.append(item)
    return subtitles, "shot_captions" if subtitles else ""


def relocate(value, staging: Path, target: Path):
    """Only relocate strings rooted in this newly created staging directory."""
    if isinstance(value, dict):
        return {key: relocate(item, staging, target) for key, item in value.items()}
    if isinstance(value, list):
        return [relocate(item, staging, target) for item in value]
    if isinstance(value, str):
        normalized = value.replace("\\", "/")
        prefix = staging.as_posix()
        if normalized == prefix or normalized.startswith(prefix + "/"):
            return target.as_posix() + normalized[len(prefix):]
    return value


def relocate_backup(backup: Path, previous: Path) -> dict[Path, bytes]:
    snapshots = {}
    try:
        for filename in ("draft_content.json", "draft_info.json", "draft_meta_info.json"):
            path = backup / filename
            if not path.is_file():
                continue
            original = path.read_bytes()
            value = relocate(json.loads(original.decode("utf-8-sig")), previous, backup)
            if filename == "draft_meta_info.json":
                value.update(draft_name=backup.name, draft_fold_path=backup.as_posix())
            else:
                value["name"] = backup.name
            snapshots[path] = original
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    except BaseException:
        for path, original in snapshots.items():
            path.write_bytes(original)
        raise
    return snapshots


def export_plan(plan_path: Path, name: str, overwrite: bool = False,
                drafts_root: str | None = None, no_subtitles: bool = False) -> dict:
    plan_path = plan_path.resolve()
    plan = load_plan(plan_path)
    root = choose_drafts_root(drafts_root)
    root.mkdir(parents=True, exist_ok=True)
    name = safe_name(name)
    target = root / name
    if target.is_symlink() or not target.resolve().is_relative_to(root):
        raise ValueError("Draft target must remain inside the selected root")
    if target.exists() and not overwrite:
        raise FileExistsError("Draft name exists; use a new name")
    if target.exists() and not target.is_dir():
        raise FileExistsError("Draft target is not a directory")
    staging_name = ".story-studio-" + uuid.uuid4().hex
    staging = root / staging_name
    warnings = []
    cues: list[dict] = []
    subtitle_source = ""
    # 字幕在音轨处理之后派生：音频尾部延长会改写末镜 end_frame，字幕必须据此对齐。
    backup = None
    backup_snapshots = {}
    try:
        script = draft.DraftFolder(str(root)).create_draft(
            staging_name, plan["width"], plan["height"], plan["fps"], maintrack_adsorb=False
        )
        materials = staging / "materials"
        materials.mkdir()
        audio = None
        if plan.get("audio"):
            audio = draft.AudioMaterial(str(copy_material(plan["audio"], materials)))
            if abs(audio.duration / 1_000_000 - plan["audio_duration"]) > 1 / plan["fps"] + 0.001:
                raise ValueError("Audio duration probes disagree by more than one frame")
            if audio.duration > round(plan["duration"] * 1_000_000):
                last = plan["shots"][-1]
                end_frame = math.ceil(audio.duration * plan["fps"] / 1_000_000)
                if not last.get("image") or end_frame - last["end_frame"] > 1:
                    raise ValueError("Recheck the final shot: it does not fully cover narration")
                last.update(end_frame=end_frame, frames=end_frame-last["start_frame"],
                            end=end_frame/plan["fps"], duration_s=(end_frame-last["start_frame"])/plan["fps"])
                plan["duration"] = end_frame/plan["fps"]
                resolve_plan_motion(plan)
                warnings.append("Final photo extended by one frame to preserve full narration")
        # 字幕派生（默认开启）：首选每镜 caption，严格落在该镜显示区间内、逐行出现；
        # 无 caption 时回退旧的按镜/整段 SRT。--no-subtitles 显式关闭。
        if not no_subtitles:
            shot_cues, source = build_shot_subtitles(plan)
            if shot_cues:
                cues, subtitle_source = shot_cues, source
            elif plan.get("subtitles"):
                srt = parse_srt(Path(plan["subtitles"]))
                for cue in srt:
                    lines = _split_subclauses(cue["text"])
                    cues.extend(allocate_lines(
                        lines,
                        round(cue["start"] * 1_000_000),
                        round(cue["end"] * 1_000_000),
                    ))
                subtitle_source = "srt"
                if cues and max(c["end"] for c in cues) > plan["duration"] + 1 / plan["fps"]:
                    raise ValueError("Subtitles extend beyond the timeline")
        script.append_track(draft.TrackSpec(draft.TrackType.video, "VideoTrack"))
        for shot in plan["shots"]:
            source = shot.get("image") or shot["video"]
            copied = copy_material(source, materials)
            material = draft.VideoMaterial(str(copied))
            if shot.get("image") and material.material_type != "photo":
                raise ValueError(f"{shot['id']}: image was not classified as a photo")
            start = round(shot["start_frame"] * 1_000_000 / plan["fps"])
            end = round(shot["end_frame"] * 1_000_000 / plan["fps"])
            segment = draft.VideoSegment(material, draft.Timerange(start, end - start), volume=0)
            width, height = media_size(source)
            apply_motion(segment, shot, plan["fps"], cover_scale(width, height, plan["width"], plan["height"]))
            script.add_segment(segment, "VideoTrack")
        if audio is not None:
            script.append_track(draft.TrackSpec(draft.TrackType.audio, "Narration"))
            script.add_segment(draft.AudioSegment(audio, draft.Timerange(0, audio.duration)), "Narration")
        if cues:
            # cues 已是逐行拆好的最终列表：每行独立一个 TextSegment，读完消失换下一行；
            # 分镜来源下每行的 start/end 严格落在其 shot_id 对应分镜的显示区间内。
            script.append_track(draft.TrackSpec(draft.TrackType.text, "Subtitles"))
            for cue in cues:
                seg_start = round(cue["start"] * 1_000_000)
                seg_end = round(cue["end"] * 1_000_000)
                if seg_end <= seg_start:
                    continue
                sub_conf = plan.get("subtitle") or {}
                sub_size = sub_conf.get("size", 7.5)
                sub_align = sub_conf.get("align", 1)
                sub_wrap = sub_conf.get("auto_wrapping", False)
                sub_max_w = sub_conf.get("max_line_width", 0.95)
                sub_border_w = sub_conf.get("border_width", 40)
                sub_ty = sub_conf.get("transform_y", 0.6)
                sub_anim = sub_conf.get("anim")
                sub_anim_ratio = float(sub_conf.get("anim_ratio", 0.6))
                seg = draft.TextSegment(
                    cue["text"], draft.Timerange(seg_start, seg_end - seg_start),
                    style=draft.TextStyle(size=sub_size, align=sub_align,
                                          auto_wrapping=sub_wrap, max_line_width=sub_max_w),
                    border=draft.TextBorder(width=sub_border_w),
                    clip_settings=draft.ClipSettings(transform_y=sub_ty),
                )
                if sub_anim:
                    # 入场动画（如「逐字显影」）：时长取该行时长的一定比例，逐字播完即静止
                    intro = getattr(draft.TextIntro, str(sub_anim), None)
                    if intro is None:
                        raise ValueError(f"Unknown TextIntro animation: {sub_anim}")
                    anim_us = min(int((seg_end - seg_start) * sub_anim_ratio),
                                  round(float(sub_conf.get("anim_max_sec", 1.2)) * 1_000_000))
                    seg.add_animation(intro, duration=max(anim_us, 200_000))
                script.add_segment(seg, "Subtitles")
                # pyJianYingDraft 0.3.1 只在 VideoSegment 分支登记 animations 素材，
                # 文字片段的动画引用会悬空，这里补登记，否则动画不生效。
                if getattr(seg, "animations_instance", None) is not None \
                        and seg.animations_instance not in script.materials:
                    script.materials.animations.append(seg.animations_instance)
        script.save()
        content_path = staging / "draft_content.json"
        content = relocate(json.loads(content_path.read_text(encoding="utf-8")), staging, target)
        content["name"] = name
        payload = json.dumps(content, ensure_ascii=False, indent=2)
        content_path.write_text(payload, encoding="utf-8")
        (staging / "draft_info.json").write_text(payload, encoding="utf-8")
        meta_path = staging / "draft_meta_info.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        now = int(time.time() * 1_000_000)
        meta.update(draft_name=name, draft_fold_path=target.as_posix(), draft_root_path=root.as_posix(),
                    draft_timeline_materials_size_=sum(p.stat().st_size for p in materials.iterdir()),
                    tm_draft_create=now, tm_draft_modified=now,
                    tm_duration=content["duration"], draft_id=content.get("id", uuid.uuid4().hex))
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        if target.exists():
            backup = root / (name + ".backup-" + uuid.uuid4().hex[:8])
            if not backup.resolve().is_relative_to(root):
                raise ValueError("Backup target escapes drafts root")
            target.rename(backup)
            backup_snapshots = relocate_backup(backup, target)
        staging.rename(target)
        info = {
            "backend": "pyJianYingDraft",
            "backend_version": importlib.metadata.version("pyJianYingDraft"),
            "draft_name": name, "draft_path": str(target),
            "draft_info": str(target / "draft_info.json"),
            "draft_content": str(target / "draft_content.json"),
            "width": plan["width"], "height": plan["height"], "fps": plan["fps"],
            "duration": content["duration"] / 1_000_000, "shots": len(plan["shots"]),
            "audio": bool(plan.get("audio")), "subtitles": bool(cues),
            "subtitle_source": subtitle_source, "subtitle_lines": len(cues),
            "subtitle_shots": len({c["shot_id"] for c in cues if c.get("shot_id")}),
            "subtitle_cues": len(cues), "motion": "frame_sampled_easing",
            "warnings": warnings,
        }
        if backup:
            info["previous_draft_backup"] = str(backup)
        (plan_path.parent / "jianying_draft.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        (plan_path.parent / "resolved_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        return info
    except BaseException:
        if staging.is_dir() and staging.parent.resolve() == root and staging.name == staging_name:
            shutil.rmtree(staging)
        if backup is not None and backup.is_dir() and not target.exists():
            for path, original in backup_snapshots.items():
                path.write_bytes(original)
            backup.rename(target)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--name")
    parser.add_argument("--drafts-root")
    parser.add_argument("--overwrite", action="store_true", help="Keep the previous draft as a backup before replacing")
    parser.add_argument("--no-subtitles", action="store_true")
    args = parser.parse_args()
    path = args.plan.resolve()
    name = args.name or f"{path.parent.parent.parent.name}_{path.parent.name}"
    print(json.dumps(export_plan(path, name, args.overwrite, args.drafts_root, args.no_subtitles), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

