"""Run every project in order and print one summary. Outputs that exist are not requested again (0 credits)."""
import importlib, io, contextlib
from vc import *

ORDER = ["p00_probe", "p01_dial_board", "p02_quartet", "p03_speak_to_sing", "p04_accent_atlas", "p05_noisy_rescue",
         "p06_walkie", "p06_walkie_test", "p07_audio_drama", "p08_monsters", "p09_v1_vs_v2", "p10_audiobook",
         "p11_pet_video", "p12_voicemail"]

if __name__ == "__main__":
    import make_inputs
    make_inputs.main()
    for name in ORDER:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            importlib.import_module(f"projects.{name}").main() if name != "p06_walkie" else importlib.import_module("projects.p06_walkie").bench()
        lines = [l for l in buf.getvalue().splitlines() if l.startswith(("PASS", "FAIL"))]
        print(f"{name}: {sum(l.startswith('PASS') for l in lines)} pass, {sum(l.startswith('FAIL') for l in lines)} fail")
        for l in lines:
            if l.startswith("FAIL"):
                print("   ", l[:200])
    rows = ledger()
    print(f"ledger: {len(rows)} requests, {sum(e['credits'] or 0 for e in rows)} credits recorded")
