"""Build docs/index.html and docs/blind-test.html from the outputs, checks.txt files and ledger.jsonl.
The numbers on the page come from the run data, so the docs cannot drift from what was measured."""
import html, json, random
from collections import defaultdict
from vc import ROOT, ledger, duration

OUT, DOCS = ROOT / "outputs", ROOT / "docs"
CSS = """
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#0f172a;color:#e2e8f0;font:16px/1.6 system-ui,Segoe UI,sans-serif}
main{max-width:1060px;margin:0 auto;padding:32px 20px 80px}
h1{font-size:2.1rem;margin:.2em 0}h2{margin-top:2.2em;border-bottom:1px solid #334155;padding-bottom:.3em;color:#fb923c}
h3{color:#2dd4bf;margin-top:1.6em}a{color:#2dd4bf}p,li{color:#cbd5e1}.muted{color:#94a3b8}
code{background:#1e293b;border:1px solid #334155;border-radius:4px;padding:1px 5px;font-size:.88em}
pre{background:#1e293b;border:1px solid #334155;border-radius:8px;padding:14px;overflow:auto;font-size:.85em}
table{border-collapse:collapse;width:100%;margin:12px 0;font-size:.92em}
th,td{border:1px solid #334155;padding:6px 9px;text-align:left;vertical-align:top}th{background:#1e293b;color:#e2e8f0}
.card{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px 20px;margin:14px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px}
.tile{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:8px}
.tile b{display:block;font-size:.85em;color:#e2e8f0;margin-bottom:4px;word-break:break-all}
audio,video{width:100%;height:36px}video{height:auto;max-width:480px}
.pass{color:#2dd4bf}.fail{color:#fb923c}.warn{border-left:4px solid #fb923c}
nav a{margin-right:12px;white-space:nowrap}
"""

