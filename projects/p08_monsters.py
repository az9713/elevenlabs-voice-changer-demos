"""P8 - Design-a-Monster. Voice Design makes 3 voices from text descriptions; Nathaniel's monster line becomes each one.
Creates 3 voices in the account (they use 3 of the 30 voice slots)."""
import base64
import vc
from vc import *

D = ROOT / "outputs" / "p08_monsters"
MONSTERS = {
    "tree_spirit": "An ancient tree spirit, very old and very slow, deep creaking wooden voice, gentle but enormous, speaks like wind through a forest.",
    "goblin_merchant": "A small, fast-talking goblin merchant, high nasal raspy voice, greedy and cheerful, always about to make you a deal.",
    "sea_witch": "A sea witch from the deep ocean, smoky low female voice, amused and dangerous, every word sounds like a secret.",
}
IDS = D / "voice_ids.json"


def design(name, desc):
    ids = json.loads(IDS.read_text()) if IDS.exists() else {}
    if name in ids:
        return ids[name]

    def req():
        t0 = time.perf_counter()
        r = requests.post(f"{API}/v1/text-to-voice/design", headers=H(), timeout=300,
                          json={"voice_description": desc, "model_id": "eleven_multilingual_ttv_v2", "auto_generate_text": True})
        return r, time.perf_counter() - t0, r.content
    preview = D / "design" / f"{name}.json"
    vc._paid("voice-design", preview, req, {"description": desc})
    p = json.loads(preview.read_text())["previews"][0]
    (D / "design" / f"{name}_preview.mp3").write_bytes(base64.b64decode(p["audio_base_64"]))
    r = requests.post(f"{API}/v1/text-to-voice", headers=H(), timeout=120,
                      json={"voice_name": f"Demo monster - {name}", "voice_description": desc,
                            "generated_voice_id": p["generated_voice_id"]})
    r.raise_for_status()
    ids[name] = r.json()["voice_id"]
    IDS.write_text(json.dumps(ids, indent=1))
    return ids[name]


def main():
    for name, desc in MONSTERS.items():
        convert(design(name, desc), ROOT / "inputs" / "monster.mp3", D / f"{name}.mp3")
    ids = json.loads(IDS.read_text())
    f0 = {n: f0_median(load(D / f"{n}.mp3")) for n in MONSTERS}
    pv = {n: f0_median(load(D / "design" / f"{n}_preview.mp3")) for n in MONSTERS}
    src = f0_median(load(ROOT / "inputs" / "monster.mp3"))
    checks = [("3 voices designed and saved to the account", len(ids) == 3, ", ".join(f"{k}={v}" for k, v in ids.items())),
              ("3 monster takes returned audio", all((D / f"{n}.mp3").exists() for n in MONSTERS), "3 files"),
              ("speech mode moves Nathaniel's pitch into each designed voice's register (within 2 semitones of its preview)",
               all(abs(12 * np.log2(f0[n] / pv[n])) < 2 for n in MONSTERS),
               f"Nathaniel {src:.0f} Hz; " + ", ".join(f"{n} preview {pv[n]:.0f} -> take {f0[n]:.0f} Hz" for n in MONSTERS))]
    report("p08_monsters", checks)


if __name__ == "__main__":
    main()
