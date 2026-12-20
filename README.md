# dark-story-night

Free, open-source production kit for **The Dark Story Night** (@TheDarkStoryNight).

| Folder | What's in it |
|---|---|
| `SKILL.md` | The Claude skill: research → original story → characters → render → upload text |
| `scripts/render.py` | Story JSON → finished 1080x1920 Short (silhouette art, captions, sound design) |
| `scripts/art.py` | Procedural scenes + consistent silhouette characters |
| `scripts/clone_voice.py` | Narrate in Sudh's own voice for free (Chatterbox, from `voice/samples`) |
| `scripts/setup.sh` | One-time install (Kokoro free narrator, Python packages) |
| `stories/` | Example stories: Grandma Called, The 3:17 Customer, The Babysitter Rules |
| `references/` | Viral pattern notes, 60 s CGI scripts, 10-minute CGI scripts |
| `voice/` | Reference clips of the Dheer voice + how to use them |

## Quick start
```bash
bash scripts/setup.sh
python3 scripts/render.py stories/grandma-called.json out/grandma            # free Kokoro voice
pip install chatterbox-tts                                                      # for your own voice
# add  "voice_ref": "voice/samples/ref-calm.wav"  to a story, then render again
```
