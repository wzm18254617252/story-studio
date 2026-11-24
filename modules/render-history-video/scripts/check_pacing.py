"""节奏复核：检查 plan.json 里每镜的显示时长是否落在经验区间（只诊断，不改）。

【这个文件是干什么的】
读 plan.json 的 start/end，算出每镜时长，标出"过长/过短/忽长忽短/连续短镜/
结尾过载"等问题，输出 status=review_required 或 within_timing_guidelines。
注意依据只是【显示时间】，不对齐口播、不判断图片语义（语义在 semantic-alignment）。

【🎛️ 想改节奏阈值】
都在 check() 函数里，这些数字是经验值，可按赛道调整：
- 单镜 5~12 秒算典型，<3 或 >16 秒告警
- 相对失衡：<0.5 倍均值 或 >1.6 倍均值
- 相邻镜时长差 >2 倍、连续 3 镜 <5 秒、结尾 2 镜占比过高 都告警
要留例外时，在某镜写 "pacing_exception": "理由" 字段（本脚本会原样记录，
提示人工复核时考虑到）。退出码：0=都合格，1=有告警，2=输入无效。
"""
import argparse
import json
import math
import statistics
from pathlib import Path


def check(plan):
    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("shots must be a nonempty list")
    durations, rows, warnings = [], [], []
    cursor = 0.0
    ids = set()
    for shot in shots:
        sid = shot.get("id")
        if not isinstance(sid, str) or not sid or sid in ids:
            raise ValueError("missing or duplicate shot id")
        ids.add(sid)
        start, end = shot.get("start"), shot.get("end")
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in (start, end)):
            raise ValueError(f"{sid}: finite numeric start/end required")
        if abs(start - cursor) > 1e-6 or end <= start:
            raise ValueError(f"{sid}: timeline must be positive, continuous and start at zero")
        duration = end - start
        durations.append(duration)
        rows.append({"id": sid, "duration": round(duration, 3),
                     "exception": shot.get("pacing_exception")})
        cursor = end
    mean = statistics.mean(durations)
    cumulative = 0.0
    for i, duration in enumerate(durations):
        sid = rows[i]["id"]
        def warn(code):
            warnings.append({"code": code, "id": sid})
        if duration < 5 or duration > 12:
            warn("outside_typical_5_12_seconds")
        if duration < 3 or duration > 16:
            warn("very_short" if duration < 3 else "very_long")
        if duration < 0.5 * mean or duration > 1.6 * mean:
            warn("relative_imbalance")
        if i and max(duration, durations[i-1]) / min(duration, durations[i-1]) > 2:
            warn("adjacent_duration_jump")
        if i >= 2 and all(d < 5 for d in durations[i-2:i+1]):
            warn("three_consecutive_short_shots")
        cumulative += duration
        if i < len(durations)-1 and abs(cumulative / mean - (i+1)) > 1 + 1e-9:
            warn("cumulative_imbalance")
    tail_count = min(2, len(durations))
    tail_share = sum(durations[-tail_count:]) / cursor
    if tail_share > 1.6 * tail_count / len(durations) + 1e-9:
        warnings.append({"code": "tail_overloaded"})
    return {"status": "review_required" if warnings else "within_timing_guidelines",
            "basis": "plan_display_times_not_semantic_verification",
            "count": len(durations), "total_seconds": cursor,
            "min_seconds": min(durations), "max_seconds": max(durations),
            "median_seconds": statistics.median(durations), "mean_seconds": mean,
            "tail_share": tail_share, "shots": rows, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.plan.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(json.dumps({"status": "invalid_input", "error": str(exc)}))
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 1 if result["warnings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
