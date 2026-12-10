"""P6 - Walkie-Talkie Monster Mic. Hold to talk in the browser, release, hear yourself as a monster.

  python -m projects.p06_walkie bench   # latency of 4 request shapes (5 calls)
  python -m projects.p06_walkie serve   # http://localhost:8799 (the API key stays on the server)

The server turns the browser recording into 16-bit 16 kHz mono PCM (file_format=pcm_s16le_16)
and relays the /stream response to the page chunk by chunk.
"""
import subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import vc
from vc import *

D = ROOT / "outputs" / "p06_walkie"
PCM, MP3 = ROOT / "inputs" / "walkie.pcm", ROOT / "inputs" / "walkie.mp3"
VOICES = {"warrior": HARRY, "trickster": CALLUM, "wizard": BILL, "bright": JESSICA}
PORT = int(os.environ.get("WALKIE_PORT", 8799))


def bench():
    if not MP3.exists():
        ff("-f", "s16le", "-ar", "16000", "-ac", "1", "-i", PCM, MP3)
    runs = [("convert_mp3in", MP3, dict()),
            ("stream_mp3in", MP3, dict(stream=True)),
            ("stream_pcmin", PCM, dict(stream=True, file_format="pcm_s16le_16")),
            ("stream_pcmin_opusout", PCM, dict(stream=True, file_format="pcm_s16le_16", output_format="opus_48000_64"))]
    for name, src, kw in runs:
        ext = ".opus" if "opus" in name else ".mp3"
        convert(HARRY, src, D / f"{name}{ext}", **kw)
    convert(HARRY, ROOT / "inputs" / "audiobook_ch2.mp3", D / "long" / "stream_45s.mp3", stream=True)
    lg = [e for e in ledger("outputs/p06_walkie/long")][-1]
    rows = {Path(e["out"]).stem: e for e in ledger("outputs/p06_walkie") if e["status"] == 200 and "ttfb_s" in e and "/long/" not in e["out"]}
    checks = [(f"{k}: latency", None, f"first byte {v['ttfb_s']:.2f}s, done {v['total_s']:.2f}s, {v['credits']} credits")
              for k, v in rows.items()]
    checks.insert(0, ("4 request shapes returned audio", len(rows) >= 4, f"{len(rows)} of 4"))
    checks.append(("pcm_s16le_16 input decodes to the same length as the mp3 input",
                   abs(duration(D / "stream_pcmin.mp3") - duration(D / "convert_mp3in.mp3")) < 0.2,
                   f"{duration(D / 'stream_pcmin.mp3'):.2f}s vs {duration(D / 'convert_mp3in.mp3'):.2f}s"))
    checks.append(("/stream on a 45 s input: first byte vs done", None,
                   f"first byte {lg['ttfb_s']:.2f}s, done {lg['total_s']:.2f}s, {lg['credits']} credits"))
    checks.append(("opus output is 48 kHz", probe(D / "stream_pcmin_opusout.opus").get("rate") == 48000,
                   str(probe(D / "stream_pcmin_opusout.opus"))))
    report("p06_walkie", checks)


PAGE = r"""<!doctype html><meta charset=utf-8><meta name=color-scheme content=dark><title>Walkie-Talkie Monster Mic</title>
<style>body{background:#0f172a;color:#e2e8f0;font:16px system-ui;display:grid;place-items:center;min-height:100vh;margin:0}
main{background:#1e293b;border:1px solid #334155;border-radius:16px;padding:32px;text-align:center;width:360px}
button{background:#fb923c;color:#0f172a;border:0;border-radius:50%;width:160px;height:160px;font:700 20px system-ui;cursor:pointer}
button.on{background:#2dd4bf}select{background:#0f172a;color:#e2e8f0;border:1px solid #334155;padding:6px;margin:12px}
p{color:#94a3b8}</style><main><h1>Monster Mic</h1>
<select id=v>VOICES</select><br><button id=b>Hold to talk</button><p id=s>Hold the button, speak, release.</p><audio id=a controls></audio></main>
<script>
let rec, parts=[], held=false;
const b=document.getElementById('b'), s=document.getElementById('s');
async function start(){held=true; const st=await navigator.mediaDevices.getUserMedia({audio:true});
 rec=new MediaRecorder(st); parts=[]; rec.ondataavailable=e=>parts.push(e.data); rec.start(); b.classList.add('on'); s.textContent='Recording...';
 if(!held)stop();}  // released before the mic was ready
async function stop(){held=false; if(!rec||rec.state!=='recording')return; rec.onstop=send; rec.stop(); rec.stream.getTracks().forEach(t=>t.stop()); b.classList.remove('on');}
async function send(){const blob=new Blob(parts); if(blob.size<2000){s.textContent='Too short: hold the button while you talk.';return}
 s.textContent='Converting...'; const t0=performance.now();
 const r=await fetch('/talk?voice='+document.getElementById('v').value,{method:'POST',body:blob});
 if(!r.ok){s.textContent='Error: '+await r.text();return}
 const reader=r.body.getReader(), chunks=[]; let first=0;
 for(;;){const {done,value}=await reader.read(); if(done)break; if(!first)first=performance.now()-t0; chunks.push(value);}
 document.getElementById('a').src=URL.createObjectURL(new Blob(chunks,{type:'audio/mpeg'})); document.getElementById('a').play();
 s.textContent=`First byte ${(first/1000).toFixed(2)} s, done ${((performance.now()-t0)/1000).toFixed(2)} s`;}
b.onpointerdown=start; b.onpointerup=stop; b.onpointerleave=stop;
</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        opts = "".join(f"<option>{k}</option>" for k in VOICES)
        body = PAGE.replace("VOICES", opts).encode()
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        if self.headers.get("Origin", f"http://localhost:{PORT}") not in (f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"):
            self.send_error(403); return  # another site in the browser must not spend this key's credits
        voice = VOICES.get(self.path.split("voice=")[-1], HARRY)
        size = int(self.headers.get("Content-Length") or 0)
        if size > 50_000_000:  # API limit is 50 MB; check before reading the body
            self.send_error(413); return
        raw = self.rfile.read(size)
        pcm = subprocess.run([ffmpeg(), "-v", "error", "-i", "pipe:0", "-t", "300", "-f", "s16le", "-ar", "16000",
                              "-ac", "1", "pipe:1"], input=raw, capture_output=True).stdout
        r = requests.post(f"{API}/v1/voice-changer/{voice}/stream", headers=H(), stream=True, timeout=300,
                          params={"output_format": "mp3_44100_128"},
                          data={"model_id": V2, "file_format": "pcm_s16le_16"}, files={"audio": ("talk.pcm", pcm)})
        vc._log({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "voice-changer", "out": "outputs/p06_walkie/(served to browser)",
              "status": r.status_code, "request_id": r.headers.get("request-id"), "credits": None if r.ok else 0,
              "in_s": round(len(pcm) / 32000, 2), "voice_id": voice, "stream": True})
        self.send_response(r.status_code)
        self.send_header("Content-Type", r.headers.get("Content-Type", "audio/mpeg")); self.end_headers()
        for chunk in r.iter_content(4096):
            self.wfile.write(chunk); self.wfile.flush()


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        print(f"http://localhost:{PORT}")
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    else:
        bench()
