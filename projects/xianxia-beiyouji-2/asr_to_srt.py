"""把 Coli ASR 逐字 timestamps 转成 SRT（按标点分句）。"""
import json, re
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
asr = json.loads((ROOT / "alignment_v1/coli_asr.json").read_text(encoding="utf-8"))
tokens = asr["tokens"]
ts = asr["timestamps"]
assert len(tokens) == len(ts), f"tokens {len(tokens)} != ts {len(ts)}"

# 按句末标点拆句
END_PUNCT = set("。！？!?")
sentences = []
cur_start_idx = 0
cur_text = []
for i, (tok, t) in enumerate(zip(tokens, ts)):
    cur_text.append(tok)
    if tok in END_PUNCT:
        sentences.append({
            "start": ts[cur_start_idx],
            "end": ts[i] + 0.30,
            "text": "".join(cur_text).strip(),
            "start_idx": cur_start_idx,
            "end_idx": i,
        })
        cur_start_idx = i + 1
        cur_text = []
if cur_text:
    sentences.append({
        "start": ts[cur_start_idx],
        "end": ts[-1] + 0.30,
        "text": "".join(cur_text).strip(),
        "start_idx": cur_start_idx,
        "end_idx": len(tokens) - 1,
    })

# 输出 SRT
srt_lines = []
for i, s in enumerate(sentences, 1):
    def fmt(sec):
        sec = max(0.0, sec)
        h = int(sec // 3600); m = int((sec % 3600) // 60)
        ss = int(sec % 60); ms = int(round((sec % 1) * 1000))
        return f"{h:02d}:{m:02d}:{ss:02d},{ms:03d}"
    srt_lines.append(f"{i}\n{fmt(s['start'])} --> {fmt(s['end'])}\n{s['text']}\n")

srt_path = ROOT / "alignment_v1/transcript.srt"
srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

# 同时输出 timing.json 给 alignment.py 用
timing = {
    "duration": asr["duration"],
    "cues": [{"start": s["start"], "end": s["end"], "text": s["text"]} for s in sentences],
}
(ROOT / "alignment_v1/timing.json").write_text(
    json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8"
)

print(f"Sentences: {len(sentences)}")
for s in sentences:
    print(f"  {s['start']:6.2f} → {s['end']:6.2f}  ({s['end']-s['start']:5.2f}s)  {s['text'][:30]}")
print(f"SRT: {srt_path}")