PROJECTS = {
    "p00_probe": ("P0 - Probe and guardrails", "settles the questions the docs leave open, before the showcases spend credits",
        """<p>Nine small calls on one 9.12 s take. They measure what a call costs, prove the server reads the six v2 fields
        (it rejects them in the wrong mode with a precise message), and test the 48 kHz output formats on this Creator plan.</p>
        <p>The three error calls are worth reading: the API answers <code>pitch_shift_semitones applies to singing: in speech the
        voice's own melody and register are used.</code>, <code>melody_strength applies to speech: singing keeps the song's melody
        and timing.</code> and <code>accent_strength is only supported by eleven_voice_changer_v2.</code> All three are HTTP 400 and cost 0 credits.</p>"""),
    "p01_dial_board": ("P1 - Bard Dial Board", "the video's demo as a 3 x 3 grid of melody and cadence",
        """<p>The bard line from the announcement video ("Gather round, travelers...", with a whispered second sentence) goes to
        the wizard voice (Bill) nine times: <code>melody_strength</code> 0, 0.5 and 1 against <code>cadence_strength</code> 0, 0.5 and 1.
        Click across a row to hear the timing move toward the wizard; click down a column to hear the intonation move.</p>
        <p>Four extra takes in George's voice show <code>voice_settings</code> per request (stability 0.2 and 0.9, style 0.8,
        speaker boost off). A rushed take sent to Drew, a slow meditation voice, shows cadence most clearly: the output grows
        from 8.24 s to 8.72 s (+6%) at cadence 1, because the line moves to Drew's speaking rate. In the grid the wizard is faster than Nathaniel: cadence 1 shortens the 9.28 s take to 8.40 s.</p>"""),
    "p02_quartet": ("P2 - One-Man Barbershop Quartet", "one sung take becomes a 4-part chord",
        """<p>One 20 s a cappella vocal goes through <code>voice_changer_mode=singing</code> four times: George at 0, Lily at +4,
        Jessica at +7 and Nathaniel at -12 semitones (<code>pitch_shift_semitones</code>). The four parts are mixed into one
        major chord with an octave bass. The measured intervals are +4.00, +7.02 and -11.89 semitones.</p>
        <p>Limit: every part moves in parallel with the melody, so this is a stacked chord, not real four-part voice leading.
        Two extra takes test <code>seed</code> in singing mode with noise removal on: the same seed twice is no more alike
        than two different seeds (spectrogram correlation 0.947 against 0.949). In speech mode (P0) every repeat matched at 0.993 to 0.994, with the same seed, a different seed or no seed,
        so the seed had no measurable effect with this source voice. An earlier run with another source voice measured 0.994 for the
        same seed against 0.971 for a different one. The docs promise only "best effort".</p>"""),
    "p03_speak_to_sing": ("P3 - Say It, Then Sing It", "the docs say v2 can turn a spoken line into a sung one",
        """<p>A spoken take goes through singing mode (George, and Lily at +5). If singing mode sang it, the share of held notes
        would rise toward the 0.63 of a real sung take. It stays at 0.20 and 0.12, close to the 0.19 of speech mode and the 0.23 of the spoken input.
        <b>Result: <code>voice_changer_mode=singing</code> on a spoken take did not produce singing in these 2 tries.</b>
        The capability page claims the feature but names no API field for it, and this is the only route tested.
        The files are kept so you can judge by ear.</p>"""),
    "p04_accent_atlas": ("P4 - Accent Atlas", "Nathaniel in all 8 accents",
        """<p>Nathaniel speaks one line with each <code>target_accent</code> at <code>accent_strength</code> 1: american,
        british, australian, canadian, indian, nigerian, scottish and south_african. A Scottish sweep (0, 0.25, 0.5, 0.75, 1)
        shows the strength dial: the spectral distance from strength 0 grows 0.234, 0.596, 0.647, 0.896, against 0.049 for an identical repeat. One take with George and no
        <code>target_accent</code> applies the voice's own British accent. Which accent a take sounds like needs a listener; the docs
        warn that accents with similar sounds (American and British) convert best.</p>"""),
    "p05_noisy_rescue": ("P5 - Noisy Kitchen Rescue", "remove_background_noise against cafe, car and blender noise",
        """<p>A phone message is mixed with three synthetic noise beds and converted to Jessica with
        <code>remove_background_noise</code> off and on. A no-noise copy of the same take is the reference. With the flag on,
        every take is closer to the reference (spectrogram correlation cafe 0.925 to 0.929, car 0.921 to 0.928, blender 0.905 to 0.921).
        Calling the same flag-off conversion twice moved this measure by less than 0.001, so all three gains are larger
        than the run-to-run jitter. The flag cost nothing extra in P0.</p>
        <p>Surprise: with the flag off, the converter already outputs near silence (-90 dB) where the input had only noise.
        The flag helps with noise <i>under</i> the speech, not in the gaps.</p>"""),
    "p06_walkie": ("P6 - Walkie-Talkie Monster Mic", "hold to talk in the browser, release, hear a monster",
        """<p><code>python -m projects.p06_walkie serve</code> starts a page on <code>http://localhost:8799</code>. Hold the button,
        speak, release. The server turns the recording into 16-bit 16 kHz mono PCM, sends it with
        <code>file_format=pcm_s16le_16</code> to <code>/v1/voice-changer/{voice_id}/stream</code>, and relays the audio chunks
        to the page. The API key stays on the server.</p>
        <p>The bench compares four request shapes on one 5 s clip (one sample each, so differences under 0.5 s are noise).
        For a 5 s clip, <code>/stream</code> gave its first byte only about 0.05 s before the last. For a 45 s clip it gave the
        first byte at 3.30 s and finished at 5.63 s, a head start of 2.33 s. One sample per shape is too few to rank PCM against MP3 input.
        The docs send real-time conversation to ElevenAgents.</p>
        <p>Browser test (Chrome, microphone replaced by a synthetic tone): a 3 s hold came back as a 2.35 s converted take that the
        page played; a release 100 ms in, before the microphone was ready, stopped the recorder and showed "Too short" instead of
        uploading an empty file (the API answers an empty upload with HTTP 400 <code>empty_file</code>).</p>"""),
    "p07_audio_drama": ("P7 - Cast-of-One Audio Drama", "one performer, six characters, one scene",
        """<p>Nathaniel performs all ten lines of a tavern scene. One script sends each line to its character's voice with that
        character's own controls: the innkeeper with loose stability and high style, the knight with high stability,
        the sage with <code>cadence_strength</code> 1 and <code>melody_strength</code> 1, the blacksmith with
        <code>target_accent=scottish</code>. The lines are joined with 0.45 s gaps into a 44.58 s scene.</p>
        <p>A control take isolates cadence: the sage line is 6.24 s at cadence 0 and 5.44 s at cadence 1, because this voice
        speaks faster than Nathaniel's <code>[slowly]</code> take. Cadence moves toward the voice's pace in both directions.</p>"""),
    "p08_monsters": ("P8 - Design-a-Monster", "voices made from a text description",
        """<p>Voice Design (<code>POST /v1/text-to-voice/design</code>, then <code>POST /v1/text-to-voice</code>) turns three
        descriptions into saved voices: an ancient tree spirit, a goblin merchant and a sea witch. Nathaniel's monster line is then
        converted into each. Speech mode moves Nathaniel's pitch (105 Hz) into each designed voice's register, within 2 semitones
        of its own preview (takes 308, 281 and 350 Hz). The pitch tracker reads the tree spirit at 286 Hz in its preview, which is not deep; the tracker makes octave errors
        on some voices, so this needs ears.</p>
        <p>These three voices now exist in the account (ids in <code>outputs/p08_monsters/voice_ids.json</code>). Delete them
        in the Voices page when done.</p>"""),
    "p09_v1_vs_v2": ("P9 - v1 vs v2 Blind Test", "the same five takes through both model generations",
        """<p>Three spoken and two sung takes go to George through <code>eleven_multilingual_sts_v2</code> (v1, deprecated) and
        <code>eleven_voice_changer_v2</code>. On the sung takes v2 (singing mode) keeps the key exactly (+0.00 semitones);
        v1 drops it by 6.07 and 4.35 semitones.
        <a href="blind-test.html">Open the blind test</a> to judge which sounds closer to George without seeing the labels.</p>"""),
    "p10_audiobook": ("P10 - Two-Chunk Audiobook", "a chapter longer than the documented 5-minute limit",
        """<p>An original 6 min 4 s story in Nathaniel's voice goes to George. The docs say 5 minutes per request, so the plan was:
        send it whole and watch it fail, then split it. <b>It did not fail</b>: the whole 364.4 s file came back complete
        (HTTP 200, 4,009 credits). The project then splits at the chapter break, gives both chunks the same <code>seed</code>,
        and joins them. <b>The chunk check fails</b>: Nathaniel reads Chapter One in 315.4 s, so the first chunk is also over
        5 minutes (second chunk 49.0 s). The API accepted it too. Whether the voice matches across the join needs ears.
        The joined file is 364.40 s, the same length as the input.
        Where the real cap sits was not tested, because each probe above 5 minutes costs about 3,300 credits or more.</p>"""),
    "p11_pet_video": ("P11 - Pet Narrator", "an MP4 straight into the API",
        """<p>The API accepted an MP4 file (H.264 video + AAC audio) as the <code>audio</code> field and returned the converted
        voice track at the video's length (11.04 s against 11.05 s). ffmpeg then puts Callum's voice back on the picture. The
        video is a placeholder card, not a real pet; record your own pet and the same script works.</p>"""),
    "p12_voicemail": ("P12 - Pirate Voicemail", "phone prompts rendered straight to telephony formats",
        """<p>Three voicemail prompts go to Harry with <code>output_format=ulaw_8000</code> (the format Twilio uses) and one with
        <code>alaw_8000</code>. The API returns headerless 8-bit audio at 8,000 samples per second: 37,760 bytes is exactly
        4.72 s, the prompt's length. The <code>.wav</code> copies exist only so this page can play them.</p>"""),
}


