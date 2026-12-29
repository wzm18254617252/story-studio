#!/usr/bin/env python3
"""Resolve audio hash and voice provenance for the audio-first workflow.

Compatible with both:
- Doubao-generated narration (narrationN.mp3 + narrationN.voice.json), and
- User-provided / local free TTS MP3 (narrationN.mp3 with no .voice.json).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "voice_source.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_voice(ep: int) -> dict:
    """Return audio_sha256 / voice_mode / voice_label for episode ``ep``."""
    audio = ROOT / f"narration{ep}.mp3"
    if not audio.is_file():
        raise FileNotFoundError(f"missing narration audio: {audio}")
    actual = sha256(audio)

    voice_file = ROOT / f"narration{ep}.voice.json"
    if voice_file.is_file():
        meta = json.loads(voice_file.read_text(encoding="utf-8"))
        recorded = meta.get("audio_sha256")
        if recorded and recorded != actual:
            raise RuntimeError(
                f"{voice_file.name} audio_sha256 does not match {audio.name}; "
                "refusing to bind a mismatched transcript to the wrong audio"
            )
        speaker = meta.get("voice", {}).get("speaker", "豆包语音合成")
        return {
            "audio_file": audio.name,
            "audio_sha256": recorded or actual,
            "voice_mode": meta.get("voice_mode", "doubao"),
            "voice_label": speaker,
        }

    cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.is_file() else {}
    engine = cfg.get("engine") or "自备音频"
    voice = cfg.get("voice") or ""
    rate = cfg.get("rate") or ""
    label = "用户自备 MP3"
    if voice:
        label = f"用户自备 MP3（{engine} {voice}" + (f"，{rate}" if rate else "") + "）"
    return {
        "audio_file": audio.name,
        "audio_sha256": actual,
        "voice_mode": cfg.get("mode", "provided"),
        "voice_label": label,
    }
