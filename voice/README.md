# Voice: Dheer (Sudh's own voice)

These clips let the pipeline narrate in Sudh's voice for **free**, with no ElevenLabs credits.
`scripts/clone_voice.py` and `scripts/render.py` feed one clip to **Chatterbox**
(Resemble AI, MIT licence, fine for monetized channels), which copies the voice from it.

## Files expected in `samples/`
| File | Length | Tone |
|---|---|---|
| `ref-calm.wav` | 12–20 s | normal storytelling (default) |
| `ref-tense.wav` | 10–15 s | slower, tense build-up |
| `ref-whisper.wav` | 8–12 s | soft, close, whispered reveal |
| `dheer-elevenlabs-master.mp3` | full take | the original ElevenLabs render, kept for re-cutting |

Rules for a good reference: one speaker, no music, no reverb, WAV 24 kHz or more, and it starts and ends on silence.
Cut a clip: `ffmpeg -i dheer-elevenlabs-master.mp3 -ss 0 -t 15 -ar 24000 -ac 1 ref-calm.wav`

## Use it
- One line: `python3 scripts/clone_voice.py "Tonight's story begins..." out.wav --ref voice/samples/ref-calm.wav`
- Whole Short: add `"voice_ref": "voice/samples/ref-calm.wav"` to a story JSON, then run `render.py` as usual.
- 10-minute script: `python3 scripts/clone_voice.py --file script.txt narration.wav`

Keep this repo **private**: anyone with these clips can copy the voice.
