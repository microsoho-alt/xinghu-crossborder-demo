#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EPISODE = ROOT / "awareness" / "episode.json"
AUDIO_DIR = ROOT / "public" / "awareness" / "audio"
SAMPLE_RATE = 44_100
DURATION_SECONDS = 32.0


def _smoothstep(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _chord_sample(chord: tuple[float, ...], t: float, phase_shift: float) -> float:
    value = 0.0
    weights = (0.48, 0.31, 0.21)
    for frequency, weight in zip(chord, weights, strict=True):
        value += math.sin(2.0 * math.pi * frequency * t + phase_shift) * weight
        value += math.sin(2.0 * math.pi * frequency * 2.0 * t + phase_shift * 0.7) * weight * 0.12
    return value


def _add_chime(channel: list[float], at: float, frequency: float, gain: float) -> None:
    start = int(at * SAMPLE_RATE)
    length = int(2.2 * SAMPLE_RATE)
    for index in range(length):
        target = start + index
        if target >= len(channel):
            break
        t = index / SAMPLE_RATE
        envelope = (1.0 - math.exp(-t * 22.0)) * math.exp(-t * 2.5)
        shimmer = (
            math.sin(2.0 * math.pi * frequency * t)
            + 0.42 * math.sin(2.0 * math.pi * frequency * 2.01 * t)
            + 0.18 * math.sin(2.0 * math.pi * frequency * 3.98 * t)
        )
        channel[target] += shimmer * envelope * gain


def _add_soft_pulse(channel: list[float], at: float, gain: float = 0.04) -> None:
    start = int(at * SAMPLE_RATE)
    length = int(0.75 * SAMPLE_RATE)
    for index in range(length):
        target = start + index
        if target >= len(channel):
            break
        t = index / SAMPLE_RATE
        envelope = math.exp(-t * 5.6)
        frequency = 58.0 - min(14.0, t * 18.0)
        channel[target] += math.sin(2.0 * math.pi * frequency * t) * envelope * gain


def _write_stereo_wav(path: Path, left: list[float], right: list[float]) -> None:
    peak = max(0.001, max(max(abs(sample) for sample in left), max(abs(sample) for sample in right)))
    scale = 0.82 / peak
    pcm = bytearray()
    for left_sample, right_sample in zip(left, right, strict=True):
        left_value = int(max(-1.0, min(1.0, left_sample * scale)) * 32767)
        right_value = int(max(-1.0, min(1.0, right_sample * scale)) * 32767)
        pcm.extend(struct.pack("<hh", left_value, right_value))

    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(bytes(pcm))


def generate_original_bgm() -> None:
    target = AUDIO_DIR / "bgm.wav"
    total_samples = int(DURATION_SECONDS * SAMPLE_RATE)
    left = [0.0] * total_samples
    right = [0.0] * total_samples
    chords: tuple[tuple[float, ...], ...] = (
        (110.00, 164.81, 220.00),
        (87.31, 130.81, 174.61),
        (65.41, 98.00, 130.81),
        (98.00, 146.83, 196.00),
    )
    section_seconds = 8.0

    for index in range(total_samples):
        t = index / SAMPLE_RATE
        section = min(len(chords) - 1, int(t // section_seconds))
        local = t - section * section_seconds
        next_section = min(len(chords) - 1, section + 1)
        blend = _smoothstep((local - 6.65) / 1.35)
        current_left = _chord_sample(chords[section], t, 0.0)
        next_left = _chord_sample(chords[next_section], t, 0.0)
        current_right = _chord_sample(chords[section], t, 0.12)
        next_right = _chord_sample(chords[next_section], t, 0.12)
        breath = 0.72 + 0.10 * math.sin(2.0 * math.pi * 0.085 * t)
        air_left = (
            math.sin(2.0 * math.pi * 733.0 * t)
            + 0.55 * math.sin(2.0 * math.pi * 1181.0 * t + 0.4)
        ) * 0.004
        air_right = (
            math.sin(2.0 * math.pi * 761.0 * t + 0.6)
            + 0.55 * math.sin(2.0 * math.pi * 1213.0 * t)
        ) * 0.004
        left[index] = ((1.0 - blend) * current_left + blend * next_left) * 0.105 * breath + air_left
        right[index] = ((1.0 - blend) * current_right + blend * next_right) * 0.105 * breath + air_right

    for pulse_time in (2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0):
        _add_soft_pulse(left, pulse_time)
        _add_soft_pulse(right, pulse_time + 0.025)

    for at, frequency, gain in (
        (0.35, 659.25, 0.052),
        (10.0, 739.99, 0.046),
        (20.55, 587.33, 0.050),
        (29.35, 880.00, 0.042),
    ):
        _add_chime(left, at, frequency, gain)
        _add_chime(right, at + 0.035, frequency * 1.002, gain)

    fade_samples = int(1.4 * SAMPLE_RATE)
    for index in range(fade_samples):
        fade = _smoothstep(index / max(1, fade_samples - 1))
        left[index] *= fade
        right[index] *= fade
        end_index = total_samples - 1 - index
        left[end_index] *= fade
        right[end_index] *= fade

    _write_stereo_wav(target, left, right)


async def _synthesize_line(edge_tts: object, cue: dict[str, object]) -> None:
    target = AUDIO_DIR / f"line-{cue['id']}.mp3"
    if target.exists() and target.stat().st_size > 2_000:
        return
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(
                str(cue["text"]),
                voice="zh-CN-XiaoxiaoNeural",
                rate=str(cue.get("rate", "+0%")),
                pitch="-2Hz",
                volume="+4%",
            )
            await communicate.save(str(target))
            if target.stat().st_size <= 2_000:
                raise RuntimeError("synthesized narration file is unexpectedly small")
            return
        except Exception as exc:
            last_error = exc
            target.unlink(missing_ok=True)
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Mandarin narration failed for cue {cue['id']}: {last_error}")


async def synthesize_narration(cues: list[dict[str, object]]) -> None:
    import edge_tts
    semaphore = asyncio.Semaphore(2)

    async def guarded(cue: dict[str, object]) -> None:
        async with semaphore:
            await _synthesize_line(edge_tts, cue)

    await asyncio.gather(*(guarded(cue) for cue in cues))


def fallback_narration(cues: list[dict[str, object]]) -> None:
    executable = shutil.which("espeak-ng") or shutil.which("espeak")
    if not executable:
        raise RuntimeError("Mandarin TTS failed and no local speech fallback is installed")
    for cue in cues:
        target = AUDIO_DIR / f"line-{cue['id']}.mp3"
        if target.exists() and target.stat().st_size > 2_000:
            continue
        wav_target = AUDIO_DIR / f"line-{cue['id']}.wav"
        subprocess.check_call(
            [executable, "-v", "cmn", "-s", "170", "-a", "160", "-w", str(wav_target), str(cue["text"])]
        )
        subprocess.check_call(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_target),
                "-codec:a", "libmp3lame", "-q:a", "3", str(target),
            ]
        )
        wav_target.unlink(missing_ok=True)


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    episode = json.loads(EPISODE.read_text(encoding="utf-8"))
    cues = episode["narration"]
    generate_original_bgm()
    try:
        asyncio.run(synthesize_narration(cues))
    except Exception as exc:
        print(f"Cloud Mandarin TTS unavailable; using local fallback: {exc}", file=sys.stderr)
        fallback_narration(cues)
    missing = [
        str(AUDIO_DIR / f"line-{cue['id']}.mp3")
        for cue in cues
        if not (AUDIO_DIR / f"line-{cue['id']}.mp3").exists()
    ]
    if missing:
        raise RuntimeError(f"missing narration files: {missing}")
    print(f"Audio ready: {AUDIO_DIR}")


if __name__ == "__main__":
    main()
