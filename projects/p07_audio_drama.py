"""P7 - Cast-of-One Audio Drama. Nathaniel performs all 6 characters; each line goes to that character's voice
with its own controls (accent, cadence, melody, voice_settings). Then the lines are joined into one scene."""
from vc import *

D = ROOT / "outputs" / "p07_audio_drama"
CAST = {  # character: (voice_id, extra fields)
    "narrator": (GEORGE, {}),
    "innkeeper": ("vFLqXa8bgbofGarf6fZh", {"voice_settings": {"stability": 0.3, "style": 0.6}}),  # Grandma Muffins Oxley
    "knight": (HARRY, {"voice_settings": {"stability": 0.8}}),
    "sage": ("0dPqNXnhg2bmxQv1WKDp", {"cadence_strength": 1.0, "melody_strength": 1.0}),       # Grandpa Storyteller Oxley
    "blacksmith": (BRIAN, {"target_accent": "scottish", "accent_strength": 1.0}),
    "child": (JESSICA, {"accent_strength": 0.0}),
}


def main():
    lines = sorted((ROOT / "inputs" / "drama").glob("*.mp3"))
    outs = []
    for src in lines:
        who = src.stem.split("_", 1)[1]
        v, kw = CAST[who]
        out = D / src.name
        convert(v, src, out, **kw)
        outs.append(out)
    ctrl = D / "control" / "03_sage_cadence0.mp3"  # same line, same voice, cadence 0: isolates the cadence effect
    convert(CAST["sage"][0], ROOT / "inputs" / "drama" / "03_sage.mp3", ctrl, cadence_strength=0.0, melody_strength=1.0)
    scene = D / "scene.mp3"
    if not scene.exists():
        ins = [x for o in outs for x in ("-i", o)]
        pads = "".join(f"[{i}:a]apad=pad_dur=0.45[a{i}];" for i in range(len(outs)))
        ff(*ins, "-filter_complex", pads + "".join(f"[a{i}]" for i in range(len(outs))) +
           f"concat=n={len(outs)}:v=0:a=1", "-ac", "1", scene)

    f0 = {o.stem: f0_median(load(o)) for o in outs}
    sage_in, sage_c0, sage_c1 = duration(ROOT / "inputs" / "drama" / "03_sage.mp3"), duration(ctrl), duration(D / "03_sage.mp3")
    checks = [("all 10 lines converted", len(outs) == 10 and all(o.exists() for o in outs), f"{len(outs)} lines"),
              ("child voice sits higher than the blacksmith", f0["05_child"] > f0["04_blacksmith"] * 1.3,
               f"child {f0['05_child']:.0f} Hz, blacksmith {f0['04_blacksmith']:.0f} Hz"),
              ("sage: cadence 1 changes the line length against cadence 0", abs(sage_c1 - sage_c0) > 0.3,
               f"Nathaniel's [slowly] take {sage_in:.2f}s; cadence 0 -> {sage_c0:.2f}s; cadence 1 -> {sage_c1:.2f}s"),
              ("scene assembled", scene.exists(), f"{duration(scene):.2f}s")]
    report("p07_audio_drama", checks)


if __name__ == "__main__":
    main()
