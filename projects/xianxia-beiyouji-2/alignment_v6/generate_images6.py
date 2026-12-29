#!/usr/bin/env python3
"""Generate one Agnes image per shot (n=1, no 3-candidate shortlist).

Reads alignment_v6/image_prompts_v6.json and writes images6/Sxxx.jpg
plus alignment_v6/image_gen_log.json (append-safe, resumable).
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
PROMPTS = ROOT / "alignment_v6/image_prompts_v6.json"
LOG = ROOT / "alignment_v6/image_gen_log.json"
IMG_DIR = ROOT / "images6"
TRAEMCP = Path("/Users/wzm/Library/Application Support/Trae CN/User/mcp.json")


def get_key():
    d = json.loads(TRAEMCP.read_text(encoding="utf-8"))
    return d["mcpServers"]["agnes-video"]["env"]["AGNES_API_KEY"]


def post_json(url, payload, key, timeout=180):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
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
    ap.add_argument("--only", nargs="*", help="shot ids to generate, default all missing")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    cfg = json.loads(PROMPTS.read_text(encoding="utf-8"))
    key = get_key()
    if not IMG_DIR.exists():
        IMG_DIR.mkdir()
    logs = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    done = {x["id"] for x in logs if x.get("status") == "ok"}

    for shot in cfg["shots"]:
        sid = shot["id"]
        if args.only:
            if sid not in args.only:
                continue
        elif sid in done and not args.force:
            continue
        out = IMG_DIR / f"{sid}.jpg"
        if out.exists() and not args.force and (not args.only or sid in done):
            continue
        payload = {
            "model": cfg["model"],
            "prompt": shot["prompt"],
            "size": cfg["size"],
            "ratio": cfg["ratio"],
            "n": 1,
        }
        urls = [ANCHOR_URLS[r] for r in shot.get("refs", []) if r in ANCHOR_URLS]
        if urls:
            payload["image"] = urls
        result = None
        for attempt in range(3):
            result = post_json("https://api.agnes-ai.cn/v1/images/generations", payload, key)
            if result and not result.get("_http_error") and (result.get("data") or []):
                break
            print(f"[{sid}] attempt {attempt+1} failed: {str(result)[:300]}", file=sys.stderr, flush=True)
            time.sleep(3 * (attempt + 1))
        items = (result or {}).get("data") or []
        if not items:
            logs.append({"id": sid, "status": "failed", "body": str(result)[:600]})
            LOG.write_text(json.dumps(logs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            continue
        url = items[0].get("url") or ""
        local = ""
        if url:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    raw = resp.read()
                out.write_bytes(raw)
                local = str(out)
            except Exception as exc:
                print(f"[{sid}] download failed: {exc}", file=sys.stderr, flush=True)
        entry = {
            "id": sid,
            "status": "ok" if local else "download_failed",
            "url": url,
            "local": local,
            "size": out.stat().st_size if local else 0,
            "sha256": sha256(out) if local else None,
            "prompt": shot["prompt"],
            "refs": urls,
            "layers": shot["layers"],
        }
        logs = [x for x in logs if x["id"] != sid] + [entry]
        logs.sort(key=lambda x: x["id"])
        LOG.write_text(json.dumps(logs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[{sid}] ok -> {local or '(no local)'} ({entry['size']} bytes)", flush=True)


ANCHOR_URLS = json.loads((ROOT / "alignment_v6/character_bible.json").read_text(encoding="utf-8"))["anchor_urls"]

if __name__ == "__main__":
    main()
