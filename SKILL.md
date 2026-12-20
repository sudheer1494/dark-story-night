---
name: dark-story-night-shorts
description: Make finished scary-story YouTube Shorts for The Dark Story Night (@TheDarkStoryNight) from scratch with free open-source tools — viral-pattern research, original script, consistent silhouette characters, Kokoro voice, captions, sound design, MP4. Use for "make a dark story short", "scary story short for my channel", "/dark-story-night".
---

# Dark Story Night Shorts

Produces 1080x1920 Shorts (40–55 s): animated silhouette scenes, glowing-eyed entities, Kokoro-82M narration with reverb, word-chunk captions with red keywords, procedural drone + impact hits, hook banner, watermark, cast sheet, thumbnail and upload text. 100% free/open source, CPU only (~3 min render per Short on 2 cores).

Stack: kokoro-onnx (GitHub, Apache-2.0) · cairocffi · OpenCV · Pillow · soundfile · ffmpeg. Fonts: Anton (Google Fonts, OFL).

## Workflow
1. **Setup once**: `bash scripts/setup.sh` (downloads Kokoro model from GitHub releases to `~/darkstory-models`).
2. **Research** (when asked to analyse viral stories): follow `references/viral-patterns.md` → pick a pattern, extract only the hook shape + twist engine. Never copy a real story.
3. **Write story JSON** in `stories/<slug>.json` — copy the shape of an example:
   - `palette`: blue | red | green | violet · `voice`: am_onyx (deep male), bm_george (British male), af_bella / af_nicole (female) · `speed` 0.88–0.95
   - `hook_text`, `red_words` (caption words shown in red — avoid common words like ME/I)
   - `characters`: 2–3 definitions (see patterns doc) reused in every scene
   - `scenes[]`: `setting` (phone, room, house, hallway, road, forest, store, monitor, note), `args`, `chars` [{id,x,s,dy,flip,override}], `monitor` (CCTV figures for store/monitor), `lines` (string or {t,pause}), `fx` (hit, flicker, pulse, red, fast, pull, shake), `zoom` [from,to], `focus` [x,y], `hold`
   - `upload`: title, description, tags, pinned
4. **Preview**: `python3 scripts/render.py stories/X.json out/X --preview` → look at the scene stills + cast sheet; fix framing (focus/s/dy) before the full render.
5. **Render**: `python3 scripts/render.py stories/X.json out/X` → `X.mp4`, `X-thumb.jpg`, `X-cast.png`, `X-upload.txt`.
6. **Check**: pull 6 stills with `ffmpeg -ss T -i X.mp4 -frames:v 1`, confirm captions don't collide with the hook banner and the reveal frame reads.
7. **Deliver**: save the MP4, thumbnail, cast sheet and upload text to Google Drive (folder "The Dark Story Night/Shorts").

## Long-form (10-minute) videos
- `python3 scripts/render_long.py stories/the-banyan-road.json out/banyan --preview` → one still per scene (check framing).
- `--tts-only` → records narration (cached per line) and prints TOTAL length. Hit the target with `pause`, `scene_lead` and per-scene `hold` without re-recording.
- Full render: 1920x1080, chapter cards (`setting: title_card` + `chapter`), end card, cross-fades, per-scene `sfx` (engine, crickets, rain, jingle, bells, water, song), music bed, thumbnail (`thumb: true` scene + `thumb_text`), chapters in the upload text.
- Extra settings: banyan, truck_road, cab (+mirror face/smile, fogwall, tree, woman_far, temple, water), dhaba, wedding, flood, river_temple, feet, title_card, end_card. Ghost characters: `"tint": [r,g,b]`. Flashbacks: fx `sepia`.
- About 1,230 words of narration + pauses ≈ 10:00. Render ≈ 11 min on 2 CPU cores plus ≈ 15 min for narration.

## Rules
- Original fiction only; label "Original fiction" in the description. Enable YouTube's altered/synthetic content disclosure if required.
- Keep the threat's face glowing only in the reveal scenes; earlier scenes keep it small/distant.
- 110–140 words of narration; last line ≤ 12 words ending on the scariest word.