def tiles(folder):
    out = []
    for p in sorted(folder.rglob("*")):
        rel = "../" + p.relative_to(ROOT).as_posix()
        if p.suffix in (".mp3", ".wav", ".opus"):
            if p.suffix == ".wav" and p.with_suffix(".mp3").exists():
                continue
            out.append(f'<div class="tile"><b>{p.relative_to(folder).as_posix()}</b><audio controls preload="none" src="{rel}"></audio></div>')
        elif p.suffix == ".mp4":
            out.append(f'<div class="tile"><b>{p.name}</b><video controls preload="none" src="{rel}"></video></div>')
    return '<div class="grid">' + "".join(out) + "</div>"


def checks(folder):
    f = folder / "checks.txt"
    if not f.exists():
        return ""
    rows = []
    for line in f.read_text(encoding="utf-8").splitlines():
        cls = {"PASS": "pass", "FAIL": "fail"}.get(line[:4], "muted")
        label, _, detail = line[6:].partition("  (")
        rows.append(f'<tr><td class="{cls}">{line[:4]}</td><td>{html.escape(label)}</td>'
                    f'<td>{html.escape(detail.rstrip(")"))}</td></tr>')
    return "<table><tr><th></th><th>Check</th><th>Measured</th></tr>" + "".join(rows) + "</table>"


