#!/usr/bin/env python3
"""Produce narrationN.mp3 from manuscriptN.txt with free local edge-tts.

No API key, no .voice.json: downstream alignment resolves the audio hash
directly from the MP3 via voice_source.py.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "voice_source.json"
FFMPEG = Path("/Users/wzm/.local/share/story-studio/tools/ffmpeg/bin/ffmpeg")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_duration(path: Path) -> str:
    if not FFMPEG.is_file():
        return "unknown"
    p = subprocess.run([str(FFMPEG), "-i", str(path), "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+:\d+:\d+\.\d+)", p.stderr)
    return m.group(1) if m else "unknown"


async def synthesize(text: str, voice: str, rate: str, out: Path) -> int:
    import edge_tts  # imported lazily so --help works without the dependency

    communicate = edge_tts.Communicate(text, voice, rate=rate)
    n = 0
    with out.open("wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
                n += len(chunk["data"])
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, help="episode number, e.g. 18")
    ap.add_argument("--force", action="store_true", help="overwrite an existing narrationN.mp3")
    args = ap.parse_args()
    ep = args.ep
    if ep < 1:
        raise SystemExit("--ep must be >= 1")

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    voice, rate = cfg["voice"], cfg["rate"]
    src = ROOT / f"manuscript{ep}.txt"
    out = ROOT / f"narration{ep}.mp3"
    if not src.is_file():
        raise SystemExit(f"missing manuscript: {src}")
    if out.exists() and not args.force:
        raise SystemExit(f"refusing to overwrite existing audio: {out} (use --force if intended)")

    text = src.read_text(encoding="utf-8").strip()
    n = asyncio.run(synthesize(text, voice, rate, out))
    if n < 1024:
        out.unlink(missing_ok=True)
        raise RuntimeError("edge-tts returned no usable audio; please retry")

    print(json.dumps({
        "episode": ep,
        "engine": cfg["engine"],
        "voice": voice,
        "rate": rate,
        "manuscript": src.name,
        "audio": out.name,
        "bytes": n,
        "duration": probe_duration(out),
        "audio_sha256": sha256(out),
        "voice_json": "not created (provided MP3 mode)",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
