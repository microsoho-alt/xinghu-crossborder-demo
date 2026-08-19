#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def fail(message: str) -> None:
    print(f"VALIDATION FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: validate_output.py <video.mp4>")

    path = Path(sys.argv[1])
    if not path.exists() or path.stat().st_size < 1_000_000:
        fail("output video is missing or unexpectedly small")

    data = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
            text=True,
        )
    )
    streams = data.get("streams", [])
    video = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    audio = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)

    if not video:
        fail("no video stream")
    if not audio:
        fail("no audio stream")
    if (video.get("width"), video.get("height")) != (1080, 1920):
        fail(f"expected 1080x1920, got {video.get('width')}x{video.get('height')}")

    duration = float(data.get("format", {}).get("duration", 0) or 0)
    if not 31.7 <= duration <= 32.3:
        fail(f"expected about 32s, got {duration:.3f}s")

    if video.get("codec_name") not in {"h264", "hevc"}:
        fail(f"unexpected video codec: {video.get('codec_name')}")
    if audio.get("codec_name") not in {"aac", "mp3"}:
        fail(f"unexpected audio codec: {audio.get('codec_name')}")

    black_scan = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
            "-vf", "blackdetect=d=1.5:pix_th=0.05", "-an", "-f", "null", "-",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    if "black_start:" in black_scan.stderr:
        fail("detected an unintended black section longer than 1.5 seconds")

    result = {
        "ok": True,
        "path": str(path),
        "sizeMb": round(path.stat().st_size / 1024 / 1024, 2),
        "duration": round(duration, 3),
        "resolution": "1080x1920",
        "videoCodec": video.get("codec_name"),
        "audioCodec": audio.get("codec_name"),
        "audioChannels": audio.get("channels"),
        "audioSampleRate": audio.get("sample_rate"),
        "frameRate": video.get("avg_frame_rate"),
    }
    output = path.parent / "awareness-validation.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
