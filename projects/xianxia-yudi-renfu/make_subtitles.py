"""按 plan.json 的时间轴 + STORYBOARD 的 narration，拆成逐行字幕 SRT。
每镜 narration 按标点拆段，时间按段字数比例分配。"""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent
plan = json.loads((root / 'edit/v1/plan.json').read_text(encoding='utf-8'))
sb = json.loads((root / 'STORYBOARD.json').read_text(encoding='utf-8'))
anchors = {s['start_anchor']: s for s in sb['shots']}

def split_clauses(text: str):
    """按标点拆成短段，不超过 18 字。"""
    clauses = []
    buf = ''
    for ch in text:
        buf += ch
        if ch in '，。！？、：——' and len(buf) >= 4:
            clauses.append(buf.strip('，。！？、：—— '))
            buf = ''
    if buf.strip():
        clauses.append(buf.strip('，。！？、：—— '))
    # 长段再切
    result = []
    for c in clauses:
        if len(c) > 18:
            for i in range(0, len(c), 15):
                result.append(c[i:i+15])
        else:
            result.append(c)
    return [c for c in result if c]

def fmt(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t - h*3600 - m*60
    ms = int(round((s - int(s)) * 1000))
    return f"{h:02d}:{m:02d}:{int(s):02d},{ms:03d}"

srt_lines = []
idx = 1
for shot in plan['shots']:
    shot_id = shot['id']
    anchor = shot['anchor']
    if anchor not in anchors:
        continue
    narration = anchors[anchor]['narration']
    start = shot['start']
    end = shot['end']
    duration = end - start

    clauses = split_clauses(narration)
    total_chars = sum(len(c) for c in clauses) or 1

    cur = start
    for c in clauses:
        seg_dur = duration * (len(c) / total_chars)
        seg_dur = max(seg_dur, 0.5)  # 至少 0.5s
        seg_end = cur + seg_dur
        if seg_end > end:
            seg_end = end
        srt_lines.append(str(idx))
        srt_lines.append(f"{fmt(cur)} --> {fmt(seg_end)}")
        srt_lines.append(c)
        srt_lines.append('')
        idx += 1
        cur = seg_end

out = root / 'edit/v1/shot_subtitles.srt'
out.write_text('\n'.join(srt_lines), encoding='utf-8')
print(f"Subtitles: {idx-1} segments → {out}")
