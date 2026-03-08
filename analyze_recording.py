#!/usr/bin/env python3
"""Convert .webm recordings to .mp3 and transcribe with local Whisper."""

from __future__ import annotations

import argparse
import importlib
import shutil
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a .webm lesson recording to .mp3 and transcribe it with local Whisper."
    )
    parser.add_argument("--input", required=True, help="Path to input .webm recording")
    parser.add_argument(
        "--output-dir",
        default="./outputs",
        help="Directory for generated files (default: ./outputs)",
    )
    parser.add_argument(
        "--model",
        default="small",
        help="Whisper model name (default: small)",
    )
    parser.add_argument(
        "--language",
        default="en",
        help="Language code for transcription (default: en)",
    )
    return parser.parse_args()


def validate_input(input_path: Path) -> None:
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if input_path.suffix.lower() != ".webm":
        raise ValueError(f"Input file must have .webm extension: {input_path}")


def ensure_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "ffmpeg not found. Install ffmpeg first (e.g., `brew install ffmpeg`)."
        )


def convert_webm_to_mp3(input_path: Path, output_mp3: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-acodec",
        "libmp3lame",
        "-q:a",
        "2",
        str(output_mp3),
    ]
    try:
        completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
        if completed.stdout:
            print(completed.stdout)
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip() if exc.stderr else ""
        raise RuntimeError(f"ffmpeg conversion failed: {stderr}") from exc


def transcribe_mp3(mp3_path: Path, model_name: str, language: str) -> str:
    try:
        whisper = importlib.import_module("whisper")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Python package `openai-whisper` is not installed. "
            "Install with: pip install openai-whisper"
        ) from exc

    try:
        model = whisper.load_model(model_name)
        result = model.transcribe(str(mp3_path), language=language)
        return result.get("text", "").strip()
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Whisper transcription failed: {exc}") from exc


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()

    try:
        validate_input(input_path)
        ensure_ffmpeg()
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)

    base_name = input_path.stem
    mp3_path = output_dir / f"{base_name}.mp3"
    transcript_path = output_dir / f"{base_name}.transcript.txt"

    try:
        print(f"[1/2] Converting to mp3: {input_path.name}")
        convert_webm_to_mp3(input_path, mp3_path)

        print(f"[2/2] Transcribing with Whisper ({args.model})")
        transcript = transcribe_mp3(mp3_path, args.model, args.language)

        transcript_path.write_text(transcript + "\n", encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("Done.")
    print(f"MP3: {mp3_path}")
    print(f"Transcript: {transcript_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
