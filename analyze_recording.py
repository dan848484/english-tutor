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
    parser.add_argument("--input", required=True,
                        help="Path to input .webm, .mp3 recording")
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


def validate_input(input_path: Path) -> str:
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    extention = input_path.suffix.lower()
    if extention not in [".webm", ".mp3"]:
        raise ValueError(
            f"Input file must have .webm or .mp3 extension: {input_path}")
    return extention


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
        completed = subprocess.run(
            cmd, capture_output=True, text=True, check=True)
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


def build_chatgpt_prompt(transcript: str) -> str:
    transcript_body = transcript.strip() or "(文字起こし結果が空でした)"
    return f"""# 英会話の修正依頼（minimal fixes）

以下はオンライン英会話レッスンの文字起こしです。
「明確な誤り」のみ修正してください。不要な言い換えは禁止です。

## 出力ルール
- 修正が必要な文だけを出力する（修正不要文は省略）
- 返答はMarkdown表のみで開始する
- 表の列は `original | corrected | reason` の3列
- reason は日本語で短く具体的に（文法・語法・前置詞・時制など）
- 文意を変えない
- 最後に「頻出ミス3点」を日本語で3行以内で要約する

## 文字起こし
```text
{transcript_body}
```
"""


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()

    try:
        extension = validate_input(input_path)
        ensure_ffmpeg()
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)

    base_name = input_path.stem
    mp3_path = output_dir / f"{base_name}.mp3"
    transcript_path = output_dir / f"{base_name}.transcript.txt"
    prompt_path = output_dir / f"{base_name}.chatgpt_prompt.md"

    try:
        print(f"[1/2] Converting to mp3: {input_path.name}")
        if extension == ".webm":
            convert_webm_to_mp3(input_path, mp3_path)
        else:
            mp3_path = input_path

        print(f"[2/2] Transcribing with Whisper ({args.model})")
        transcript = transcribe_mp3(mp3_path, args.model, args.language)
        prompt = build_chatgpt_prompt(transcript)

        transcript_path.write_text(transcript + "\n", encoding="utf-8")
        prompt_path.write_text(prompt, encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("Done.")
    print(f"MP3: {mp3_path}")
    print(f"Transcript: {transcript_path}")
    print(f"ChatGPT Prompt: {prompt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
