"""Shared helpers for the Voice Changer v2 demos.

One file on purpose: API calls, a credit ledger, ffmpeg and audio measurement.
Every paid call is skipped when its output file already exists, so re-runs cost 0 credits.
"""
import json, os, shutil, subprocess, sys, time, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import requests

ROOT = Path(__file__).resolve().parent
API = "https://api.elevenlabs.io"
LEDGER = ROOT / "ledger.jsonl"

# Voices (from GET /v2/voices on this account)
GEORGE = "JBFqnCBsd6RMkjVDRZzb"       # premade, warm British storyteller
BILL = "pqHfZKP75CvOlQylNhV4"         # premade, wise mature (the wizard)
CALLUM = "N2lVS1w4EtoT3dr4eOWO"       # premade, husky trickster
LILY = "pFZP5JQG7iQjIQuC4Bku"         # premade, velvety actress
HARRY = "SOYHLrjzK2X1ezoPC6cr"        # premade, fierce warrior
JESSICA = "cgSgspJ2msm6clMCkdW9"      # premade, playful bright
BRIAN = "nPczCjzI2devNBz1zQrb"        # premade, deep resonant
ALICE = "Xb7hH8MSUJpSbSDYk0k2"        # premade, clear British educator
V2 = "eleven_voice_changer_v2"
V1 = "eleven_multilingual_sts_v2"


def env(name):
    """Read a setting from the environment, else from .env (name case-insensitive)."""
    if os.environ.get(name):
        return os.environ[name]
    f = ROOT / ".env"
    for line in (f.read_text().splitlines() if f.exists() else []):
        if "=" in line and line.split("=", 1)[0].strip().upper() == name:
            return line.split("=", 1)[1].strip().strip('"')


def key():
    return env("ELEVENLABS_API_KEY") or sys.exit("No ELEVENLABS_API_KEY in environment or .env")


# The voice that performs every source take. Set SOURCE_VOICE_ID to use another one.
SOURCE = env("SOURCE_VOICE_ID") or "7S3KNdLDL7aRgBVRQb1z"  # Nathaniel (voice library)


def H():
    return {"xi-api-key": key()}


def credits_used():
    r = requests.get(f"{API}/v1/user/subscription", headers=H(), timeout=30)
    r.raise_for_status()
    return r.json()["character_count"]


def _log(entry):
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def _paid(kind, out, do_request, meta):
    """Run one paid request, write `out`, log it. Skip if `out` exists (re-runs cost 0).
    Credits come later from /v1/history by request id (see fill_costs): the subscription
    counter lags 30-60 s, the history item records the exact charge."""
    out = Path(out)
    err = out.with_name(out.name + ".error.json")  # a refused call is recorded too, so re-runs skip it
    if out.exists() or err.exists():
        return {"skipped": True, "out": str(out)}
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    r, ttfb, body = do_request()
    total = time.perf_counter() - t0
    ok = r.status_code == 200
    out.write_bytes(body) if ok else err.write_bytes(body)
    entry = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "out": str(out.relative_to(ROOT)).replace("\\", "/"),
             "status": r.status_code, "request_id": r.headers.get("request-id"), "credits": None if ok else 0,
             "ttfb_s": round(ttfb, 3), "total_s": round(total, 3), **meta}
    if not ok:
        entry["error"] = body.decode("utf-8", "replace")[:500]
    _log(entry)
    print(json.dumps(entry))
    return entry


def fill_costs():
    """Write the exact credit charge of each ledger entry, matched by request id in /v1/history."""
    rows = [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines()] if LEDGER.exists() else []
    todo = {e["request_id"] for e in rows if e.get("credits") is None and e.get("request_id")}
    cost, after = {}, None
    while todo - cost.keys():
        q = {"page_size": 100, **({"start_after_history_item_id": after} if after else {})}
        page = requests.get(f"{API}/v1/history", headers=H(), params=q, timeout=60).json()
        for h in page["history"]:
            cost[h["request_id"]] = h["character_count_change_to"] - h["character_count_change_from"]
        if not page.get("has_more"):
            break
        after = page["last_history_item_id"]
    for e in rows:
        if e.get("credits") is None and e.get("request_id") in cost:
            e["credits"] = cost[e["request_id"]]
    LEDGER.write_text("".join(json.dumps(e) + "\n" for e in rows), encoding="utf-8")
    return rows


