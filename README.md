# ElevenLabs Voice Changer v2 — 12 showcases, measured

Twelve small Python projects, each showing one part of the ElevenLabs Voice Changer v2 API
(`eleven_voice_changer_v2`), plus a probe (P0) that tests what the docs leave open.
Every project ran end to end against the live API on 2026-12-10 and wrote measured checks (`outputs/*/checks.txt`):
**48 of 50 pass/fail checks pass**, plus 19 INFO lines that record a measurement with no pass criterion. The two failures are findings: P3 (`voice_changer_mode=singing` on a spoken take did not sing) and P10 (the first audiobook chunk is 315.4 s, over 5 minutes, and the API accepted it).

**Full documentation with audio players for every output: [docs/index.html](https://az9713.github.io/elevenlabs-voice-changer-demos/docs/index.html)**
(GitHub Pages). Blind A/B test: [docs/blind-test.html](https://az9713.github.io/elevenlabs-voice-changer-demos/docs/blind-test.html).

| # | Project | Feature shown | Credits |
|---|---|---|---|
| P0 | Probe and guardrails | billing, error contract, 48 kHz formats, seed, run-to-run baseline | 1,000 |
| P1 | Bard Dial Board | `melody_strength` × `cadence_strength` grid, `voice_settings` | 1,712 |
| P2 | One-Man Barbershop Quartet | singing mode, `pitch_shift_semitones`, `seed`, Nathaniel as the bass | 1,547 |
| P3 | Say It, Then Sing It | speak-to-sing (not produced via singing mode) | 273 |
| P4 | Accent Atlas | all 8 `target_accent` values, `accent_strength` sweep | 1,274 |
| P5 | Noisy Kitchen Rescue | `remove_background_noise` | 832 |
| P6 | Walkie-Talkie Monster Mic | `/stream`, `file_format=pcm_s16le_16`, opus, browser page | 814 |
| P7 | Cast-of-One Audio Drama | all speech controls in one pipeline | 523 |
| P8 | Design-a-Monster | Voice Design voices as targets | 297 (+ design) |
| P9 | v1 vs v2 Blind Test | model comparison, sung key | 1,008 |
| P10 | Two-Chunk Audiobook | over-5-minute input, chunk and stitch | 8,018 |
| P11 | Pet Narrator | MP4 as input | 121 |
| P12 | Pirate Voicemail | `ulaw_8000`, `alaw_8000` | 225 |

Synthesized inputs (TTS): 3,127 credits. The files in this repo cost 20,771 credits, itemised per request in `ledger.jsonl`
(the latest call per file). Music API and Voice Design calls return no request id, so they are not itemised (about 1,000 credits).
The source voice was changed once and every voice-dependent file made again; that rerun cost 18,968 credits by the account counter.
`ledger.jsonl` keeps every call of both runs.

## Main findings (details in the docs)

- Price measured at **11 credits per second of input** (~660/min) on the Creator plan, not the documented 1,000/min. Failed 400 requests cost 0.
- `remove_background_noise` costs nothing extra. Longer output from `cadence_strength` is not billed extra.
- `pitch_shift_semitones` is within 0.14 semitone; singing mode keeps the sung key (+0.00); v1 shifts sung takes by −4 to −6 semitones.
- `seed` had no measurable effect in this run: speech-mode repeats matched at 0.993–0.994 with any seed or none, and singing mode with noise removal gave 0.947 against 0.949. A 6 min 4 s file converted whole despite the documented 5-minute limit. `wav_48000` works on Creator. MP4 input works.
- All source performances are **synthesized** in Nathaniel, a voice from the ElevenLabs voice library (`eleven_v3` TTS, Music API for singing). No human recordings.

## Run

```bash
pip install requests numpy imageio-ffmpeg
echo ELEVENLABS_API_KEY=sk_your_key > .env
python run_all.py                    # all projects; existing outputs are reused (0 credits)
python -m projects.p06_walkie serve  # browser walkie-talkie on http://localhost:8799
python build_docs.py                 # rebuild docs/ from outputs, checks and ledger
```

Layout: `vc.py` (API client, credit ledger, measurements) · `make_inputs.py` (synthesized performances) ·
`projects/pNN_*.py` (one per showcase) · `inputs/` · `outputs/pNN_*/` (audio + `checks.txt`) · `ledger.jsonl` (every request, status, timing, exact credits).
