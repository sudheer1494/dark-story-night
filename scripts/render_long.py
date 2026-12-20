#!/usr/bin/env python3
"""Long-form (16:9, 5–20 min) Dark Story Night renderer.
usage: python3 render_long.py story.json OUT_DIR [--preview] [--tts-only]
Adds to the Shorts renderer: 1920x1080, chapter/title/end cards, cross-fades, per-scene sound
effects (engine, crickets, rain, anklets, bells), a sparse music bed, TTS caching, chapters list,
and a 1280x720 thumbnail.
"""
import json, os, sys, argparse, subprocess, random, math, re, hashlib, time
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art, scenes_india  # noqa: F401  (registers the long-form settings)
from render import ambience, boom, reverb, caption_chunks, FONT

W, H, FPS, SR = 1920, 1080, 30, 24000
XFADE = 0.45

# ------------------------------------------------------------------ voice (cached per line)
def tts_lines(story, models, cache):
    os.makedirs(cache, exist_ok=True)
    voice, speed = story.get("voice", "am_onyx"), story.get("speed", 0.85)
    k = None; out = []
    lines = [(ln if isinstance(ln, str) else ln["t"]) for sc in story["scenes"] for ln in sc.get("lines", [])]
    for i, text in enumerate(lines):
        key = hashlib.md5(f"{voice}|{speed}|{text}".encode()).hexdigest()[:16]
        p = os.path.join(cache, key + ".wav")
        if not os.path.exists(p):
            if k is None:
                from kokoro_onnx import Kokoro
                k = Kokoro(os.path.join(models, "kokoro.onnx"), os.path.join(models, "voices.bin"))
            a, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
            nz = np.where(np.abs(a) > 0.01)[0]
            a = a[max(nz[0] - 600, 0): nz[-1] + 1200] if len(nz) else a
            sf.write(p, a, sr)
            print(f"tts {i+1}/{len(lines)}", flush=True)
        out.append(sf.read(p, dtype="float32")[0])
    return out

# ------------------------------------------------------------------ procedural sound effects
def _env(n, att=0.05, rel=0.3):
    e = np.ones(n); a, r = int(att * SR), int(rel * SR)
    if a: e[:a] = np.linspace(0, 1, a)
    if r and r < n: e[-r:] = np.linspace(1, 0, r)
    return e

def sfx(name, n, rng):
    t = np.arange(n) / SR
    if name == "engine":                        # diesel idle rumble
        x = np.cumsum(rng.standard_normal(n)); x -= np.convolve(x, np.ones(300) / 300, "same"); x /= np.abs(x).max() + 1e-9
        puls = 0.6 + 0.4 * np.sin(2 * np.pi * 13 * t) ** 2
        return 0.16 * (x * puls + 0.5 * np.sin(2 * np.pi * 38 * t) * puls) * _env(n, 0.6, 0.6)
    if name == "crickets":
        x = np.zeros(n)
        for s in range(0, n, int(SR * 0.9)):
            for k in range(rng.integers(3, 6)):
                a = s + int(k * 0.06 * SR); b = min(a + int(0.035 * SR), n)
                if a < n: x[a:b] += np.sin(2 * np.pi * rng.uniform(4300, 4800) * t[a:b]) * np.hanning(b - a)
        return 0.035 * x
    if name == "rain":
        x = rng.standard_normal(n); x = x - np.convolve(x, np.ones(6) / 6, "same")
        return 0.06 * x * _env(n, 0.8, 0.8)
    if name == "jingle":                         # silver anklet bells
        x = np.zeros(n)
        for s in [int(SR * q) for q in (0.3, 0.55, 1.6, 1.85, 3.1)]:
            for f in (3150, 4410, 5230):
                m = min(n - s, int(SR * 0.6))
                if m > 0: x[s:s + m] += np.sin(2 * np.pi * f * t[:m] + rng.uniform(0, 6)) * np.exp(-t[:m] * 9)
        return 0.05 * x
    if name == "bells":                          # distant temple bell
        x = np.zeros(n)
        for s in range(int(SR * 0.4), n, int(SR * 3.2)):
            m = min(n - s, int(SR * 3))
            for f, g in ((620, 1), (1240, 0.4), (1810, 0.25)):
                x[s:s + m] += g * np.sin(2 * np.pi * f * t[:m]) * np.exp(-t[:m] * 1.3)
        return 0.06 * x
    if name == "water":                          # gurgling flood rising
        x = rng.standard_normal(n); x = np.convolve(x, np.ones(40) / 40, "same")
        return 0.25 * x * np.linspace(0.2, 1, n)
    if name == "song":                           # radio playing an old wedding tune by itself
        notes = [392, 440, 494, 440, 392, 330, 392, 440]; x = np.zeros(n); step = int(SR * 0.45)
        for i, s in enumerate(range(0, n, step)):
            m = min(step, n - s); f = notes[i % len(notes)]
            x[s:s + m] += (np.sin(2 * np.pi * f * t[:m]) + 0.3 * np.sin(4 * np.pi * f * t[:m])) * np.exp(-t[:m] * 3)
        x = np.round(x * 6) / 6                  # lo-fi, crushed like an old radio
        return 0.04 * x
    return np.zeros(n)

