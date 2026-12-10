"""P5 - Noisy Kitchen Rescue. Three noisy takes, each converted with remove_background_noise off and on.
Each input has 1 s of noise before the speech, so the noise floor can be measured there."""
from vc import *

D = ROOT / "outputs" / "p05_noisy_rescue"


def floor_db(p):
    return rms_db(load(p)[int(0.1 * 16000):int(0.9 * 16000)])  # 0.1-0.9 s: noise only, no speech


def main():
    ref = D / "quiet_reference.mp3"
    convert(JESSICA, ROOT / "inputs" / "kitchen_quiet.mp3", ref)
    convert(JESSICA, ROOT / "inputs" / "kitchen_cafe.mp3", D / "baseline" / "cafe_raw_repeat.mp3")
    convert(JESSICA, ROOT / "inputs" / "kitchen_cafe.mp3", D / "cafe_raw.mp3")  # the loop below reuses this file
    jitter = abs(spec_corr(ref, D / "cafe_raw.mp3") - spec_corr(ref, D / "baseline" / "cafe_raw_repeat.mp3"))
    checks = [("run-to-run jitter of this measure (cafe, flag off, called twice)", None, f"{jitter:.3f}")]
    for bed in ["cafe", "car", "blender"]:
        src = ROOT / "inputs" / f"kitchen_{bed}.mp3"
        convert(JESSICA, src, D / f"{bed}_raw.mp3")
        convert(JESSICA, src, D / f"{bed}_clean.mp3", remove_background_noise=True)
        i, r, c = floor_db(src), floor_db(D / f"{bed}_raw.mp3"), floor_db(D / f"{bed}_clean.mp3")
        so, sn = spec_corr(ref, D / f"{bed}_raw.mp3"), spec_corr(ref, D / f"{bed}_clean.mp3")
        checks.append((f"{bed}: flag on is closer to the no-noise reference by more than the run-to-run jitter", sn - so > jitter,
                       f"spectrogram correlation with reference: off {so:.3f}, on {sn:.3f}"))
        checks.append((f"{bed}: noise-only lead-in level (informational)", None,
                       f"input {i:.1f} dB, flag off {r:.1f} dB, flag on {c:.1f} dB"))
    report("p05_noisy_rescue", checks)


if __name__ == "__main__":
    main()
