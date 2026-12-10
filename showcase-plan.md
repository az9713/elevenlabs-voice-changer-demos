> **Superseded 2026-12-10.** This was the plan before the build. The projects are built; measured results,
> real costs (about 660 credits per minute, not 1,000) and findings are in `docs/index.html` and `README.md`.

# Voice Changer v2 — showcase plan (2026-12-10)

Status: plan only. Nothing is built. 0 credits are spent.

## Price rule
- 1,000 credits = 1 minute of input audio (docs: "1,000 characters per minute of processed audio", v1 and v2 same).
- 90,000 credits = 90 minutes of input audio.
- Formula per project: input seconds × number of calls ÷ 60 × 1,000.
- Every sweep point and every extra take is one call.

## Sources
- https://elevenlabs.io/docs/overview/capabilities/voice-changer (the six v2 fields, key facts)
- https://elevenlabs.io/docs/eleven-creative/playground/voice-changer (input formats incl. MP4/MOV, 50 MB)
- https://elevenlabs.io/docs/api-reference/speech-to-speech/convert and /stream (seed, remove_background_noise, file_format, voice_settings, output_format)
- Local skill `~/.claude/skills/voice-changer/SKILL.md` is out of date: it recommends deprecated `eleven_multilingual_sts_v2` and lists none of the six v2 fields.

## Feature × project matrix
| Feature | Project |
|---|---|
| `melody_strength`, `cadence_strength` | P1 |
| `voice_settings` (stability, similarity_boost, style, use_speaker_boost) | P1 |
| `voice_changer_mode=singing`, `pitch_shift_semitones`, `seed`, own clone as target | P2 |
| speak-to-sing | P3 |
| `target_accent` (8 values), `accent_strength` | P4 |
| `remove_background_noise` | P5 |
| `/stream`, `file_format=pcm_s16le_16`, `opus_48000_64` | P6 |
| many voices + all speech controls in one pipeline | P7 |
| designed voices as target | P8 |
| v1 against v2 on the same take, 48 kHz | P9 |
| 5-minute limit, chunk-and-stitch, fixed seed across chunks | P10 |
| video file as input | P11 |
| `ulaw_8000` / `alaw_8000` telephony output | P12 |
| mode-mismatch errors, v1+v2-field error, `copyrighted_material_detected` | P0 |

## Budget
| # | Project | Calls × seconds | Credits | Verdict |
|---|---|---|---|---|
| P0 | Probe + guardrail suite | 6 billed × 10 s (error calls expected free) | 1,000 | Build first |
| P1 | Bard Dial Board | 15 × 20 s | 5,000 | Build |
| P2 | One-Man Barbershop Quartet | 14 × 30 s | 7,000 | Build |
| P3 | Say It, Then Sing It | 1 × 15 s test, then 8 × 15 s | 2,250 | Build after test passes |
| P4 | Accent Atlas | 13 × 30 s | 6,500 | Build |
| P5 | Noisy Kitchen Rescue | 6 × 30 s | 3,000 (+1,500 if isolation billed) | Build |
| P6 | Walkie-Talkie Monster Mic | 60 × 5 s | 5,000 | Build |
| P7 | Cast-of-One Audio Drama | 2 × 240 s | 8,000 | Build |
| P8 | Design-a-Monster | 6 × 20 s | 2,000 (+ Voice Design cost, unknown) | Build |
| P9 | v1 vs v2 Blind Test | 10 × 20 s | 3,333 | Build |
| P10 | Two-Chunk Audiobook | 360 s + 60 s retake | 7,000 | Build last |
| P11 | Pet Narrator (video in) | 6 × 30 s | 3,000 | Build after P0 video test |
| P12 | Pirate Voicemail | 12 × 10 s | 2,000 | Build |
| | Subtotal | | 55,083 | |
| | Dev retries (+20%) | | 11,017 | |
| | Total plan | | 66,100 | |
| | Reserve (of 90,000) | | 23,900 | 26.6% |

Do not build: Seed Roulette (inside P2), Voice-Settings Mixer (inside P1), Me-as-Soprano (inside P2 bass part), Accent Radio Ad (same as P4), live Discord voice changer (docs: v2 is for finished audio; real time → ElevenAgents).

## Unverified — settle in P0
1. Billing is prorated by the second? Send 10 s; read `GET /v1/user/subscription` `character_count` before and after. Expect +167.
2. `remove_background_noise` adds a charge? Same 10 s with the flag. Compare delta.
3. `cadence_strength` longer output changes the bill? Same 10 s, cadence 1.0. Compare delta.
4. Failed 4xx requests cost credits? Send `pitch_shift_semitones` in speech mode. Expect delta 0.
5. API accepts video containers? Send a 5 s MP4. (MP4/MOV list is from the ElevenCreative page only.)
6. How the API triggers speak-to-sing? Send a spoken take with `voice_changer_mode=singing`.
7. `wav_48000` allowed on this plan? Reference gates 44.1 kHz WAV/PCM at Pro. Read `tier` from the same subscription call. Fallback: `opus_48000_64`.
8. The six v2 fields are on the capabilities page, not in the API reference page. Send them as raw multipart form fields; do not trust the SDK to know them.
