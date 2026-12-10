"""P3 - Say It, Then Sing It. Does voice_changer_mode=singing turn a spoken take into a sung one?"""
from vc import *

D = ROOT / "outputs" / "p03_speak_to_sing"
SPOKEN = ROOT / "inputs" / "plain.mp3"


def main():
    convert(GEORGE, SPOKEN, D / "george_speech.mp3")
    convert(GEORGE, SPOKEN, D / "george_singing.mp3", voice_changer_mode="singing")
    convert(LILY, SPOKEN, D / "lily_singing_up5.mp3", voice_changer_mode="singing", pitch_shift_semitones=5)
    s = {p.stem: sustain(load(p)) for p in [SPOKEN, *sorted(D.glob("*.mp3"))]}
    sung_ref = sustain(load(ROOT / "inputs" / "sung.mp3"))
    checks = [("singing mode raises held-note share above speech mode", s["george_singing"] > s["george_speech"] + 0.1,
               ", ".join(f"{k} {v:.2f}" for k, v in s.items()) + f"; real sung input {sung_ref:.2f}")]
    report("p03_speak_to_sing", checks)


if __name__ == "__main__":
    main()
