"""P1 - Bard Dial Board. The transcript demo as a grid: melody_strength x cadence_strength, plus voice_settings."""
from vc import *

D = ROOT / "outputs" / "p01_dial_board"
BARD, RUSHED = ROOT / "inputs" / "bard.mp3", ROOT / "inputs" / "rushed.mp3"
DREW = "wgHvco1wiREKN0BdyVx5"  # library voice: deep, slow guided-meditation pace
LEVELS = [0.0, 0.5, 1.0]
SETTINGS = {"stab02": {"stability": 0.2}, "stab09": {"stability": 0.9},
            "style08": {"style": 0.8}, "noboost": {"use_speaker_boost": False}}


def main():
    for m in LEVELS:
        for c in LEVELS:
            convert(BILL, BARD, D / f"wizard_m{m}_c{c}.mp3", melody_strength=m, cadence_strength=c)
    for name, vs in SETTINGS.items():
        convert(GEORGE, BARD, D / f"george_{name}.mp3", voice_settings=vs)
    for v, name in [(CALLUM, "trickster"), (HARRY, "warrior")]:
        convert(v, BARD, D / f"{name}.mp3")
    for c in [0.0, 1.0]:
        convert(DREW, RUSHED, D / f"rushed_to_slow_c{c}.mp3", cadence_strength=c)

    dur = {p.stem: duration(p) for p in D.glob("*.mp3")}
    sd = {m: float(np.nanstd(12 * np.log2(f0_track(load(D / f"wizard_m{m}_c0.0.mp3"))))) for m in LEVELS}
    checks = [(f"all {len(LEVELS)**2 + len(SETTINGS) + 4} conversions returned audio", len(dur) == 17, f"{len(dur)} files")]
    for m in LEVELS:
        a, b = dur[f"wizard_m{m}_c0.0"], dur[f"wizard_m{m}_c1.0"]
        checks.append((f"melody {m}: cadence 0 keeps the input length", abs(a - duration(BARD)) < 0.3,
                       f"in {duration(BARD):.2f}s, out {a:.2f}s; cadence 1 -> {b:.2f}s"))
    a, b = dur["rushed_to_slow_c0.0"], dur["rushed_to_slow_c1.0"]
    checks.append(("cadence 1 slows a rushed take toward a slow voice", b > a + 0.3,
                   f"rushed take {duration(RUSHED):.2f}s: cadence 0 -> {a:.2f}s, cadence 1 -> {b:.2f}s ({(b / a - 1) * 100:+.0f}%)"))
    checks.append(("melody level vs pitch spread (no run-to-run baseline for this measure)", None,
                   "pitch spread (SD, semitones): " + ", ".join(f"m{m}={sd[m]:.2f}" for m in LEVELS)
                   + f"; input {np.nanstd(12 * np.log2(f0_track(load(BARD)))):.2f}. Whose melody it sounds like needs ears"))
    report("p01_dial_board", checks)


if __name__ == "__main__":
    main()
