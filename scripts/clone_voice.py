#!/usr/bin/env python3
"""Narrate in Sudh's own voice for free, using the reference clips in voice/samples/.

Engine: Chatterbox (Resemble AI, MIT licence, commercial use OK) — zero-shot cloning
from a 10–30 s reference clip. No ElevenLabs credits are used.

usage:
  python3 scripts/clone_voice.py "text to speak" out.wav [--ref voice/samples/ref-calm.wav]
  python3 scripts/clone_voice.py --file script.txt out.wav          # long scripts, split by sentence
setup (once):  pip install chatterbox-tts   (weights download from huggingface.co on first run)
"""
import argparse, os, re, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REF = os.path.join(HERE, "..", "voice", "samples", "ref-calm.wav")

def sentences(text, maxlen=280):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    out, cur = [], ""
    for p in parts:
        if len(cur) + len(p) > maxlen and cur: out.append(cur); cur = p
        else: cur = (cur + " " + p).strip()
    if cur: out.append(cur)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?"); ap.add_argument("out")
    ap.add_argument("--file"); ap.add_argument("--ref", default=DEFAULT_REF)
    ap.add_argument("--exaggeration", type=float, default=0.55, help="0.3 calm … 0.9 dramatic")
    ap.add_argument("--cfg", type=float, default=0.4, help="lower = slower, more deliberate pacing")
    a = ap.parse_args()
    text = open(a.file).read() if a.file else a.text
    if not text: sys.exit("give text or --file")
    import torch
    from chatterbox.tts import ChatterboxTTS
    dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    model = ChatterboxTTS.from_pretrained(device=dev)
    chunks, gap = [], np.zeros(int(model.sr * 0.35), np.float32)
    for i, s in enumerate(sentences(text)):
        wav = model.generate(s, audio_prompt_path=a.ref, exaggeration=a.exaggeration, cfg_weight=a.cfg)
        chunks += [wav.squeeze(0).cpu().numpy(), gap]
        print(f"[{i+1}] {s[:60]}")
    sf.write(a.out, np.concatenate(chunks), model.sr)
    print("wrote", a.out)

if __name__ == "__main__":
    main()
