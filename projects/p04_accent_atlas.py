"""P4 - Accent Atlas. Nathaniel speaks one line in all 8 target_accent values, plus an accent_strength sweep."""
from vc import *

D = ROOT / "outputs" / "p04_accent_atlas"
SRC = ROOT / "inputs" / "plain.mp3"
ACCENTS = ["american", "british", "australian", "canadian", "indian", "nigerian", "scottish", "south_african"]


def ltas(p):
    """Long-term average log spectrum: a length-independent fingerprint of how a take sounds."""
    x = load(p)
    fr = np.lib.stride_tricks.sliding_window_view(x, 512)[::256] * np.hanning(512)
    return np.log(np.mean(np.abs(np.fft.rfft(fr)) ** 2, axis=0) + 1e-9)


def main():
    for a in ACCENTS:
        convert(SOURCE, SRC, D / f"{a}.mp3", target_accent=a, accent_strength=1.0)
    for s in [0.0, 0.25, 0.5, 0.75]:
        convert(SOURCE, SRC, D / f"scottish_{s}.mp3", target_accent="scottish", accent_strength=s)
    convert(GEORGE, SRC, D / "george_own_accent.mp3", accent_strength=1.0)
    convert(SOURCE, SRC, D / "baseline" / "scottish_0.0_repeat.mp3", target_accent="scottish", accent_strength=0.0)  # no target_accent -> the voice's own (British)

    base = ltas(D / "scottish_0.0.mp3")
    dist = {s: float(np.mean(np.abs(ltas(D / (f"scottish_{s}.mp3" if s < 1 else "scottish.mp3")) - base)))
            for s in [0.0, 0.25, 0.5, 0.75, 1.0]}
    noise = float(np.mean(np.abs(ltas(D / "baseline" / "scottish_0.0_repeat.mp3") - base)))
    files = list(D.glob("*.mp3"))
    checks = [("13 accent takes returned audio", len(files) == 13, f"{len(files)} files"),
              ("accent_strength 1 moves the sound further from strength 0 than a repeat call does (x2)", dist[1.0] > 2 * noise,
               "spectral distance from strength 0: " + ", ".join(f"{k}={v:.3f}" for k, v in dist.items())
               + f"; identical repeat {noise:.3f}"),
              ("which accent it sounds like", None, "not measurable here: needs a listener")]
    report("p04_accent_atlas", checks)


if __name__ == "__main__":
    main()