def ledger(prefix=""):
    """Ledger rows whose output path starts with `prefix`, costs filled in.
    Only the latest row per output file: the cost of the files that exist now (ledger.jsonl keeps every call)."""
    return list({e["out"]: e for e in fill_costs() if e["out"].startswith(prefix)}.values())


def convert(voice_id, audio, out, model_id=V2, output_format="mp3_44100_128", stream=False,
            file_format=None, voice_settings=None, **fields):
    """POST /v1/voice-changer/{voice_id}[/stream]. Extra v2 fields go in as plain form fields."""
    form = {"model_id": model_id}
    if file_format:
        form["file_format"] = file_format
    if voice_settings:
        form["voice_settings"] = json.dumps(voice_settings)
    for k, v in fields.items():
        if v is not None:
            form[k] = str(v).lower() if isinstance(v, bool) else str(v)
    url = f"{API}/v1/voice-changer/{voice_id}" + ("/stream" if stream else "")

    def req():
        with open(audio, "rb") as f:
            t0 = time.perf_counter()
            r = requests.post(url, headers=H(), params={"output_format": output_format},
                              data=form, files={"audio": (Path(audio).name, f)}, stream=True, timeout=600)
            chunks, ttfb = [], None
            for c in r.iter_content(4096):
                if ttfb is None:
                    ttfb = time.perf_counter() - t0
                chunks.append(c)
            return r, ttfb or 0.0, b"".join(chunks)

    meta = {"voice_id": voice_id, "audio": str(Path(audio).relative_to(ROOT)) if Path(audio).is_absolute() else str(audio),
            "in_s": round(duration(audio), 2), "output_format": output_format, "stream": stream, **form}
    return _paid("voice-changer", out, req, meta)


def tts(text, voice_id, out, model_id="eleven_v3", output_format="mp3_44100_128", **extra):
    """Text to speech, used only to synthesize the source performances."""
    def req():
        t0 = time.perf_counter()
        r = requests.post(f"{API}/v1/text-to-speech/{voice_id}", headers=H(),
                          params={"output_format": output_format},
                          json={"text": text, "model_id": model_id, **extra}, timeout=600)
        return r, time.perf_counter() - t0, r.content
    return _paid("tts", out, req, {"voice_id": voice_id, "model_id": model_id, "chars": len(text)})


# ---------- ffmpeg + measurement ----------
def ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg  # pip install imageio-ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    return exe


def ff(*args):
    p = subprocess.run([ffmpeg(), "-hide_banner", "-y", *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return p.stderr


def probe(path):
    """Codec, sample rate and channels of the first audio stream, read from ffmpeg's banner."""
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    line = next((l for l in err.splitlines() if "Audio:" in l), "")
    import re
    m = re.search(r"Audio: (\w+).*?(\d+) Hz, (\w+)", line)
    return {"codec": m.group(1), "rate": int(m.group(2)), "layout": m.group(3)} if m else {"raw": line}


def load(path, sr=16000, fmt=None):
    """Decode any audio to mono float32 at `sr`. fmt='mulaw' reads raw 8 kHz u-law."""
    if str(path).endswith(".pcm"):
        fmt = "s16le_16k"
    pre = {"mulaw": ["-f", "mulaw", "-ar", "8000", "-ac", "1"], "alaw": ["-f", "alaw", "-ar", "8000", "-ac", "1"],
           "s16le_16k": ["-f", "s16le", "-ar", "16000", "-ac", "1"]}.get(fmt, [])
    p = subprocess.run([ffmpeg(), "-hide_banner", "-v", "error", *pre, "-i", str(path), "-ac", "1", "-ar", str(sr),
                        "-f", "f32le", "-"], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode()[-800:])
    return np.frombuffer(p.stdout, dtype=np.float32)


def duration(path, fmt=None):
    return len(load(path, 16000, fmt)) / 16000


def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9))


