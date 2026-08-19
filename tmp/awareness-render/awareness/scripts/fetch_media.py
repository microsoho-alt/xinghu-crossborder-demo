#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "awareness" / "media.json"
TARGET_DIR = ROOT / "public" / "awareness"


def download(url: str, target: Path) -> None:
    temporary = target.with_suffix(target.suffix + ".part")
    temporary.unlink(missing_ok=True)
    last_error: Exception | None = None

    for attempt in range(3):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 awareness-video-render/1.0",
                    "Accept": "video/mp4,video/*;q=0.9,*/*;q=0.1",
                },
            )
            with urllib.request.urlopen(request, timeout=120) as response, temporary.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
            if temporary.stat().st_size < 500_000:
                raise RuntimeError(f"downloaded file is unexpectedly small: {temporary.stat().st_size} bytes")
            temporary.replace(target)
            return
        except Exception as exc:
            last_error = exc
            temporary.unlink(missing_ok=True)
            time.sleep(2.0 * (attempt + 1))

    raise RuntimeError(f"failed to download {target.name}: {last_error}")


def probe(target: Path) -> dict[str, object]:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,duration",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(target),
        ],
        text=True,
    )
    data = json.loads(raw)
    streams = data.get("streams", [])
    if not streams:
        raise RuntimeError(f"no video stream found in {target}")
    stream = streams[0]
    duration = float(data.get("format", {}).get("duration", stream.get("duration", 0)) or 0)
    width = int(stream.get("width", 0) or 0)
    height = int(stream.get("height", 0) or 0)
    if duration < 9.5:
        raise RuntimeError(f"{target.name} is too short: {duration:.3f}s")
    if width <= 0 or height <= 0 or height <= width:
        raise RuntimeError(f"{target.name} is not a valid vertical video: {width}x{height}")
    return {
        "filename": target.name,
        "duration": round(duration, 3),
        "width": width,
        "height": height,
        "codec": stream.get("codec_name"),
        "sizeBytes": target.stat().st_size,
    }


def main() -> None:
    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    evidence: list[dict[str, object]] = []

    for shot in manifest["shots"]:
        target = TARGET_DIR / shot["filename"]
        if not target.exists() or target.stat().st_size < 500_000:
            download(str(shot["url"]), target)
        result = probe(target)
        result["id"] = shot["id"]
        result["description"] = shot["description"]
        evidence.append(result)
        print(json.dumps(result, ensure_ascii=False))

    evidence_path = TARGET_DIR / "media-evidence.json"
    evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Media ready: {TARGET_DIR}")


if __name__ == "__main__":
    main()
