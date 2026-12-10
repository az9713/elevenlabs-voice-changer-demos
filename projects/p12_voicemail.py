"""P12 - Pirate Voicemail. Phone prompts rendered straight to telephony formats: ulaw_8000 (Twilio) and alaw_8000."""
from vc import *

D = ROOT / "outputs" / "p12_voicemail"
IN = ROOT / "inputs" / "voicemail"


def main():
    checks = []
    for src in sorted(IN.glob("*.mp3")):
        raw = D / f"{src.stem}.ulaw"
        convert(HARRY, src, raw, output_format="ulaw_8000")
        wav = D / f"{src.stem}_ulaw.wav"  # a playable copy for the docs page
        if not wav.exists():
            ff("-f", "mulaw", "-ar", "8000", "-ac", "1", "-i", raw, wav)
        d = duration(raw, "mulaw")
        checks.append((f"{src.stem}: raw u-law at 8 kHz, same length as the prompt", abs(d - duration(src)) < 0.3,
                       f"{raw.stat().st_size} bytes = {d:.2f}s at 8000 samples/s, prompt {duration(src):.2f}s"))
    alaw = D / "greeting.alaw"
    convert(HARRY, IN / "greeting.mp3", alaw, output_format="alaw_8000")
    if not (D / "greeting_alaw.wav").exists():
        ff("-f", "alaw", "-ar", "8000", "-ac", "1", "-i", alaw, D / "greeting_alaw.wav")
    checks.append(("greeting: raw A-law at 8 kHz", abs(duration(alaw, "alaw") - duration(IN / "greeting.mp3")) < 0.3,
                   f"{alaw.stat().st_size} bytes"))
    report("p12_voicemail", checks)


if __name__ == "__main__":
    main()
