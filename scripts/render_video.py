#!/usr/bin/env python3
"""Render a simple text video with FFmpeg.

Configuration comes from render-request.json. GitHub Actions
workflow_dispatch inputs are passed as environment variables and override
the JSON values, so the workflow can be started manually or by Muse
pushing an updated render-request.json.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "render-request.json"
OUTPUT_DIR = ROOT / "output"
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def env_or_config(name: str, config: dict, default):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    return config.get(name.lower(), default)


def as_int(value, name: str, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not minimum <= number <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return number


def as_color(value, name: str) -> str:
    color = str(value).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError(f"{name} must be a hex color like #111827")
    return "0x" + color[1:]


def safe_output_name(value) -> str:
    name = Path(str(value).strip() or "video.mp4").name
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")
    if not name:
        name = "video"
    if not name.lower().endswith(".mp4"):
        name += ".mp4"
    return name


def main() -> int:
    config = {}
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    text = str(env_or_config("TEXT", config, "Halo, Deborah!")).strip()
    if not text:
        raise ValueError("text must not be empty")
    if len(text) > 500:
        raise ValueError("text must be at most 500 characters")

    duration = as_int(env_or_config("DURATION_SECONDS", config, 5), "duration_seconds", 1, 300)
    width = as_int(env_or_config("WIDTH", config, 1280), "width", 160, 3840)
    height = as_int(env_or_config("HEIGHT", config, 720), "height", 160, 2160)
    fps = as_int(env_or_config("FPS", config, 30), "fps", 1, 60)
    # H.264 with yuv420p needs even dimensions.
    width -= width % 2
    height -= height % 2
    background = as_color(env_or_config("BACKGROUND_COLOR", config, "#111827"), "background_color")
    foreground = as_color(env_or_config("TEXT_COLOR", config, "#ffffff"), "text_color")
    output_name = safe_output_name(env_or_config("OUTPUT_NAME", config, "video.mp4"))

    font = next((path for path in FONT_CANDIDATES if Path(path).exists()), None)
    if not font:
        raise FileNotFoundError("DejaVu font not found; install fonts-dejavu-core")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    text_path = OUTPUT_DIR / "render-text.txt"
    # Wrap by approximate characters per line for the chosen width.
    chars_per_line = max(12, int(width / 34))
    wrapped = "\n".join(
        line
        for paragraph in text.splitlines()
        for line in (textwrap.wrap(paragraph, width=chars_per_line) or [""])
    )
    text_path.write_text(wrapped, encoding="utf-8")

    font_size = max(28, min(96, width // 18))
    fade_out_start = max(0, duration - 1)
    video_filter = (
        f"drawtext=fontfile='{font}':textfile='{text_path}':"
        f"fontcolor={foreground}:fontsize={font_size}:line_spacing=12:"
        "x=(w-text_w)/2:y=(h-text_h)/2,"
        f"fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out_start}:d=0.5,"
        "format=yuv420p"
    )
    output_path = OUTPUT_DIR / output_name
    command = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c={background}:s={width}x{height}:r={fps}:d={duration}",
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-vf", video_filter,
        "-t", str(duration),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest",
        str(output_path),
    ]
    print("Rendering", output_path)
    subprocess.run(command, check=True)

    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-of", "default=noprint_wrappers=1",
            str(output_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    print(probe.stdout.strip())
    print(f"Done: {output_path} ({output_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # keep Actions logs readable
        print(f"Render failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
