# Viral dark-story patterns (Shorts, 40–55 s)

Use these as *structures*, never copy a story. Every script must be original fiction.

## Proven formats
| Pattern | Hook shape | Twist engine | Example in /stories |
|---|---|---|---|
| Dead-relative call | "My ___ died last ___. Last night she called." | Warning from the dead gets flipped | grandma-called.json |
| Night-shift routine | "Every night at 3:17 the same ___." | Routine breaks → CCTV/mirror shows the truth → narrator is the anomaly | the-317-customer.json |
| Rules horror | "The ___ left me a list of rules." | Hidden last rule recontextualizes everything | babysitter-rules.json |
| Voice mimic | "Mom called me from the kitchen…" | Real person whispers "that's not me" | |
| Two-sentence twist | Normal sentence → impossible detail | Last 5 words carry the scare | |
| Missing poster / photo | "I found a photo of me sleeping…" | Photo was taken tonight | |
| Wrong number / text | "Unknown number: don't look at the window" | The sender is inside | |
| Loop ending | Last line = first line's situation from the other side | Drives rewatches | |

## Script rules
1. **Hook ≤ 2 seconds**: first line states the impossible fact (death, same time every night, rules). Hook banner text = the short version.
2. **One location jump per 7–9 s**; one scene per story beat; each scene 2–3 narration lines.
3. **Escalation ladder**: normal → odd → rule broken → reveal (red grade + hit) → twist line.
4. **Last line ≤ 12 words**, ends on the scariest word. Add `"hold": 0.8–1.0` after it.
5. 110–140 words total → 45–55 s with voice speed 0.9.
6. Concrete numbers (3:17, eight months, three knocks) beat vague ones.
7. Pinned comment = a question about the twist (comment bait).

## Research loop (when asked to "analyse viral stories")
- WebSearch: "r/TwoSentenceHorror top month", "r/nosleep top", "scary story shorts most viewed this week".
- If vidIQ is connected and the user OKs credits: `vidiq_outliers` / `vidiq_youtube_search` on "scary story shorts" for title mechanisms.
- Extract only the *mechanism* (hook shape + twist engine) into the table above, then write a fresh story with new characters, setting and twist.

## Characters
Each story defines 2–3 silhouettes; the same definition is reused in every scene so the cast stays consistent.
`kind`: adult | child | old | entity · `hair`: long | bun | hat · `dress`: true · `build`: 0.8–1.2 · `height`: multiplier
`eyes`/`grin`: glowing face (use only on the threat) · `eye_color`: [r,g,b] 0–1 · per-scene `override` e.g. `{"pose": "phone"}`
