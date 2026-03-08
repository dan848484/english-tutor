# English Tutor Recording Analyzer (Initial Version)

This project provides a Python CLI for:

1. converting a `.webm` lesson recording to `.mp3`
2. transcribing audio with local Whisper (`openai-whisper`)
3. generating a copy/paste prompt file for ChatGPT corrections

This initial version does **not** call the OpenAI API directly.

## Requirements

- Python 3.10+
- `ffmpeg`
- Python package: `openai-whisper`

### Install dependencies

```bash
# macOS (Homebrew)
brew install ffmpeg

# Python package
pip install openai-whisper
```

## Usage

```bash
python3 analyze_recording.py \
  --input /path/to/recording.webm \
  --output-dir ./outputs \
  --model small \
  --language en
```

## Output files

For an input like `lesson_001.webm`, the script generates:

- `outputs/lesson_001.mp3`
- `outputs/lesson_001.transcript.txt`
- `outputs/lesson_001.chatgpt_prompt.md`

## ChatGPT copy/paste workflow

1. Open `*.chatgpt_prompt.md`.
2. Copy all text.
3. Paste it into ChatGPT.
4. ChatGPT will return a correction table in `original | corrected | reason` format and a short summary of top mistakes.

## Notes

- Input file must have `.webm` extension.
- If `ffmpeg` is not installed, the script exits with a clear error.
- If `openai-whisper` is not installed, the script exits with a clear error.
