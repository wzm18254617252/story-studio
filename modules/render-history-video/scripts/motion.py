"""运镜曲线模块：Ken Burns 缓慢推拉 + 切点冲击缩放（punch zoom）。

【这个文件是干什么的】
本模块是「本地渲染 render.py」和「剪映草稿导出 export_jianying.py」两种出片方式
共享的【唯一运镜算法来源】。也就是说：改这里，两种导出方式会同时生效。
这是用户调"画面动感"时最该看的文件。

【三个核心概念】
1. zoom（缓慢推拉）：每张图从镜头 start 到 end 连续走完一段缩放，中途不停顿，
   走完整个镜头停留时间。默认约每秒 0.6~0.75% 幅度（16~20 秒走完约 12%）。
   zoom 是 [起始倍数, 结束倍数]，[1.0, 1.14] 表示从原尺寸缓慢推近到 1.14 倍。
2. cut_punch（切点冲击）：在两镜硬切处，出镜镜头额外推近（punch_out），
   进镜镜头从更近处慢慢拉回（punch_in），营造冲击感；但都用缓动慢慢走，
   不是瞬间跳变，所以不会有生硬的"闪切"感。
3. cut_punch_anim=False：默认【不用】剪映自带的「动感缩小/放大」入场出场动画，
   因为它们会在切点闪一帧黑。冲击只靠缩放关键帧实现。

【🎛️ 可自定义设置 —— 直接改下面的 DEFAULTS 字典】
- cut_punch：是否启用切点冲击总开关（默认 True；短于 5 秒的镜头会自动关闭）
- punch_in：进镜拉回的起始放大倍数（默认 1.50，越大冲击越强）
- punch_in_dur：进镜拉回持续秒数（默认 1.80，越长越柔）
- punch_out：出镜推近的放大倍数（默认 1.28）
- punch_out_dur：出镜推近持续秒数（默认 1.00）
- cut_punch_anim：是否改用剪映动画（默认 False，不建议开，会闪黑）
另外也可以在 plan.json 里做计划级覆盖，或在某一镜里写同名字段做单镜覆盖。
"""
from __future__ import annotations

import math

# 运镜默认参数。用户想改"整体运镜手感"时，改这里最方便。
# 这些值会被 resolve_plan_motion() 写进 plan.json（仅填补缺失项），
# 单镜或整部片的 plan.json 里若已有同名字段，则以 plan.json 的值优先。
DEFAULTS = {
    "cut_punch": True,       # 切点冲击缩放总开关：True=开启
    "punch_in": 1.50,        # 进镜（新镜头开始）拉回的起始缩放倍数，越大冲击越强
    "punch_in_dur": 1.80,    # 进镜拉回用时（秒），越长越柔和
    "punch_out": 1.28,       # 出镜（旧镜头结束）推近到的缩放倍数
    "punch_out_dur": 1.00,   # 出镜推近用时（秒）
    "cut_punch_anim": False, # 是否叠加剪映"动感缩小/放大"动画，默认关（会闪黑帧）
}

def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _finite(value, lo: float, hi: float, name: str, sid: str) -> float:
    v = float(value)
    if not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f"{sid}: {name} must be a finite value in {lo}..{hi}")
    return v


def ease_out_cubic(u: float) -> float:
    u = _clamp(u, 0.0, 1.0)
    return 1.0 - (1.0 - u) ** 3


def ease_in_cubic(u: float) -> float:
    u = _clamp(u, 0.0, 1.0)
    return u ** 3


