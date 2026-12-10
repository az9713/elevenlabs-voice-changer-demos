"""P9 - v1 vs v2 Blind Test. The same 5 takes (3 spoken, 2 sung) through eleven_multilingual_sts_v2 and eleven_voice_changer_v2.
The blind A/B page is docs/blind-test.html."""
from vc import *

D = ROOT / "outputs" / "p09_v1_vs_v2"
IN = ROOT / "inputs"


def main():
    for name, a, b in [("sung_a", 0, 10), ("sung_b", 10, 20)]:
        if not (IN / f"{name}.mp3").exists():
            ff("-i", IN / "sung.mp3", "-ss", a, "-to", b, IN / f"{name}.mp3")
    takes = {"bard": False, "plain": False, "rushed": False, "sung_a": True, "sung_b": True}
    for t, sung in takes.items():
        convert(GEORGE, IN / f"{t}.mp3", D / f"{t}_v1.mp3", model_id=V1)
        convert(GEORGE, IN / f"{t}.mp3", D / f"{t}_v2.mp3", **({"voice_changer_mode": "singing"} if sung else {}))
    checks = [("10 takes returned audio", len(list(D.glob("*.mp3"))) == 10, f"{len(list(D.glob('*.mp3')))} files")]
    for t in ["sung_a", "sung_b"]:
        i1, i2 = interval(IN / f"{t}.mp3", D / f"{t}_v1.mp3"), interval(IN / f"{t}.mp3", D / f"{t}_v2.mp3")
        s0, s1, s2 = (sustain(load(p)) for p in [IN / f"{t}.mp3", D / f"{t}_v1.mp3", D / f"{t}_v2.mp3"])
        checks.append((f"{t}: v2 singing keeps the sung key (within 1 semitone)", abs(i2) < 1, f"v1 {i1:+.2f} st, v2 {i2:+.2f} st"))
        checks.append((f"{t}: v2 holds the notes at least as well as v1", s2 >= s1,
                       f"held-note share: input {s0:.2f}, v1 {s1:.2f}, v2 {s2:.2f}"))
    checks.append(("which model sounds closer to George", None, "needs ears: docs/blind-test.html"))
    report("p09_v1_vs_v2", checks)


if __name__ == "__main__":
    main()
