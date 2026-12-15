"""用 Coli 逐字 timestamps 直接对齐分镜。
每镜的 narration 在 ASR tokens 中找起始位置，下一镜起始即为本镜结束。
"""
import json, difflib
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
asr = json.loads((ROOT / "alignment_v1/coli_asr.json").read_text(encoding="utf-8"))
sb = json.loads((ROOT / "STORYBOARD.json").read_text(encoding="utf-8"))

tokens = asr["tokens"]
ts = asr["timestamps"]
duration = asr["duration"]

def norm(s):
    return "".join(c.lower() for c in s if '一' <= c <= '鿿' or c.isalnum())

asr_norm = norm("".join(tokens))
# 维护 norm 索引 → token 索引的映射
norm_to_tok = []
for i, t in enumerate(tokens):
    n = norm(t)
    for _ in n:
        norm_to_tok.append(i)

print(f"ASR normalized length: {len(asr_norm)}, tokens: {len(tokens)}")

# 按顺序查找每镜起始
aligned = []
search_from = 0
for shot in sb["shots"]:
    narr = norm(shot["narration"])
    # 取前 6 字作为锚
    anchor = narr[:6]
    if not anchor:
        continue
    # 在 ASR 中查找
    pos = asr_norm.find(anchor, search_from)
    if pos < 0:
        # 模糊：用 difflib 在窗口内找最相似
        window = 80
        best_pos, best_score = -1, 0
        for i in range(search_from, min(search_from + window, len(asr_norm) - len(anchor))):
            chunk = asr_norm[i:i+len(anchor)]
            score = difflib.SequenceMatcher(None, anchor, chunk).ratio()
            if score > best_score:
                best_score = score
                best_pos = i
        if best_score < 0.6:
            print(f"  WARN: {shot['id']} anchor '{anchor}' not found, best score {best_score:.2f}")
        pos = best_pos
    tok_idx = norm_to_tok[pos]
    start = ts[tok_idx]
    aligned.append({"shot": shot, "start": start, "tok_idx": tok_idx})
    search_from = pos + len(anchor)

# 计算 end
for i, a in enumerate(aligned):
    end = aligned[i+1]["start"] if i+1 < len(aligned) else duration
    a["end"] = end

# 输出
out_dir = ROOT / "alignment_fuzzy_v1"
out_dir.mkdir(exist_ok=True)
result = {
    "audio": "narration.mp3",
    "duration": duration,
    "matched": len(aligned),
    "total_shots": len(sb["shots"]),
    "shots": [
        {
            **a["shot"],
            "audio_start": round(a["start"], 3),
            "audio_end": round(a["end"], 3),
            "start": round(a["start"], 3),
            "end": round(a["end"], 3),
            "alignment_source": "fuzzy-char-timestamp",
        }
        for a in aligned
    ],
}
(out_dir / "alignment.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)

print(f"\nMatched {len(aligned)}/{len(sb['shots'])} shots, duration {duration}s")
for a in aligned:
    dur = a["end"] - a["start"]
    flag = " ⚠️ >5s" if dur > 5.5 else ""
    print(f"  {a['shot']['id']}  {a['start']:6.2f} → {a['end']:6.2f}  ({dur:5.2f}s){flag}  {a['shot']['narration'][:24]}")
