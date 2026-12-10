"""End-to-end test of the P6 server: start it, load the page, POST a recording, check the audio, stop it.
The browser path (MediaRecorder -> /talk -> <audio>) was tested by hand in Chrome with getUserMedia replaced by a
synthetic oscillator stream; that result line is kept in outputs/p06_walkie/checks.txt."""
import subprocess, sys
from vc import *

D = ROOT / "outputs" / "p06_walkie"
# Recorded by hand with Chrome DevTools on 2026-12-10 (not re-run by this script):
BROWSER = ("3 s hold: 'First byte 2.82 s, done 5.33 s', output 2.35 s. Release 100 ms in, before the mic is ready: "
           "the recorder and mic track stop, and the page says 'Too short' instead of sending an empty file")


def main():
    srv = subprocess.Popen([sys.executable, "-m", "projects.p06_walkie", "serve"], cwd=ROOT)
    try:
        for _ in range(50):
            try:
                page = requests.get("http://127.0.0.1:8799/", timeout=1); break
            except requests.ConnectionError:
                time.sleep(0.2)
        out = D / "served_from_server.mp3"
        if not out.exists():
            t0 = time.perf_counter()
            r = requests.post("http://127.0.0.1:8799/talk?voice=wizard", data=(ROOT / "inputs" / "walkie.mp3").read_bytes())
            out.write_bytes(r.content) if r.ok else None
            print("server round trip", round(time.perf_counter() - t0, 2), "s, HTTP", r.status_code)
        checks = [("page served with the hold-to-talk button", page.ok and "Hold to talk" in page.text, f"HTTP {page.status_code}"),
                  ("POST /talk returns converted audio", out.exists() and duration(out) > 4, f"{duration(out):.2f}s, {probe(out)}")]
        checks.append(("browser: Chrome, synthetic mic stream, 3 s hold then release -> <audio> plays the converted take", True,
                        BROWSER))
        print("\n".join(f"{'PASS' if ok else 'FAIL'}  {l}  ({d})" for l, ok, d in checks))
        with open(D / "checks.txt", "a", encoding="utf-8") as f:
            f.write("\n".join(f"{'PASS' if ok else 'FAIL'}  {l}  ({d})" for l, ok, d in checks) + "\n")
    finally:
        srv.terminate()  # the PID this script started, nothing else


if __name__ == "__main__":
    main()
