#!/usr/bin/env python3
"""按 STORYBOARD.json 逐镜生成 1 张图（Agnes 2.5 flash，2K，9:16，n=1）。"""
import argparse
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

BASE = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/history/明朝奇案/桑冲男扮女装案")
TRAEMCP = Path("/Users/wzm/Library/Application Support/Trae CN/User/mcp.json")
MODEL = "agnes-image-2.5-flash"
SIZE = "2K"
RATIO = "9:16"


def get_key():
    d = json.loads(TRAEMCP.read_text(encoding="utf-8"))
    return d["mcpServers"]["agnes-video"]["env"]["AGNES_API_KEY"]


def post_json(url, payload, key, timeout=180):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return {"_http_error": exc.code, "_body": exc.read().decode("utf-8", "replace")}
    except Exception as exc:
        return {"_http_error": 0, "_body": str(exc)}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="shot ids to generate / regenerate")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    sb_path = BASE / "STORYBOARD.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    log_path = BASE / "image_gen_log.json"
    img_dir = BASE / "images"
    if not img_dir.exists():
        img_dir.mkdir(parents=True)
    key = get_key()
    logs = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    done = {x["id"] for x in logs if x.get("status") == "ok"}

    for shot in sb["shots"]:
        sid = shot["id"]
        if args.only:
            if sid not in args.only:
                continue
        elif sid in done and not args.force:
            continue
        out = img_dir / f"{sid}.png"
        if args.only and sid in done and not args.force:
            pass  # explicit regeneration requested
        elif out.exists() and not args.force:
            continue
        payload = {"model": MODEL, "prompt": shot["prompt"], "size": SIZE, "ratio": RATIO, "n": 1}
        result = None
        for attempt in range(5):
            result = post_json("https://api.agnes-ai.cn/v1/images/generations", payload, key)
            if result and not result.get("_http_error") and (result.get("data") or []):
                break
            print(f"[{sid}] attempt {attempt+1} failed: {str(result)[:300]}", file=sys.stderr, flush=True)
            time.sleep(3 * (attempt + 1))
        items = (result or {}).get("data") or []
        if not items:
            logs.append({"id": sid, "status": "failed", "body": str(result)[:600]})
            log_path.write_text(json.dumps(logs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            continue
        url = items[0].get("url") or ""
        local = ""
        if url:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    raw = resp.read()
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                im.save(out, format="PNG")
                local = str(out)
            except Exception as exc:
                print(f"[{sid}] download failed: {exc}", file=sys.stderr, flush=True)
        entry = {
            "id": sid, "status": "ok" if local else "download_failed",
            "url": url, "local": local, "size": out.stat().st_size if local else 0,
            "sha256": sha256(out) if local else None, "prompt": shot["prompt"],
            "model": MODEL, "size_param": SIZE, "ratio": RATIO, "n": 1,
        }
        logs = [x for x in logs if x["id"] != sid] + [entry]
        logs.sort(key=lambda x: x["id"])
        log_path.write_text(json.dumps(logs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[{sid}] ok -> {local or '(no local)'} ({entry['size']} bytes)", flush=True)


if __name__ == "__main__":
    main()
