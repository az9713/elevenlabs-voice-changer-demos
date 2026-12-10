"""P11 - Pet Narrator. Send an MP4 straight to the API, then put the new voice back on the picture."""
from vc import *

D = ROOT / "outputs" / "p11_pet_video"


def main():
    src = ROOT / "inputs" / "pet.mp4"
    out = D / "pet_voice.mp3"
    convert(CALLUM, src, out)
    vid = D / "pet_revoiced.mp4"
    if out.exists() and not vid.exists():
        ff("-i", src, "-i", out, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", vid)
    e = ledger("outputs/p11_pet_video")[-1]
    checks = [("API accepts an MP4 container as input", e["status"] == 200, f"HTTP {e['status']} {e.get('error', '')[:160]}"),
              ("voice track as long as the video (within 0.3 s)", out.exists() and abs(duration(out) - duration(src)) < 0.3,
               f"video {duration(src):.2f}s, voice {duration(out):.2f}s" if out.exists() else "no output"),
              ("re-voiced MP4 written", vid.exists(), str(vid.name))]
    report("p11_pet_video", checks)


if __name__ == "__main__":
    main()