def music_bed(n, rng, mute_spans):
    t = np.arange(int(SR * 3.5)) / SR; x = np.zeros(n)
    scale = [220.0, 261.6, 329.6, 196.0, 174.6, 246.9]
    for s in range(int(SR * 2), n, int(SR * 4.2)):
        if any(a <= s / SR < b for a, b in mute_spans): continue
        f = scale[rng.integers(0, len(scale))]; m = min(len(t), n - s)
        tone = (np.sin(2 * np.pi * f * t[:m]) + 0.35 * np.sin(2 * np.pi * 2 * f * t[:m]) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t[:m])) * np.exp(-t[:m] * 1.1)
        x[s:s + m] += tone
    return 0.022 * reverb(x)

# ------------------------------------------------------------------ text overlays
def _font(size): return ImageFont.truetype(FONT, size)

def caption_img(text, red_words, size=64):
    font = _font(size); words = text.upper().split()
    img = Image.new("RGBA", (W, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    widths = [d.textlength(w + " ", font=font) for w in words]; x = (W - sum(widths)) / 2
    for w, wd in zip(words, widths):
        key = re.sub(r"[^A-Z0-9']", "", w)
        col = (235, 40, 40, 255) if key in red_words else (255, 255, 255, 255)
        d.text((x, 70), w, font=font, fill=col, anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0, 255)); x += wd
    a = np.array(img); return a[:, :, [2, 1, 0]], a[:, :, 3:4].astype(np.float32) / 255

def banner_img(text, size=58):
    img = Image.new("RGBA", (W, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    font = _font(size); tw = d.textlength(text, font=font)
    d.rounded_rectangle(((W - tw) / 2 - 30, 30, (W + tw) / 2 + 30, 120), 18, fill=(170, 10, 10, 235))
    d.text((W / 2, 75), text, font=font, fill=(255, 255, 255, 255), anchor="mm")
    a = np.array(img); return a[:, :, [2, 1, 0]], a[:, :, 3:4].astype(np.float32) / 255

def overlay(frame, img, a, y, x=0):
    h, w = img.shape[:2]; reg = frame[y:y + h, x:x + w]
    frame[y:y + h, x:x + w] = (reg * (1 - a) + img * a).astype(np.uint8)

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("story"); ap.add_argument("out")
    ap.add_argument("--models", default=os.path.expanduser("~/darkstory-models"))
    ap.add_argument("--preview", action="store_true"); ap.add_argument("--tts-only", action="store_true")
    A = ap.parse_args()
    story = json.load(open(A.story)); os.makedirs(A.out, exist_ok=True)
    art.set_canvas(landscape=True)
    slug = re.sub(r"[^a-z0-9]+", "-", story["title"].lower()).strip("-")
    red = {re.sub(r"[^A-Z0-9']", "", w.upper()) for w in story.get("red_words", [])}
    scenes = story["scenes"]

    if A.preview:
        art.character_sheet(story, os.path.join(A.out, f"{slug}-cast.png"))
        for i, sc in enumerate(scenes):
            b, g = art.render_scene(sc, story, seed=i + 7)
            cv2.imwrite(os.path.join(A.out, f"prev-{i+1:02d}.jpg"), cv2.resize(cv2.add(b, g), (480, 270)))
        print("preview written"); return

    clips = tts_lines(story, A.models, os.path.join(A.out, "tts_cache"))
    # ---- timeline
    t = 0.5; ci = 0; scene_t = []; caps = []; hits = []; voice = [np.zeros(int(SR * 0.5), np.float32)]; chapters = []
    for si, sc in enumerate(scenes):
        s0 = t
        if sc.get("chapter"): chapters.append((s0, sc["chapter"]))
        if "hit" in sc.get("fx", []): hits.append(t)
        lead = sc.get("lead", 0.0 if sc.get("setting") in ("title_card", "end_card") else story.get("scene_lead", 0.0))
        if lead: voice.append(np.zeros(int(SR * lead), np.float32)); t += lead
        for ln in sc.get("lines", []):
            a = clips[ci]; ci += 1
            pause = (ln.get("pause") if isinstance(ln, dict) else None) or story.get("pause", 0.45)
            text = ln if isinstance(ln, str) else ln["t"]
            caps += caption_chunks(text, len(a) / SR, t, maxch=30)
            voice += [a, np.zeros(int(SR * pause), np.float32)]; t += len(a) / SR + pause
        hold = sc.get("hold", 0.0); voice.append(np.zeros(int(SR * hold), np.float32)); t += hold
        scene_t.append((s0 if si else 0.0, t))
    total = t + story.get("tail", 0.5); scene_t[-1] = (scene_t[-1][0], total)
    print(f"TOTAL {total:.1f}s = {int(total // 60)}:{int(total % 60):02d}", flush=True)
    if A.tts_only: return

    # ---- audio mix
    n = int(total * SR) + SR
    v = reverb(np.concatenate(voice)); v = np.pad(v, (0, max(0, n - len(v))))[:n]
    rng = np.random.default_rng(11)
    mix = v * 0.95 + ambience(n) * 0.8
    mute = [(scene_t[i][0], scene_t[i][1]) for i, sc in enumerate(scenes) if "red" in sc.get("fx", []) or sc.get("setting") == "title_card"]
    mix += music_bed(n, rng, mute)
    for i, sc in enumerate(scenes):
        a0, a1 = scene_t[i]; k0, k1 = int(a0 * SR), min(int(a1 * SR), n)
        for name in sc.get("sfx", []):
            mix[k0:k1] += sfx(name, k1 - k0, rng)
    for h in hits:
        b = boom(); k = int(h * SR); mix[k:k + len(b)] += b[:max(0, n - k)]
    mix = np.tanh(mix * 1.05) * 0.92
    wav = os.path.join(A.out, f"{slug}.wav"); sf.write(wav, mix, SR)

    # ---- overlays
    grain = [cv2.merge([rng.integers(0, 14, (H, W), dtype=np.uint8)] * 3) for _ in range(6)]
    fogsrc = cv2.normalize(cv2.GaussianBlur(rng.integers(0, 255, (160, 1920), dtype=np.uint8), (0, 0), 16), None, 0, 55, cv2.NORM_MINMAX)
    fogc = np.array(art.PALETTES[story.get("palette", "blue")]["fog"][::-1])
    fog = (cv2.merge([fogsrc] * 3) * fogc * (np.sin(np.linspace(0, np.pi, 160))[:, None, None] ** 1.5)).astype(np.uint8)
    cap_imgs = {c: caption_img(c, red) for _, _, c in caps}
    hook = banner_img(story["hook_text"].upper()) if story.get("hook_text") else None
    wm = Image.new("RGBA", (520, 60)); ImageDraw.Draw(wm).text((500, 30), story.get("channel", "THE DARK STORY NIGHT"), font=_font(30), fill=(255, 255, 255, 110), anchor="rm")
    wm = np.array(wm); wm_img, wm_a = wm[:, :, [2, 1, 0]], wm[:, :, 3:4].astype(np.float32) / 255

    mp4 = os.path.join(A.out, f"{slug}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    nf = int(total * FPS); rnd = random.Random(5); flick = 1.0
    cur = -1; base = glow = None; last_frame = None; prev_last = None; t0 = time.time()
    for f in range(nf):
        tt = f / FPS
        si = next(i for i, (a, b) in enumerate(scene_t) if tt < b or i == len(scene_t) - 1)
        if si != cur:
            prev_last = last_frame; cur = si
            base, glow = art.render_scene(scenes[si], story, seed=si + 7)
            if not glow.any(): glow = None
        a0, a1 = scene_t[si]; p = min(max((tt - a0) / max(a1 - a0, 1e-3), 0), 1)
        sc = scenes[si]; fx = sc.get("fx", [])
        z0, z1 = sc.get("zoom", (1.0, 1.08))
        if "fast" in fx: e = p ** 3; z1 = max(z1, 1.3)
        elif "pull" in fx: z0, z1 = z1, z0; e = 1 - (1 - p) ** 2
        else: e = p * p * (3 - 2 * p)
        z = z0 + (z1 - z0) * e; k = (W / art.CW) * z
        fxc, fyc = sc.get("focus", (0.5, 0.5))
        tx = W / 2 - k * art.CW * fxc; ty = H / 2 - k * art.CH * fyc
        tx = min(0, max(W - k * art.CW, tx)); ty = min(0, max(H - k * art.CH, ty))
        if "shake" in fx or (tt - a0 < 0.4 and "hit" in fx): tx += rnd.uniform(-8, 8); ty += rnd.uniform(-8, 8)
        M = np.float32([[k, 0, tx], [0, k, ty]])
        fr = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR)
        if glow is not None:
            pulse = 0.7 + 0.3 * math.sin(tt * 5.0) if "pulse" in fx else 1.0
            fr = cv2.addWeighted(fr, 1.0, cv2.warpAffine(glow, M, (W, H)), pulse, 0)
        if sc.get("setting") not in ("title_card", "end_card", "feet"):
            off = int(tt * 30) % 1920
            band = cv2.resize(np.roll(fog, -off, axis=1), (W, 420))
            fr[H - 480:H - 60] = cv2.add(fr[H - 480:H - 60], band)
        fr = cv2.add(fr, grain[f % 6]) if f % 2 else cv2.subtract(fr, grain[f % 6])
        if "flicker" in fx:
            flick = rnd.uniform(0.3, 0.6) if rnd.random() < 0.06 else min(1.0, flick + 0.25)
            if flick < 1: fr = cv2.convertScaleAbs(fr, alpha=flick)
        if "hit" in fx and tt - a0 < 0.07: fr = cv2.addWeighted(fr, 0.4, np.full_like(fr, 255), 0.6, 0)
        elif si > 0 and tt - a0 < XFADE and prev_last is not None and "hit" not in fx and "cut" not in fx:
            fr = cv2.addWeighted(fr, (tt - a0) / XFADE, prev_last, 1 - (tt - a0) / XFADE, 0)
        if f == nf - 1 or tt + 1 / FPS >= a1: last_frame = fr.copy()
        if sc.get("setting") not in ("title_card", "end_card"): overlay(fr, wm_img, wm_a, 24, W - 544)
        if hook and tt < story.get("hook_secs", 4.0): overlay(fr, hook[0], hook[1], 40)
        for c0, c1, c in caps:
            if c0 <= tt < c1:
                ci_, ca = cap_imgs[c]; overlay(fr, ci_, ca, H - 190); break
        ff.stdin.write(fr.tobytes())
        if sc.get("thumb") and abs(tt - (a0 + a1) / 2) < 0.5 / FPS:
            th = cv2.resize(fr, (1280, 720)); cv2.imwrite(os.path.join(A.out, f"{slug}-thumb-raw.jpg"), th)
        if f % 900 == 0: print(f"frame {f}/{nf}  {time.time()-t0:.0f}s", flush=True)
    ff.stdin.close(); ff.wait(); os.remove(wav)

    # ---- thumbnail with text
    raw = os.path.join(A.out, f"{slug}-thumb-raw.jpg")
    if os.path.exists(raw) and story.get("thumb_text"):
        im = Image.open(raw).convert("RGB"); d = ImageDraw.Draw(im); y = 70
        for i, line in enumerate(story["thumb_text"]):
            fnt = _font(130 if i == 0 else 96)
            d.text((60, y), line.upper(), font=fnt, fill=(255, 230, 0) if i == 0 else (255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0)); y += 150
        im.save(os.path.join(A.out, f"{slug}-thumbnail.jpg"), quality=92)
    meta = story.get("upload", {})
    chap = "\n".join(f"{int(s // 60)}:{int(s % 60):02d} {name}" for s, name in [(0.0, chapters[0][1] if chapters and chapters[0][0] < 1 else "Cold open")] + [c for c in chapters if c[0] >= 1])
    with open(os.path.join(A.out, f"{slug}-upload.txt"), "w") as fh:
        fh.write(f"TITLE: {meta.get('title', story['title'])}\n\nDESCRIPTION:\n{meta.get('description', '')}\n\nCHAPTERS:\n{chap}\n\n"
                 f"TAGS: {', '.join(meta.get('tags', []))}\n\nPINNED COMMENT: {meta.get('pinned', '')}\n\nLENGTH: {int(total // 60)}:{int(total % 60):02d}\n")
    print(f"done {mp4} {total:.1f}s", flush=True)

if __name__ == "__main__":
    main()
