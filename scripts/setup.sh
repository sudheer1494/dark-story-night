#!/usr/bin/env bash
# One-time setup. Everything is free & open source:
#   kokoro-onnx (github.com/thewh1teagle/kokoro-onnx) – Kokoro-82M TTS, Apache-2.0
#   cairocffi, opencv-python-headless, Pillow, soundfile, ffmpeg
set -e
M="${1:-$HOME/darkstory-models}"; mkdir -p "$M"
pip install --break-system-packages -q kokoro-onnx cairocffi opencv-python-headless soundfile pillow numpy 2>/dev/null || \
pip install -q kokoro-onnx cairocffi opencv-python-headless soundfile pillow numpy
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s "$M/kokoro.onnx" ] || curl -sL -o "$M/kokoro.onnx" "$R/kokoro-v1.0.int8.onnx"
[ -s "$M/voices.bin" ]  || curl -sL -o "$M/voices.bin"  "$R/voices-v1.0.bin"
command -v ffmpeg >/dev/null || echo "!! install ffmpeg (apt install ffmpeg / brew install ffmpeg)"
fc-list | grep -qi anton || echo "note: Anton font not found – captions fall back to DejaVu Sans Bold (get Anton free from Google Fonts)"
echo "models ready in $M"
