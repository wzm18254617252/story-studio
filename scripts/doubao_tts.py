"""豆包语音 V3 双向流式 TTS 客户端：把定稿文本合成 MP3，并做完整性校验。

【这个文件是干什么的】
通过火山引擎豆包语音的双向 WebSocket 协议，把 --text-file 指定的口播稿
合成为 --output 指定的 MP3。合成后用 ffprobe/ffmpeg 校验确实是有效音频，
并把文本哈希、音频哈希、音色参数、时长写进同名的 .voice.json 记录文件。

【重要设计：绝不重复扣费 / 绝不静默重试】
- 只发起【一次】连接尝试（synthesize 里明确不用 connect 的重试迭代器）
- 合成前必须 --voice-confirmed（确认音色、语速、朗读范围都和用户核对过）
- 输出文件或 .voice.json 已存在时直接报错，要求换版本名，防止覆盖
- 出错时不打印服务端返回内容、请求头或密钥，只给安全的状态描述
- --dry-run 只做参数校验和哈希计算，不发网络请求、不扣费

【🎛️ 用户常改的设置】
- 音色：走 voice_settings.py 配置，或用 --speaker/--resource-id/--model 临时覆盖
- 语速/音量：在 voice_settings.py 的 configure 里设，不是这里
- 音频格式/采样率：request_body() 里写死 mp3 / 24000Hz，一般不用改

【典型用法】
  python doubao_tts.py --text-file narration.txt --output narration.mp3 \
      --voice-confirmed
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
from dataclasses import dataclass
import gzip
import hashlib
import json
import sys
import os
from pathlib import Path
import struct
import subprocess
import uuid

from studio_runtime import activate_runtime, find_executable
from voice_settings import VoiceConfigError, load_profile, read_api_key, validate_profile

URL = "wss://openspeech.bytedance.com/api/v3/tts/bidirection"
CONNECTION_EVENTS = {1, 2, 50, 51, 52}


class TtsError(RuntimeError):
    pass


def pack(event: int, body: dict, session_id: str = "") -> bytes:
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    frame = b"\x11\x14\x10\x00" + struct.pack(">I", event)
    if event not in CONNECTION_EVENTS:
        session = session_id.encode("utf-8")
        frame += struct.pack(">I", len(session)) + session
    return frame + struct.pack(">I", len(payload)) + payload


@dataclass
class Message:
    kind: int
    event: int
    session_id: str
    payload: bytes


def unpack(frame: bytes) -> Message:
    if not isinstance(frame, bytes) or len(frame) < 4 or frame[0] >> 4 != 1:
        raise TtsError("Invalid TTS binary frame")
    offset = (frame[0] & 15) * 4
    kind, flags, compression = frame[1] >> 4, frame[1] & 15, frame[2] & 15
    if offset < 4 or offset > len(frame) or kind not in {9, 11, 15}:
        raise TtsError("Unsupported TTS frame header")
    def take(size):
        nonlocal offset
        if size < 0 or offset + size > len(frame):
            raise TtsError("Truncated TTS frame")
        value = frame[offset:offset + size]
        offset += size
        return value
    def number():
        return struct.unpack(">I", take(4))[0]
    def blob():
        return take(number())
    error = number() if kind == 15 else None
    if kind != 15 and flags & 3 in {1, 3}:
        take(4)  # Optional sequence number, before the event.
    event, session_id = 0, ""
    if flags & 4:
        event = number()
        if event in {50, 51, 52}:
            blob()  # Connection ID, not a session ID.
        elif event not in CONNECTION_EVENTS:
            try:
                session_id = blob().decode("utf-8")
            except UnicodeError:
                raise TtsError("Invalid TTS session ID") from None
    payload = blob()
    if offset != len(frame):
        raise TtsError("Unexpected data after TTS frame")
    if compression == 1:
        try:
            payload = gzip.decompress(payload)
        except (OSError, EOFError):
            raise TtsError("Invalid compressed TTS payload") from None
    elif compression != 0:
        raise TtsError("Unsupported TTS compression")
    if error is not None:
        raise TtsError(f"TTS service error code {error}")
    if event in {51, 151, 153}:
        code = None
        with contextlib.suppress(ValueError, AttributeError):
            body = json.loads(payload)
            candidate = body.get("code", body.get("status_code"))
            if type(candidate) is int:
                code = candidate
        raise TtsError(f"TTS service rejected the connection or session (event {event}, code {code})")
    return Message(kind, event, session_id, payload)


def text_chunks(text: str, max_bytes: int = 800):
    """Transport chunks preserve every character; this is not a total service limit."""
    chunk, size = [], 0
    for char in text:
        width = len(char.encode("utf-8"))
        if chunk and size + width > max_bytes:
            yield "".join(chunk)
            chunk, size = [], 0
        chunk.append(char)
        size += width
    if chunk:
        yield "".join(chunk)


def request_body(profile: dict, event: int, text: str | None = None) -> dict:
    params = {"speaker": profile["speaker"], "audio_params": {
        "format": "mp3", "sample_rate": 24000, "speech_rate": profile.get("speech_rate", 0),
        "loudness_rate": profile.get("loudness_rate", 0), "enable_subtitle": False}}
    if profile.get("model"):
        params["model"] = profile["model"]
    if text is not None:
        params["text"] = text
    return {"user": {"uid": "story-studio"}, "namespace": "BidirectionalTTS", "event": event, "req_params": params}


async def receive(socket) -> Message:
    return unpack(await asyncio.wait_for(socket.recv(), timeout=120))


async def expect(socket, event: int, session: str = "") -> None:
    message = await receive(socket)
    if message.kind != 9 or message.event != event or (session and message.session_id != session):
        raise TtsError("Unexpected TTS session state")


async def stream_session(socket, text: str, profile: dict, target) -> int:
    session = str(uuid.uuid4())
    await socket.send(pack(1, {}))
    await expect(socket, 50)
    await socket.send(pack(100, request_body(profile, 100), session))
    await expect(socket, 150, session)
    async def send_text():
        for chunk in text_chunks(text):
            await socket.send(pack(200, request_body(profile, 200, chunk), session))
            await asyncio.sleep(0)
        await socket.send(pack(102, {}, session))
    sender = asyncio.create_task(send_text())
    size = 0
    try:
        while True:
            message = await receive(socket)
            if message.session_id != session and not (message.kind == 11 and not message.session_id and message.event == 0):
                raise TtsError("TTS response belongs to a different session")
            if message.kind == 11 and message.event in {0, 352}:
                target.write(message.payload)
                size += len(message.payload)
            elif message.kind == 9 and message.event == 152:
                await sender
                if not size:
                    raise TtsError("TTS completed without audio")
                break
            elif message.kind != 9 or message.event not in {154, 350, 351, 359}:
                raise TtsError("Unexpected TTS response event")
        # Audio is complete after SessionFinished. A later connection-close error
        # must not discard completed audio or trigger another paid request.
        with contextlib.suppress(Exception):
            await socket.send(pack(2, {}))
            await expect(socket, 52)
        return size
    finally:
        if not sender.done():
            sender.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await sender


async def synthesize(text: str, profile: dict, key: str, partial: Path) -> None:
    from websockets.asyncio.client import connect
    headers = {"X-Api-Key": key, "X-Api-Resource-Id": profile["resource_id"],
               "X-Api-Connect-Id": str(uuid.uuid4())}
    # A single connection attempt; never use connect as an automatic-retry iterator.
    async with connect(URL, additional_headers=headers, open_timeout=30, close_timeout=5,
                       max_size=10 * 1024 * 1024) as socket:
        with partial.open("xb") as output:
            await asyncio.wait_for(stream_session(socket, text, profile, output), timeout=1800)


def validate_audio(path: Path, ffprobe: str, ffmpeg: str) -> float:
    result = subprocess.run([ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                            capture_output=True, text=True, encoding="utf-8", check=True, timeout=120)
    info = json.loads(result.stdout)
    duration = float(info.get("format", {}).get("duration", 0))
    if duration <= 0 or not any(stream.get("codec_name") == "mp3" for stream in info.get("streams", [])):
        raise TtsError("TTS result is not a nonempty MP3")
    subprocess.run([ffmpeg, "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
                   capture_output=True, check=True, timeout=600)
    return duration


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--speaker")
    parser.add_argument("--resource-id")
    parser.add_argument("--model")
    parser.add_argument("--voice-confirmed", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    paid_attempt = False
    try:
        text = args.text_file.read_text(encoding="utf-8-sig")
        if not text.strip() or args.output.suffix.lower() != ".mp3":
            raise TtsError("A nonempty narration file and .mp3 output are required")
        if not (args.speaker or args.resource_id or args.model):
            try:
                from setup_dependencies import local_tts_default
                if local_tts_default():
                    print("NOTE: global default voice is local edge-tts (scripts/local_tts.py); "
                          "this invocation uses the optional paid Doubao profile.", file=sys.stderr)
            except Exception:
                pass
        profile = (validate_profile({"speaker": args.speaker, "resource_id": args.resource_id, "model": args.model})
                   if args.speaker or args.resource_id or args.model else load_profile())
        report = {"voice": profile, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                  "characters": len(text), "protocol": "doubao-v3-bidirectional-websocket"}
        if args.dry_run:
            print(json.dumps(dict(report, network=False, billable_request_sent=False), ensure_ascii=False))
            return 0
        if not args.voice_confirmed:
            raise TtsError("Confirm the narration and exact voice profile with the user first")
        if args.output.exists():
            raise TtsError("Output exists; reuse it or select a new version")
        metadata = args.output.with_suffix(".voice.json")
        if metadata.exists():
            raise TtsError("Voice metadata exists; select a new output version")
        ffmpeg, ffprobe = find_executable("ffmpeg"), find_executable("ffprobe")
        if not ffmpeg or not ffprobe:
            raise TtsError("Initialize the tts dependency profile before synthesis")
        for tool in (ffmpeg, ffprobe):
            subprocess.run([tool, "-version"], capture_output=True, check=True, timeout=20)
        from websockets.asyncio.client import connect  # Check dependency before using a key.
        key = read_api_key()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        partial = args.output.with_name(args.output.name + "." + uuid.uuid4().hex + ".partial")
        paid_attempt = True
        asyncio.run(synthesize(text, profile, key, partial))
        duration = validate_audio(partial, ffprobe, ffmpeg)
        # Windows rename refuses to replace an existing file; POSIX requires link.
        if os.name == "nt":
            partial.rename(args.output)
        else:
            os.link(partial, args.output)
            partial.unlink()
        report.update(duration=duration, audio_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                      output=str(args.output.resolve()), voice_confirmed=True,
                      structure_verified=True, listening_verified=False)
        with metadata.open("x", encoding="utf-8") as output:
            json.dump(report, output, ensure_ascii=False, indent=2)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        # Never print provider payloads, exception repr, headers or credential values.
        message = str(exc) if isinstance(exc, (TtsError, VoiceConfigError)) else "TTS failed; Agent must inspect authentication, resource access, network or local audio tools"
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if type(status) is int:
            message = f"TTS WebSocket handshake failed with HTTP status {status}; inspect speech-key access and quota"
        print(json.dumps({"ready": False, "error": message, "request_may_have_been_billed": paid_attempt,
                          "automatic_retry": False, "partial_output_retained": paid_attempt}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    activate_runtime()
    raise SystemExit(main())
