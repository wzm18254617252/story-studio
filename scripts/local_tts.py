#!/usr/bin/env python3
"""全局默认配音：本机免费 edge-tts（云健 zh-CN-YunjianNeural，-5%）。

【这个文件是干什么的】
替代 doubao_tts.py 作为所有故事项目的默认配音入口。无需 API Key、不产生费用、
不写 .voice.json（下游按「自备 MP3」路线直接计算音频 SHA-256 并接续 Coli 逐字转录）。

默认配置存在用户数据目录 ~/.local/share/story-studio/tts_default.json
（不在技能源码目录），可用 --voice / --rate 单次覆盖。

【典型用法】
  python local_tts.py --text-file <项目>/manuscript.txt --output <项目>/narration.mp3
  python local_tts.py --text-file <项目>/manuscript.txt --output <项目>/narration.mp3 --dry-run
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from studio_runtime import activate_runtime, data_dir, find_executable

FALLBACK = {
    "engine": "edge-tts-local",
    "voice": "zh-CN-YunjianNeural",
    "rate": "-5%",
    "voice_label": "本机 edge-tts 云健（zh-CN-YunjianNeural，-5%）",
    "voice_confirmed": True,
}


def default_profile() -> dict:
    path = data_dir() / "tts_default.json"
    if path.is_file():
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(value, dict):
            raise ValueError("tts_default.json must be a JSON object")
        return dict(FALLBACK, **value)
    return dict(FALLBACK)


def probe_duration(path: Path) -> str:
    ffprobe = find_executable("ffprobe")
    ffmpeg = find_executable("ffmpeg")
    tool = ffprobe or ffmpeg
    if not tool:
        return "unknown"
    cmd = ([tool, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)]
           if tool == ffprobe else [tool, "-i", str(path), "-f", "null", "-"])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if tool == ffprobe:
        return proc.stdout.strip()
    match = re.search(r"Duration:\s*(\d+:\d+:\d+\.\d+)", proc.stderr)
    return match.group(1) if match else "unknown"


async def synthesize(text: str, voice: str, rate: str, out: Path) -> int:
    import edge_tts  # imported lazily so --help and --dry-run work without the dependency

    last_error = None
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, voice, rate=rate)
            total = 0
            with out.open("wb") as handle:
                async for chunk in communicate.stream():
                    if chunk.get("type") == "audio":
                        handle.write(chunk["data"])
                        total += len(chunk["data"])
            if total >= 1024:
                return total
            last_error = "empty audio stream"
        except Exception as exc:  # transient edge-tts WebSocket failures
            last_error = str(exc)
        if attempt < 2:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"local edge-tts failed after 3 attempts: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--voice", default=None, help="override default edge-tts voice ID")
    parser.add_argument("--rate", default=None, help="override default rate, e.g. -5%")
    parser.add_argument("--force", action="store_true", help="overwrite an existing output MP3")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    profile = default_profile()
    voice = args.voice or profile["voice"]
    rate = args.rate or profile["rate"]
    text = args.text_file.read_text(encoding="utf-8-sig").strip()
    if not text or args.output.suffix.lower() != ".mp3":
        print(json.dumps({"ready": False, "error": "A nonempty text file and .mp3 output are required"},
                         ensure_ascii=False))
        return 2
    if args.output.exists() and not args.force:
        print(json.dumps({"ready": False, "error": f"Output exists: {args.output}; use --force to overwrite"},
                         ensure_ascii=False))
        return 2

    report = {
        "engine": profile["engine"],
        "voice": voice,
        "rate": rate,
        "voice_label": profile["voice_label"],
        "text_file": str(args.text_file.resolve()),
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "characters": len(text),
        "voice_confirmed": True,
        "billed": False,
    }
    if args.dry_run:
        print(json.dumps(dict(report, network=False, output=None), ensure_ascii=False, indent=2))
        return 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    total = asyncio.run(synthesize(text, voice, rate, args.output))
    report.update({
        "output": str(args.output.resolve()),
        "bytes": total,
        "duration": probe_duration(args.output),
        "audio_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "voice_json": "not created (provided MP3 mode)",
    })
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    activate_runtime()
    raise SystemExit(main())
