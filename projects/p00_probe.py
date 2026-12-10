"""P0 - Probe and guardrails. Settles the open billing and API questions before the showcases spend credits."""
from vc import *

IN = ROOT / "inputs"
D = ROOT / "outputs" / "p00_probe"
LINE = ("Gather round, travelers, and I will tell you how the dragon fell. "
        "It started, as these things always do, with a very small fire.")


def last(kind_out):
    """Ledger entry for an output path (so re-runs still report the measured numbers)."""
    return [e for e in ledger() if e["out"].endswith(kind_out)][-1]


def main():
    tts(LINE, SOURCE, IN / "probe_10s.mp3")
    src = IN / "probe_10s.mp3"
    secs = duration(src)

    # 1. billing granularity: one plain v2 call
    convert(GEORGE, src, D / "plain.mp3")
    convert(GEORGE, src, D / "plain_repeat.mp3")            # identical call: run-to-run baseline
    for name, seed in [("seed7_a", 7), ("seed7_b", 7), ("seed8", 8)]:
        convert(GEORGE, src, D / f"{name}.mp3", seed=seed)    # does seed reproduce a take?
    # 2. remove_background_noise surcharge?
    convert(GEORGE, src, D / "denoise.mp3", remove_background_noise=True)
    # 3. longer output from cadence -> longer bill?
    convert(BILL, src, D / "cadence1.mp3", cadence_strength=1.0)
    convert(BILL, src, D / "cadence0.mp3", cadence_strength=0.0)
    # 4. documented errors (also proves the server parses the v2 fields)
    convert(GEORGE, src, D / "err_pitch_in_speech.mp3", pitch_shift_semitones=12)
    convert(GEORGE, src, D / "err_melody_in_singing.mp3", voice_changer_mode="singing", melody_strength=0.5)
    convert(GEORGE, src, D / "err_v2field_on_v1.mp3", model_id=V1, accent_strength=0.5)
    # 5. 48 kHz WAV on this tier?
    convert(GEORGE, src, D / "wav48.wav", output_format="wav_48000")
    convert(GEORGE, src, D / "opus48.opus", output_format="opus_48000_64")

    e = {k: last(f"p00_probe/{k}") for k in ["plain.mp3", "denoise.mp3", "cadence1.mp3", "cadence0.mp3",
                                            "err_pitch_in_speech.mp3", "err_melody_in_singing.mp3",
                                            "err_v2field_on_v1.mp3", "wav48.wav", "opus48.opus"]}
    expect = secs / 60 * 1000  # documented 1,000 credits per minute
    c1, c0 = duration(D / "cadence1.mp3"), duration(D / "cadence0.mp3")
    checks = [
        ("billing is per second, not per started minute", e["plain.mp3"]["credits"] < 0.5 * 1000,
         f"{secs:.2f}s input -> {e['plain.mp3']['credits']} credits = {e['plain.mp3']['credits'] / secs * 60:.0f}/min; "
         f"the documented 1,000/min predicts {expect:.0f}"),
        ("remove_background_noise: credit delta vs plain", None,
         f"{e['denoise.mp3']['credits']} vs {e['plain.mp3']['credits']}"),
        ("cadence_strength=1 output length (informational; see P1)", None,
         f"{c0:.2f}s -> {c1:.2f}s"),
        ("cadence_strength=1: credit delta vs cadence 0", None,
         f"{e['cadence1.mp3']['credits']} vs {e['cadence0.mp3']['credits']}"),
    ]
    for k in ["err_pitch_in_speech.mp3", "err_melody_in_singing.mp3", "err_v2field_on_v1.mp3"]:
        x = e[k]
        checks.append((f"{k[:-4]} is rejected and costs 0", x["status"] >= 400 and x["credits"] == 0,
                       f"HTTP {x['status']}, {x['credits']} credits, {x.get('error', '')[:160]}"))
    w = e["wav48.wav"]
    checks.append(("wav_48000 on this tier (informational)", None,
                   f"HTTP {w['status']} " + (str(probe(D / 'wav48.wav')) if w["status"] == 200 else w.get("error", "")[:160])))
    checks.append(("opus_48000_64 decodes at 48 kHz", probe(D / "opus48.opus").get("rate") == 48000,
                   str(probe(D / "opus48.opus"))))
    checks.append(("default mp3 output is 44.1 kHz", probe(D / "plain.mp3").get("rate") == 44100,
                   str(probe(D / "plain.mp3"))))
    base = spec_corr(D / "plain.mp3", D / "plain_repeat.mp3")
    same, diff = spec_corr(D / "seed7_a.mp3", D / "seed7_b.mp3"), spec_corr(D / "seed7_a.mp3", D / "seed8.mp3")
    checks.append(("run-to-run baseline: two identical calls", None, f"spectrogram correlation {base:.3f}"))
    checks.append(("same seed reproduces the take (correlation > 0.99)", same > 0.99,
                   f"seed 7 twice {same:.3f}, seed 7 vs seed 8 {diff:.3f}, no seed twice {base:.3f}"))
    report("p00_probe", checks)


if __name__ == "__main__":
    main()
