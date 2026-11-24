"""宽容对齐：把 STORYBOARD 每镜的 start_anchor 和 SRT cues 做模糊匹配，得到真实时间边界。
直接跑，零依赖（只有标准库）。"""
import argparse, difflib, json, re
from pathlib import Path


def norm(s: str) -> str:
    out = []
    for c in s:
        if '\u4e00' <= c <= '\u9fff' or c.isalnum():
            out.append(c.lower())
    return ''.join(out)


def find_best_match(anchor: str, cues: list, start_from: int = 0) -> int:
    a_norm = norm(anchor)
    best_idx, best_score = -1, 0
    for i in range(start_from, len(cues)):
        c_norm = norm(cues[i]['text'])
        if not c_norm:
            continue
        if a_norm in c_norm or c_norm[:len(a_norm)//2] in a_norm:
            score = 0.95
        else:
            score = difflib.SequenceMatcher(None, a_norm, c_norm).ratio()
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--storyboard', required=True, type=Path)
    ap.add_argument('--timing', required=True, type=Path)
    ap.add_argument('--out-dir', required=True, type=Path)
    args = ap.parse_args()

    sb = json.loads(args.storyboard.read_text(encoding='utf-8'))
    timing = json.loads(args.timing.read_text(encoding='utf-8'))
    cues = timing['cues']
    duration = timing['duration']
    shots = sb['shots']

    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    last_cue_idx = -1
    aligned = []
    matched_cues = []

    for shot in shots:
        anchor = shot.get('start_anchor', '')
        if not anchor:
            continue
        idx = find_best_match(anchor, cues, start_from=last_cue_idx + 1)
        if idx < 0:
            idx = find_best_match(anchor, cues, start_from=0)
        if idx < 0:
            continue
        last_cue_idx = idx
        cue = cues[idx]
        matched_cues.append({
            'shot_id': shot['id'], 'cue_idx': idx, 'cue_start': cue['start'],
            'cue_text': cue['text'], 'anchor': anchor,
        })
        aligned.append((shot, cue['start']))

    # 计算每镜 end（下一个 start）
    final_shots = []
    for i, (shot, start) in enumerate(aligned):
        end = aligned[i + 1][1] if i + 1 < len(aligned) else duration
        final_shots.append({
            **shot,
            'audio_start': round(start, 3),
            'audio_end': round(end, 3),
            'start': round(start, 3),
            'end': round(end, 3),
            'alignment_source': 'fuzzy-srt-cue-match',
        })

    (out / 'alignment.json').write_text(json.dumps({
        'audio': 'narration.mp3',
        'duration': duration,
        'matched': len(final_shots),
        'total_shots': len(shots),
        'cue_matches': matched_cues,
        'shots': final_shots,
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"Total shots: {len(shots)}, matched: {len(final_shots)}, duration: {duration}s")
    for s in final_shots:
        dur = s['audio_end'] - s['audio_start']
        print(f"  {s['id']}  {s['audio_start']:7.2f} → {s['audio_end']:7.2f}  ({dur:5.2f}s)  {s['start_anchor'][:22]}")
    print(f"Output: {out / 'alignment.json'}")


if __name__ == '__main__':
    main()
