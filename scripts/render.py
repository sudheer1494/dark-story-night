#!/usr/bin/env python3
"""Render a Dark Story Night Short from a story JSON.
usage: python3 render.py story.json OUT_DIR [--models DIR]
Free/open-source stack: Kokoro-82M TTS (kokoro-onnx, GitHub), cairo, OpenCV, Pillow, ffmpeg.
"""
import json, os, sys, argparse, subprocess, random, math, re
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art

W, H, FPS, SR = 1080, 1920, 30, 24000
FONT = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
if not os.path.exists(FONT):
    import glob; FONT = (glob.glob("/usr/share/fonts/**/Anton*.ttf", recursive=True) or glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True))[0]

# ------------------------------------------------------------------ voice
def tts_lines(story, models):
    if story.get("voice_ref"):                      # Sudh's own cloned voice (Chatterbox, free)
        import torch
        from chatterbox.tts import ChatterboxTTS
        global SR
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        m = ChatterboxTTS.from_pretrained(device=dev); SR = m.sr
        ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", story["voice_ref"])
        return [m.generate(ln if isinstance(ln, str) else ln["t"], audio_prompt_path=ref,
                           exaggeration=story.get("exaggeration", 0.55), cfg_weight=0.4).squeeze(0).cpu().numpy().astype(np.float32)
                for sc in story["scenes"] for ln in sc["lines"]]
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(models, "kokoro.onnx"), os.path.join(models, "voices.bin"))
    voice, speed = story.get("voice", "am_onyx"), story.get("speed", 0.9)
    out = []
    for sc in story["scenes"]:
        for ln in sc["lines"]:
            text = ln if isinstance(ln, str) else ln["t"]
            a, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
            nz = np.where(np.abs(a) > 0.01)[0]                       # trim edge silence
            a = a[max(nz[0] - 600, 0): nz[-1] + 1200] if len(nz) else a
            out.append(a.astype(np.float32))
    return out

# ------------------------------------------------------------------ sound design (procedural, no samples needed)
def ambience(n, seed=1):
    r = np.random.default_rng(seed); t = np.arange(n) / SR
    brown = np.cumsum(r.standard_normal(n)); brown -= np.convolve(brown, np.ones(4000) / 4000, "same"); brown /= np.abs(brown).max() + 1e-9
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
    drone = (np.sin(2 * np.pi * 41.2 * t) + 0.6 * np.sin(2 * np.pi * 61.7 * t + 1) + 0.25 * np.sin(2 * np.pi * 82.4 * t * (1 + 0.002 * np.sin(t)))) * lfo
    return 0.05 * brown + 0.05 * drone

def boom(seed=2):
    n = int(SR * 2.2); t = np.arange(n) / SR; r = np.random.default_rng(seed)
    f = 70 * np.exp(-t * 1.5) + 28
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.8)
    s += 0.35 * r.standard_normal(n) * np.exp(-t * 9)
    return 0.55 * s

def reverb(x):
    y = x.copy()
    for d, g in [(0.047, 0.32), (0.083, 0.24), (0.131, 0.16), (0.197, 0.10), (0.29, 0.06)]:
        k = int(d * SR); y[k:] += g * x[:-k]
    return y

# ------------------------------------------------------------------ captions
def caption_chunks(text, dur, start, maxch=16):
    words = text.split(); chunks, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxch:
            chunks.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
        if w[-1] in ".,?!…" and len(cur) > 6: chunks.append(cur); cur = ""
    if cur: chunks.append(cur)
    tot = sum(len(c) + 3 for c in chunks); t = start; res = []
    for c in chunks:
        d = dur * (len(c) + 3) / tot; res.append((t, t + d, c)); t += d
    return res

def caption_img(text, red_words, size=104):
    font = ImageFont.truetype(FONT, size)
    words = text.upper().split()
    img = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    widths = [d.textlength(w + " ", font=font) for w in words]
    x = (W - sum(widths)) / 2
    for w, wd in zip(words, widths):
        key = re.sub(r"[^A-Z0-9']", "", w)
        col = (235, 30, 30, 255) if key in red_words else (255, 255, 255, 255)
        d.text((x, 150), w, font=font, fill=col, anchor="lm", stroke_width=9, stroke_fill=(0, 0, 0, 255)); x += wd
    a = np.array(img); return a[:, :, [2, 1, 0]], a[:, :, 3:4].astype(np.float32) / 255

