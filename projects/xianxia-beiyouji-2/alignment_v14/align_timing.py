#!/usr/bin/env python3
"""Anchor shots to measured Coli token onsets (no interpolation).

Supports both Doubao narration (with .voice.json) and provided MP3 (no .voice.json).
"""
import argparse
import difflib
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
sys.path.insert(0, str(ROOT))
from voice_source import resolve_voice


def strip_ws(s: str) -> str:
    return "".join(s.split())


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True)
    ep = ap.parse_args().ep
    if ep < 1:
        raise SystemExit("--ep must be >= 1")
    SB = ROOT / f"STORYBOARD{ep}.json"
    ASR = ROOT / f"alignment_v{ep}/coli_asr.json"
    AUDIO = ROOT / f"narration{ep}.mp3"
    EVIDENCE = ROOT / f"alignment_v{ep}/timing_alignment.json"
    voice = resolve_voice(ep)

    sb = json.loads(SB.read_text(encoding="utf-8"))
    asr = json.loads(ASR.read_text(encoding="utf-8"))
    tokens, times, duration = asr["tokens"], asr["timestamps"], float(asr["duration"])
    assert len(tokens) == len(times), "token/timestamp count mismatch"
    assert all(times[i] <= times[i + 1] for i in range(len(times) - 1))

    manuscript = strip_ws(sb["manuscript"])
    asr_text = strip_ws("".join(tokens))
    assert len(asr_text) == len(tokens)
    sim = difflib.SequenceMatcher(None, manuscript, asr_text, autojunk=False)
    matching = [b for b in sim.get_matching_blocks() if b.size > 0]
    print("ep", ep, "asr similarity", round(sim.ratio(), 4), "matching blocks", len(matching))

    char_to_asr = {}
    for a, b, size in matching:
        for k in range(size):
            char_to_asr.setdefault(a + k, b + k)

    cursor = 0
    anchors = []
    for shot in sb["shots"]:
        narration = strip_ws(shot["narration"])
        pos = manuscript.find(narration, cursor)
        if pos < 0:
            raise RuntimeError(f"narration not found at cursor {cursor}: {shot['id']}")
        cursor = pos + len(narration)
        mapped = [char_to_asr.get(pos + k) for k in range(len(narration))]
        mapped = [v for v in mapped if v is not None]
        if not mapped:
            raise RuntimeError(f"no matching ASR token for {shot['id']}")
        anchors.append({
            "id": shot["id"],
            "manuscript_span": [pos, cursor],
            "matched_chars": len(mapped),
            "total_chars": len(narration),
            "match_ratio": round(len(mapped) / len(narration), 4),
            "first_token": min(mapped),
            "last_token": max(mapped),
        })

    boundaries = [0.0] + [times[a["first_token"]] for a in anchors[1:]] + [duration]
    assert all(boundaries[i] <= boundaries[i + 1] for i in range(len(boundaries) - 1)), boundaries

    assert sha256(AUDIO) == voice["audio_sha256"], "audio hash drift"
    sb["timing_status"] = "aligned"
    sb["timing_basis"] = "coli_token_onsets"
    sb["audio_file"] = AUDIO.name
    sb["audio_duration"] = duration
    sb["audio_sha256"] = voice["audio_sha256"]
    sb["voice_mode"] = voice["voice_mode"]
    sb["voice_label"] = voice["voice_label"]
    sb["asr_similarity"] = round(sim.ratio(), 4)
    sb["asr_model"] = asr.get("model")

    for i, shot in enumerate(sb["shots"]):
        a = anchors[i]
        start, end = boundaries[i], boundaries[i + 1]
        shot["audio_start"] = round(start, 3)
        shot["audio_end"] = round(end, 3)
        shot["duration"] = round(end - start, 3)
        shot["timing_status"] = "measured"
        shot["timing_anchor"] = "first_matched_token_onset" if i else "audio_start"
        a["audio_start"] = shot["audio_start"]
        a["audio_end"] = shot["audio_end"]
        a["duration"] = shot["duration"]
        print(f"{shot['id']} {start:7.3f} -> {end:7.3f} ({end-start:5.2f}s) match={a['match_ratio']:.2f} token@{times[a['first_token']]:.3f}")

    SB.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    EVIDENCE.write_text(json.dumps({
        "audio": AUDIO.name,
        "audio_sha256": voice["audio_sha256"],
        "voice_mode": voice["voice_mode"],
        "voice_label": voice["voice_label"],
        "duration": duration,
        "asr_similarity": round(sim.ratio(), 4),
        "boundary_basis": "measured Coli token onsets; start=0.0, end=audio_duration",
        "shots": anchors,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("aligned", len(sb["shots"]), "shots; total", duration, "s")


if __name__ == "__main__":
    main()