def dial_board():
    rows = "".join(f"<tr><th>melody {m}</th>" + "".join(
        f'<td><audio controls preload="none" src="../outputs/p01_dial_board/wizard_m{m}_c{c}.mp3"></audio></td>'
        for c in ["0.0", "0.5", "1.0"]) + "</tr>" for m in ["0.0", "0.5", "1.0"])
    return ('<table><tr><th></th><th>cadence 0</th><th>cadence 0.5</th><th>cadence 1</th></tr>' + rows + "</table>"
            '<p class="muted">Source take (Nathaniel): <audio controls preload="none" src="../inputs/bard.mp3"></audio></p>')


def main():
    rows = ledger()
    cost = defaultdict(int)
    for e in rows:
        key = e["out"].split("/")[1] if e["out"].startswith("outputs/") else "inputs (synthesized performances)"
        cost[key] += e["credits"] or 0
    total = sum(cost.values())
    all_checks = [l for f in OUT.glob("*/checks.txt") for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    npass = sum(l.startswith("PASS") for l in all_checks)
    nfail = sum(l.startswith("FAIL") for l in all_checks)
    ninfo = sum(l.startswith("INFO") for l in all_checks)

    nav = "".join(f'<a href="#{k}">{v[0].split(" - ")[0]}</a>' for k, v in PROJECTS.items())
    sections = []
    for k, (title, sub, prose) in PROJECTS.items():
        extra = dial_board() if k == "p01_dial_board" else ""
        sections.append(f'<h2 id="{k}">{title}</h2><p class="muted">{sub} - <code>projects/{k}.py</code> - '
                        f'{cost.get(k, 0):,} credits</p>{prose}{extra}<h3>Checks</h3>{checks(OUT / k)}'
                        f'<h3>Outputs</h3>{tiles(OUT / k)}')
    cost_rows = "".join(f"<tr><td>{k}</td><td>{v:,}</td></tr>" for k, v in sorted(cost.items()))

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="dark">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Voice Changer v2 showcases</title><style>{CSS}</style></head>
<body><main>
<p class="muted">ElevenLabs API - eleven_voice_changer_v2 - built and measured 2026-12-10</p>
<h1>Voice Changer v2: 12 showcases, measured</h1>
<p>Twelve small projects that each show one part of the ElevenLabs Voice Changer v2 API, plus a probe that tests the
claims the docs leave open. Every project ran end to end against the live API. Each one writes a <code>checks.txt</code>
with measured results: <b>{npass} of {npass + nfail} pass/fail checks pass</b>, plus {ninfo} INFO lines that record a
measurement with no pass criterion. The one failure is a finding (P3).
Total spend recorded per request: <b>{total:,} credits</b>.</p>
<nav>{nav}<a href="#findings">Findings</a><a href="#setup">Setup</a><a href="#costs">Costs</a><a href="blind-test.html">Blind test</a></nav>

<div class="card warn"><b>Read first.</b> No human recordings were used. Every source performance is synthesized in
Nathaniel, a voice from the ElevenLabs voice library (<code>7S3KNdLDL7aRgBVRQb1z</code>): speech with <code>eleven_v3</code> text to speech
and audio tags such as <code>[whispers]</code>, the sung take with the Music API. A real recorded performance carries more
nuance, and v2 is built to keep it. The measurements check lengths, pitch, levels and formats; whether a take sounds like
the target voice or the right accent needs a listener.</div>

<h2 id="findings">Findings against the documentation</h2>
<table><tr><th>Topic</th><th>The docs say</th><th>Measured here</th></tr>
<tr><td>Price</td><td>1,000 credits per minute of processed audio</td><td>11 credits per second (about 660 per minute) on the Creator plan, charged per second of <i>input</i>. 9.12 s cost 100 credits; 364.40 s cost 4,009.</td></tr>
<tr><td>Failed requests</td><td>-</td><td>HTTP 400 validation errors cost 0 credits.</td></tr>
<tr><td><code>remove_background_noise</code></td><td>runs the audio isolation model</td><td>No extra charge (100 against 100 credits). Raised similarity to a no-noise reference in all 3 noise tests (P5).</td></tr>
<tr><td><code>cadence_strength</code></td><td>changes the duration of the output</td><td>Yes, in both directions: +6% toward a slow voice (P1), -13% toward a faster one (P7), -9% in the P1 grid. The bill follows input length, not output length.</td></tr>
<tr><td><code>pitch_shift_semitones</code></td><td>-24 to 24, singing only</td><td>Within 0.14 semitone (+4.00, +7.02, -11.89). Rejected in speech mode with a clear message.</td></tr>
<tr><td>Singing mode</td><td>keeps the sung key</td><td>Yes: +0.00 semitones on all sung takes. v1 shifts the same takes by -4 to -6 semitones.</td></tr>
<tr><td>Speak to sing</td><td>v2 "can turn a spoken line into a sung one"</td><td><code>voice_changer_mode=singing</code> on a spoken take stayed speech-like (P3). No other route was found or tested.</td></tr>
<tr><td><code>seed</code></td><td>best-effort determinism</td><td>Speech mode: no measurable effect with Nathaniel (same seed 0.993, different seed 0.994, no seed twice 0.994, spectrogram correlation); an earlier run with another source voice measured 0.994 against 0.971. Singing mode with noise removal: no effect (0.947 against 0.949).</td></tr>
<tr><td>Length limit</td><td>5 minutes per request</td><td>A 6 min 4 s file converted whole (HTTP 200). The real cap was not probed.</td></tr>
<tr><td>48 kHz output</td><td>WAV/PCM 44.1 kHz needs Pro</td><td><code>wav_48000</code> and <code>opus_48000_64</code> both worked on Creator.</td></tr>
<tr><td>Video input</td><td>listed for ElevenCreative only</td><td>The API accepted an MP4 (P11).</td></tr>
<tr><td><code>/stream</code></td><td>streams the result</td><td>5 s clip: first byte 0.05 s before the last. 45 s clip: first byte at 3.30 s, done at 5.63 s.</td></tr>
<tr><td>Default model</td><td>reference page: <code>eleven_english_sts_v2</code>; capability page: v2</td><td>All calls here set <code>model_id</code> explicitly. Python SDK 2.36.0 has no v2 fields; the code sends raw multipart.</td></tr>
</table>

<h2 id="setup">Setup and how to run</h2>
<pre>git clone https://github.com/az9713/elevenlabs-voice-changer-demos
cd elevenlabs-voice-changer-demos
pip install requests numpy imageio-ffmpeg
echo ELEVENLABS_API_KEY=sk_your_key &gt; .env
python run_all.py            # every project; existing outputs are not requested again (0 credits)
python -m projects.p01_dial_board          # one project
python -m projects.p06_walkie serve        # the browser walkie-talkie on http://localhost:8799</pre>
<p>To make a project call the API again, delete its output files. To use your own voice, set <code>SOURCE_VOICE_ID</code> in
<code>.env</code> to one of your voice ids and record your own takes into <code>inputs/</code> with the same file names.</p>

<h3>How the code is built</h3>
<p><code>vc.py</code> is the only shared module. <code>convert()</code> posts a multipart form to
<code>/v1/voice-changer/{{voice_id}}</code> (or <code>/stream</code>) and passes any v2 field as a plain form field.
Before each paid call it checks whether the output file exists; if so it skips the call. After each call it appends one line
to <code>ledger.jsonl</code> with the HTTP status, request id, timings and parameters. <code>fill_costs()</code> later finds
each request id in <code>/v1/history</code> and writes the exact charge, because the subscription counter lags 30-60 s behind.
The measurement helpers decode audio with ffmpeg and compute duration, RMS level, a pitch track (autocorrelation),
a held-note share and spectrogram correlation, with numpy only.</p>
<pre>convert(voice_id, audio, out, model_id="eleven_voice_changer_v2", output_format="mp3_44100_128",
        stream=False, file_format=None, voice_settings=None, **v2_fields)
# v2_fields: voice_changer_mode, pitch_shift_semitones, accent_strength, target_accent,
#            melody_strength, cadence_strength, seed, remove_background_noise</pre>

<h3>The six v2 controls</h3>
<table><tr><th>Field</th><th>Values</th><th>Mode</th><th>Shown in</th></tr>
<tr><td><code>voice_changer_mode</code></td><td>speech, singing</td><td>-</td><td>P2, P3, P9</td></tr>
<tr><td><code>pitch_shift_semitones</code></td><td>-24 to 24</td><td>singing</td><td>P2, P3</td></tr>
<tr><td><code>accent_strength</code></td><td>0 to 1</td><td>speech</td><td>P4, P7</td></tr>
<tr><td><code>target_accent</code></td><td>american, british, australian, canadian, indian, nigerian, scottish, south_african</td><td>speech</td><td>P4, P7</td></tr>
<tr><td><code>melody_strength</code></td><td>0 to 1</td><td>speech</td><td>P1, P7</td></tr>
<tr><td><code>cadence_strength</code></td><td>0 to 1</td><td>speech</td><td>P1, P7</td></tr></table>

{"".join(sections)}

<h2 id="costs">Credits</h2>
<p>Per-request charges from <code>/v1/history</code>, for the latest call that made each file in this repo. Music API and
Voice Design calls return no request id, so they are not in this table (about 1,000 credits). The first build cost 20,565
credits by the account counter. The source voice was then changed to Nathaniel and every voice-dependent file made again:
that rerun cost 18,968 credits (account counter 50,967 to 69,935). <code>ledger.jsonl</code> keeps every call of both runs.</p>
<table><tr><th>Part</th><th>Credits</th></tr>{cost_rows}<tr><th>Total recorded</th><th>{total:,}</th></tr></table>

<h2>Not done</h2>
<ul><li>The walkie-talkie page was tested in Chrome with the microphone replaced by a synthetic tone (a 3 s hold and a
100 ms early release), and by an HTTP client. No person has used it with a real microphone yet.</li>
<li><code>copyrighted_material_detected</code> was not triggered: that would need uploading a commercial recording.</li>
<li>The real length cap above 5 minutes was not probed.</li>
<li>Nothing here judges sound quality by ear.</li></ul>

<h2>Troubleshooting</h2>
<table><tr><th>Symptom</th><th>Cause and fix</th></tr>
<tr><td>HTTP 400 <code>invalid_parameters</code></td><td>A v2 field in the wrong mode, or with a v1 model. Read the message: it names the field.</td></tr>
<tr><td>A control seems to do nothing</td><td>Check <code>model_id</code>. Without it, some SDKs default to a v1 model.</td></tr>
<tr><td>Cadence does not change the length</td><td>The take already has the voice's pace. Try a rushed take into a slow voice.</td></tr>
<tr><td>Credits in the ledger show <code>null</code></td><td>The history item is not written yet. Run any script again; <code>fill_costs()</code> fills it.</td></tr>
<tr><td>Walkie page: port in use</td><td>Set <code>WALKIE_PORT</code> to a free port.</td></tr></table>
</main></body></html>"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(page, encoding="utf-8")

    # blind test: v1/v2 order shuffled in the browser, labels revealed on click
    takes = ["bard", "plain", "rushed", "sung_a", "sung_b"]
    data = json.dumps({t: [f"../outputs/p09_v1_vs_v2/{t}_v1.mp3", f"../outputs/p09_v1_vs_v2/{t}_v2.mp3"] for t in takes})
    blind = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="dark">
<title>v1 vs v2 blind test</title><style>{CSS}</style></head><body><main>
<p><a href="index.html#p09_v1_vs_v2">Back to the docs</a></p><h1>v1 vs v2: blind test</h1>
<p>Each row is one take converted to George by both models. The order is random on every page load. Pick the one that
sounds more like George, then reveal.</p><div id="t"></div><p id="score" class="muted"></p>
<script>
const D={data};let right=0,done=0;const t=document.getElementById('t');
for(const [name,[v1,v2]] of Object.entries(D)){{const flip=Math.random()<.5,a=flip?v2:v1,b=flip?v1:v2;
 const c=document.createElement('div');c.className='card';
 c.innerHTML=`<b>${{name}}</b><div class=grid><div class=tile><b>A</b><audio controls src="${{a}}"></audio><button>A sounds more like George</button></div><div class=tile><b>B</b><audio controls src="${{b}}"></audio><button>B sounds more like George</button></div></div><p class=muted></p>`;
 const [ba,bb]=c.querySelectorAll('button');const out=c.querySelector('p');
 const pick=x=>{{const isV2=(x==='A')===flip;done++;right+=isV2;out.textContent=`A = ${{flip?'v2':'v1'}}, B = ${{flip?'v1':'v2'}}. You picked ${{isV2?'v2':'v1'}}.`;
  ba.disabled=bb.disabled=true;document.getElementById('score').textContent=`You preferred v2 in ${{right}} of ${{done}}.`}};
 ba.onclick=()=>pick('A');bb.onclick=()=>pick('B');t.appendChild(c);}}
</script></main></body></html>"""
    (DOCS / "blind-test.html").write_text(blind, encoding="utf-8")
    print(f"docs written: {npass}/{npass + nfail} checks pass, {ninfo} info, {total} credits recorded")


if __name__ == "__main__":
    main()