def banner_img(text, size=78, bg=(20, 0, 160)):
    img = Image.new("RGBA", (W, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    while True:                                   # shrink to fit the frame
        font = ImageFont.truetype(FONT, size); tw = d.textlength(text, font=font)
        if tw <= W - 140 or size <= 40: break
        size -= 4
    d.rounded_rectangle(((W - tw) / 2 - 36, 50, (W + tw) / 2 + 36, 170), 22, fill=(bg[2], bg[1], bg[0], 235))
    d.text((W / 2, 110), text, font=font, fill=(255, 255, 255, 255), anchor="mm")
    a = np.array(img); return a[:, :, [2, 1, 0]], a[:, :, 3:4].astype(np.float32) / 255

def overlay(frame, img, a, y):
    h = img.shape[0]; reg = frame[y:y + h]
    frame[y:y + h] = (reg * (1 - a) + img * a).astype(np.uint8)

# ------------------------------------------------------------------ main render
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("story"); ap.add_argument("out")
    ap.add_argument("--models", default=os.path.expanduser("~/darkstory-models"))
    ap.add_argument("--preview", action="store_true", help="only write stills, no video")
    A = ap.parse_args()
    story = json.load(open(A.story)); os.makedirs(A.out, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", story["title"].lower()).strip("-")
    red = {re.sub(r"[^A-Z0-9']", "", w.upper()) for w in story.get("red_words", [])}

    art.character_sheet(story, os.path.join(A.out, f"{slug}-cast.png"))
    layers = [art.render_scene(sc, story, seed=i + 7) for i, sc in enumerate(story["scenes"])]
    if A.preview:
        for i, (b, g) in enumerate(layers):
            cv2.imwrite(os.path.join(A.out, f"{slug}-scene{i+1}.jpg"), cv2.resize(cv2.add(b, g), (540, 960)))
        print("preview written"); return

    # --- audio timeline
    clips = tts_lines(story, A.models)
    voice = []; scene_t = []; caps = []; hits = []; t = 0.35; voice.append(np.zeros(int(SR * 0.35), np.float32)); ci = 0
    for si, sc in enumerate(story["scenes"]):
        s0 = t
        if "hit" in sc.get("fx", []): hits.append(t)
        for ln in sc["lines"]:
            a = clips[ci]; ci += 1
            pause = (ln.get("pause") if isinstance(ln, dict) else None) or 0.32
            text = ln if isinstance(ln, str) else ln["t"]
            caps += caption_chunks(text, len(a) / SR, t)
            voice += [a, np.zeros(int(SR * pause), np.float32)]; t += len(a) / SR + pause
        t += sc.get("hold", 0.0); voice.append(np.zeros(int(SR * sc.get("hold", 0.0)), np.float32))
        scene_t.append((s0 if si else 0.0, t))
    tail = story.get("tail", 1.2); voice.append(np.zeros(int(SR * tail), np.float32)); total = t + tail
    scene_t[-1] = (scene_t[-1][0], total)
    v = reverb(np.concatenate(voice)); n = len(v)
    mix = v * 0.95 + ambience(n)
    for h in hits:
        b = boom(); k = int(h * SR); mix[k:k + len(b)] += b[:n - k]
    mix = np.tanh(mix * 1.1) * 0.92
    wav = os.path.join(A.out, f"{slug}.wav"); sf.write(wav, mix, SR)

    # --- precomputed overlays
    rng = np.random.default_rng(3)
    grain = [cv2.merge([rng.integers(0, 16, (H, W), dtype=np.uint8)] * 3) for _ in range(6)]
    fogsrc = cv2.GaussianBlur(rng.integers(0, 255, (240, 1080), dtype=np.uint8), (0, 0), 18)
    fogsrc = cv2.normalize(fogsrc, None, 0, 60, cv2.NORM_MINMAX)
    fogc = np.array(art.PALETTES[story.get("palette", "blue")]["fog"][::-1])
    fog = (cv2.merge([fogsrc] * 3) * fogc).astype(np.float32)
    fade = np.sin(np.linspace(0, np.pi, 240))[:, None, None] ** 1.5           # feathered top/bottom edges
    fog = (fog * fade).astype(np.uint8)
    cap_imgs = {c: caption_img(c, red) for _, _, c in caps}
    hook = banner_img(story.get("hook_text", "").upper()) if story.get("hook_text") else None
    font = ImageFont.truetype(FONT, 40); wm = Image.new("RGBA", (W, 80)); ImageDraw.Draw(wm).text((W / 2, 40), story.get("channel", "THE DARK STORY NIGHT"), font=font, fill=(255, 255, 255, 120), anchor="mm")
    wm = np.array(wm); wm_img, wm_a = wm[:, :, [2, 1, 0]], wm[:, :, 3:4].astype(np.float32) / 255

    mp4 = os.path.join(A.out, f"{slug}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    nf = int(total * FPS); rnd = random.Random(5); flick = 1.0
    for f in range(nf):
        tt = f / FPS
        si = next(i for i, (a, b) in enumerate(scene_t) if tt < b or i == len(scene_t) - 1)
        a0, a1 = scene_t[si]; p = min(max((tt - a0) / max(a1 - a0, 1e-3), 0), 1)
        sc = story["scenes"][si]; fx = sc.get("fx", []); base, glow = layers[si]
        z0, z1 = sc.get("zoom", (1.0, 1.10))
        if "fast" in fx: e = p ** 3; z1 = max(z1, 1.35)
        elif "pull" in fx: z0, z1 = z1, z0; e = 1 - (1 - p) ** 2
        else: e = p * p * (3 - 2 * p)
        z = z0 + (z1 - z0) * e
        k = (W / art.CW) * z
        fx_c, fy_c = sc.get("focus", (0.5, 0.45))
        cx, cy = art.CW * fx_c, art.CH * fy_c
        tx = W / 2 - k * cx; ty = H * 0.45 - k * cy
        tx = min(0, max(W - k * art.CW, tx)); ty = min(0, max(H - k * art.CH, ty))
        if "shake" in fx or (tt - a0 < 0.4 and "hit" in fx):
            tx += rnd.uniform(-9, 9); ty += rnd.uniform(-9, 9)
        M = np.float32([[k, 0, tx], [0, k, ty]])
        fr = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR)
        if glow is not None and glow.any():
            pulse = 0.75 + 0.25 * math.sin(tt * 5.0) if "pulse" in fx else 1.0
            fr = cv2.addWeighted(fr, 1.0, cv2.warpAffine(glow, M, (W, H)), pulse, 0)
        off = int(tt * 25) % W
        band = cv2.resize(np.roll(fog, -off, axis=1), (W, 640))
        fr[H - 760:H - 120] = cv2.add(fr[H - 760:H - 120], band)
        fr = cv2.add(fr, grain[f % 6]) if f % 2 else cv2.subtract(fr, grain[f % 6])
        if "flicker" in fx:
            if rnd.random() < 0.08: flick = rnd.uniform(0.25, 0.6)
            else: flick = min(1.0, flick + 0.25)
            if flick < 1: fr = cv2.convertScaleAbs(fr, alpha=flick)
        if "hit" in fx and tt - a0 < 0.07:
            fr = cv2.addWeighted(fr, 0.4, np.full_like(fr, 255), 0.6, 0)
        if tt - a0 < 0.12 and si > 0:                                         # dip-from-black on cuts
            fr = cv2.convertScaleAbs(fr, alpha=(tt - a0) / 0.12)
        overlay(fr, wm_img, wm_a, 70)
        if hook and tt < story.get("hook_secs", 3.0): overlay(fr, hook[0], hook[1], 960)
        for c0, c1, c in caps:
            if c0 <= tt < c1:
                ci_, ca = cap_imgs[c]; overlay(fr, ci_, ca, 1180); break
        ff.stdin.write(fr.tobytes())
        if f == int(FPS * 1.2): cv2.imwrite(os.path.join(A.out, f"{slug}-thumb.jpg"), fr)
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    meta = story.get("upload", {})
    with open(os.path.join(A.out, f"{slug}-upload.txt"), "w") as fh:
        fh.write(f"TITLE: {meta.get('title', story['title'])}\n\nDESCRIPTION:\n{meta.get('description', '')}\n\nTAGS: {', '.join(meta.get('tags', []))}\n\n"
                 f"PINNED COMMENT: {meta.get('pinned', '')}\n\nLENGTH: {total:.1f}s\n\nSCRIPT:\n" +
                 "\n".join((l if isinstance(l, str) else l['t']) for s in story['scenes'] for l in s['lines']))
    print(f"done {mp4} {total:.1f}s")

if __name__ == "__main__":
    main()