def f0_median(x, sr=16000, fmin=60, fmax=1000):
    """Median pitch (Hz) of voiced 40 ms frames, by normalised autocorrelation.
    ponytail: plain autocorrelation; swap for pYIN (librosa) if octave errors show up."""
    t = f0_track(x, sr, fmin, fmax)
    v = t[~np.isnan(t)]
    return float(np.median(v)) if len(v) else float("nan")


def sustain(x, sr=16000):
    """Share of voiced time spent on held notes: 100 ms runs whose pitch stays within 0.5 semitone.
    Speech glides (low share), singing holds notes (high share). A heuristic, not a classifier."""
    t = f0_track(x, sr)
    st = 12 * np.log2(t / 100)
    held = voiced = 0
    for i in range(len(st) - 10):
        w = st[i:i + 10]
        if np.isnan(w).any():
            continue
        voiced += 1
        held += (w.max() - w.min()) < 0.5
    return held / voiced if voiced else 0.0


def f0_track(x, sr=16000, fmin=60, fmax=800):
    """Pitch per 10 ms hop (Hz, NaN when unvoiced)."""
    n, hop = int(0.04 * sr), int(0.01 * sr)
    lo, hi = int(sr / fmax), int(sr / fmin)
    thr = 10 ** ((rms_db(x) - 20) / 20)
    out = []
    for i in range(0, len(x) - n, hop):
        fr = x[i:i + n] - np.mean(x[i:i + n])
        if np.sqrt(np.mean(fr ** 2)) < thr:
            out.append(np.nan)
            continue
        ac = np.correlate(fr, fr, "full")[n - 1:]
        ac = ac / (ac[0] + 1e-9)
        lag = lo + int(np.argmax(ac[lo:hi]))
        out.append(sr / lag if ac[lag] > 0.6 and lo + 1 < lag < hi - 1 else np.nan)  # edge peak = unvoiced/fricative
    t = np.array(out)
    # 5-frame median smooth removes single-frame octave jumps
    pad = np.pad(t, 2, constant_values=np.nan)
    sm = np.array([np.nanmedian(pad[i:i + 5]) if np.sum(~np.isnan(pad[i:i + 5])) >= 3 else np.nan for i in range(len(t))])
    return sm


def interval(a, b):
    """Median frame-by-frame pitch interval b - a in semitones (frames voiced in both files)."""
    ta, tb = f0_track(load(a)), f0_track(load(b))
    n = min(len(ta), len(tb))
    d = 12 * np.log2(tb[:n] / ta[:n])
    return float(np.nanmedian(d))


def spec_corr(a, b, sr=16000):
    """Correlation of two log-magnitude spectrograms (25 ms frames). Ignores phase, unlike a waveform compare."""
    def S(x):
        n = 400
        fr = np.lib.stride_tricks.sliding_window_view(x, n)[::160] * np.hanning(n)
        return np.log(np.abs(np.fft.rfft(fr)) + 1e-6)
    A, B = S(load(a, sr)), S(load(b, sr))
    m = min(len(A), len(B))
    return float(np.corrcoef(A[:m].ravel(), B[:m].ravel())[0, 1])


def report(name, checks):
    """Print PASS/FAIL/INFO lines and write them next to the outputs. checks: list of (label, ok, detail).
    ok=None marks a measurement with no pass criterion (INFO)."""
    lines = [f"{'INFO' if ok is None else 'PASS' if ok else 'FAIL'}  {label}  ({detail})" for label, ok, detail in checks]
    print("\n".join(lines))
    d = ROOT / "outputs" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return all(ok is not False for _, ok, _ in checks)


if __name__ == "__main__":
    # self-check of the measurement code, no API calls
    sr = 16000
    t = np.arange(sr) / sr
    tone = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    assert abs(f0_median(tone) - 220) < 5, f0_median(tone)
    assert abs(rms_db(tone) - 20 * np.log10(0.3 / np.sqrt(2))) < 0.1
    print("vc.py self-check OK, ffmpeg =", ffmpeg())