def smoothstep(u: float) -> float:
    u = _clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def resolve_plan_motion(plan: dict) -> None:
    """Fill punch fields on the plan and every shot. Mutates plan in place."""
    plan.setdefault("cut_punch", DEFAULTS["cut_punch"])
    plan.setdefault("punch_in", DEFAULTS["punch_in"])
    plan.setdefault("punch_in_dur", DEFAULTS["punch_in_dur"])
    plan.setdefault("punch_out", DEFAULTS["punch_out"])
    plan.setdefault("punch_out_dur", DEFAULTS["punch_out_dur"])
    plan.setdefault("cut_punch_anim", DEFAULTS["cut_punch_anim"])

    plan["punch_in"] = _finite(plan["punch_in"], 1.0, 3.0, "punch_in", "plan")
    plan["punch_out"] = _finite(plan["punch_out"], 1.0, 3.0, "punch_out", "plan")
    plan["punch_in_dur"] = _finite(plan["punch_in_dur"], 0.0, 4.0, "punch_in_dur", "plan")
    plan["punch_out_dur"] = _finite(plan["punch_out_dur"], 0.0, 3.0, "punch_out_dur", "plan")

    shots = plan["shots"]
    n = len(shots)
    for i, shot in enumerate(shots):
        sid = shot["id"]
        dur = float(shot.get("duration_s", shot["end"] - shot["start"]))
        image_shot = bool(shot.get("image"))
        default_on = bool(plan["cut_punch"]) and image_shot and dur >= 5.0
        enabled = bool(shot.get("cut_punch", default_on))

        pin = _finite(shot.get("punch_in", plan["punch_in"]), 1.0, 3.0, "punch_in", sid)
        pout = _finite(shot.get("punch_out", plan["punch_out"]), 1.0, 3.0, "punch_out", sid)
        pin_dur = _finite(
            shot.get("punch_in_dur", plan["punch_in_dur"]), 0.0, 4.0, "punch_in_dur", sid
        )
        pout_dur = _finite(
            shot.get("punch_out_dur", plan["punch_out_dur"]), 0.0, 3.0, "punch_out_dur", sid
        )

        pin_dur = min(pin_dur, dur * 0.40, 2.2)
        pout_dur = min(pout_dur, dur * 0.28, 1.4)
        if pin_dur + pout_dur > dur * 0.55 and dur > 0:
            scale = (dur * 0.55) / (pin_dur + pout_dur)
            pin_dur *= scale
            pout_dur *= scale

        has_in = enabled and pin > 1.001 and pin_dur >= 0.10 and dur >= 0.55
        has_out = (
            enabled
            and i < n - 1
            and pout > 1.001
            and pout_dur >= 0.08
            and dur >= 0.70
        )
        anim = bool(shot.get("cut_punch_anim", plan["cut_punch_anim"])) and enabled

        shot.update(
            duration_s=dur,
            cut_punch=enabled,
            punch_in=pin,
            punch_out=pout,
            punch_in_dur=pin_dur if has_in else 0.0,
            punch_out_dur=pout_dur if has_out else 0.0,
            has_punch_in=has_in,
            has_punch_out=has_out,
            cut_punch_anim=anim,
        )


def zoom_at(shot: dict, t_rel: float, duration_s: float | None = None) -> float:
    """Zoom at t seconds from the start of the shot, including cut punch."""
    z0, z1 = (float(shot["zoom"][0]), float(shot["zoom"][1]))
    dur = float(duration_s if duration_s is not None else shot.get("duration_s", 0.0))
    if dur <= 0:
        return z0
    t = _clamp(float(t_rel), 0.0, dur)
    tin = float(shot["punch_in_dur"]) if shot.get("has_punch_in") else 0.0
    out_len = float(shot["punch_out_dur"]) if shot.get("has_punch_out") else 0.0
    t_out = dur - out_len

    if tin > 1e-6 and t <= tin:
        z_from = z0 * float(shot["punch_in"])
        return z_from + (z0 - z_from) * ease_out_cubic(t / tin)
    if out_len > 1e-6 and t >= t_out:
        z_to = z1 * float(shot["punch_out"])
        return z1 + (z_to - z1) * ease_in_cubic((t - t_out) / out_len)
    span = t_out - tin
    if span <= 1e-6:
        return z0
    return z0 + (z1 - z0) * smoothstep((t - tin) / span)
