"""P2 - One-Man Barbershop Quartet. One sung take -> 4 voices at 0, +4, +7, -12 semitones -> one chord.
Singing mode, pitch_shift_semitones, seed, remove_background_noise, and Nathaniel as the bass."""
from vc import *

D = ROOT / "outputs" / "p02_quartet"
SUNG = ROOT / "inputs" / "sung.mp3"
PARTS = [("lead_george", GEORGE, 0), ("third_lily", LILY, 4), ("fifth_jessica", JESSICA, 7), ("bass_nathaniel", SOURCE, -12)]
SING = dict(voice_changer_mode="singing", remove_background_noise=True)


def semis(a, b):
    return interval(a, b)


def main():
    for name, v, st in PARTS:
        convert(v, SUNG, D / f"{name}.mp3", pitch_shift_semitones=st, seed=1, **SING)
    convert(GEORGE, SUNG, D / "lead_george_seed1_again.mp3", pitch_shift_semitones=0, seed=1, **SING)
    convert(GEORGE, SUNG, D / "lead_george_seed2.mp3", pitch_shift_semitones=0, seed=2, **SING)
    mix = D / "quartet.mp3"
    if not mix.exists():
        ins = [x for name, _, _ in PARTS for x in ("-i", D / f"{name}.mp3")]
        ff(*ins, "-filter_complex", "amix=inputs=4:normalize=0,volume=0.5", mix)

    lead = D / "lead_george.mp3"
    checks = [("lead keeps the sung key (singing mode, shift 0)", abs(semis(SUNG, lead)) < 1.0,
               f"input {f0_median(load(SUNG)):.0f} Hz, lead {f0_median(load(lead)):.0f} Hz, {semis(SUNG, lead):+.2f} st")]
    for name, _, st in PARTS[1:]:
        got = semis(lead, D / f"{name}.mp3")
        checks.append((f"{name} sits {st:+d} semitones from the lead", abs(got - st) < 1.0, f"measured {got:+.2f} st"))
    same = spec_corr(lead, D / "lead_george_seed1_again.mp3")
    diff = spec_corr(lead, D / "lead_george_seed2.mp3")
    checks.append(("seed 1 twice vs seed 1 and seed 2 (informational: docs promise best effort only)", None,
                   f"spectrogram correlation same-seed {same:.3f}, different-seed {diff:.3f}"))
    checks.append(("quartet mix built", mix.exists(), f"{duration(mix):.2f}s"))
    report("p02_quartet", checks)


if __name__ == "__main__":
    main()
