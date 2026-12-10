"""Synthesize every source performance in Nathaniel's voice (no human recordings exist in this repo).

Speech: eleven_v3 text to speech with audio tags, so the takes carry whispers, rushes and pauses.
Singing: the Music API, prompted for a dry a cappella lead vocal.
Noise beds and the demo video: ffmpeg only (0 credits).
"""
import vc
from vc import *

IN = ROOT / "inputs"

SPEECH = {
    # P1: the transcript's bard line, with the whispered second sentence
    "bard": "Gather round, travelers. I'll tell you how the dragon fell. [whispers] Right. So. It started with a very small fire.",
    # P1 cadence demo: a rushed, breathless take
    "rushed": "[rushed] Okay okay okay, listen, there's no time, the dragon is awake, the bridge is burning, grab the map, grab the lantern, and run, run, run!",
    # P3 + P4: a neutral spoken line
    "plain": "Every night the lighthouse keeper climbed one hundred and twelve steps, lit the lamp, and wrote one honest sentence in the logbook.",
    # P5: the line that gets the noise beds
    "kitchen": "Hi, it's me. I'm calling from the kitchen, so sorry about the noise. Dinner is at eight, bring the good bread.",
    # P8: the monster line
    "monster": "[slowly] Who... walks... upon my roots? [laughs] I have waited nine hundred years for a visitor.",
    # P11: the pet's inner monologue
    "pet": "[excited] The human has the leash. THE LEASH. This is not a drill. [pause] Wait. That's the recycling. [sighs] Betrayal.",
}

DRAMA = [  # P7: (character, line). Each line is one take by Nathaniel; P7 sends it to that character's voice.
    ("narrator", "The storm reached the Rusty Anchor just after midnight."),
    ("innkeeper", "[annoyed] We're closed! Unless you've got silver, then we're very much open."),
    ("knight", "[firmly] I seek the dragon of Ashfall Peak. Who here has seen it?"),
    ("sage", "[slowly] I have seen it. Forty years ago. It was... smaller then."),
    ("blacksmith", "[laughs] Smaller! It ate my anvil, it did. Took the hammer for dessert."),
    ("child", "[excited] Is it true it can talk? Does it have a name?"),
    ("sage", "[whispers] Its name is the one thing you must never say aloud."),
    ("knight", "Then I'll not say it. I'll simply end it."),
    ("innkeeper", "[sighs] They all say that. Pay up front, please."),
    ("narrator", "And outside, high above the rain, something enormous turned its head."),
]

VOICEMAIL = {  # P12
    "greeting": "[pirate voice] Ahoy! You've reached the voicemail of Captain Redbeard. I be away at sea.",
    "leave": "Leave yer name and number after the cannon fires, and I'll ring ye back by the next tide.",
    "full": "Arr, me mailbox be full of treasure. Try again tomorrow, matey.",
}

SING_PROMPT = ('A cappella solo male folk singer, a slow simple medieval tavern melody in a comfortable mid range, '
               'clear dry lead vocal only, no instruments, no percussion, no reverb, no backing vocals, no harmonies. '
               'Lyrics: "Gather round, oh travelers, and hear how the dragon fell, '
               'it started with a little fire, a spark beneath the bell"')


def music(prompt, out, ms):
    def req():
        t0 = time.perf_counter()
        r = requests.post(f"{API}/v1/music", headers=H(), params={"output_format": "mp3_44100_128"},
                          json={"prompt": prompt, "music_length_ms": ms, "model_id": "music_v1"}, timeout=600)
        return r, time.perf_counter() - t0, r.content
    return vc._paid("music", out, req, {"music_length_ms": ms})


def main():
    for name, text in SPEECH.items():
        tts(text, SOURCE, IN / f"{name}.mp3")
    for i, (who, text) in enumerate(DRAMA):
        tts(text, SOURCE, IN / "drama" / f"{i:02d}_{who}.mp3")
    for name, text in VOICEMAIL.items():
        tts(text, SOURCE, IN / "voicemail" / f"{name}.mp3")
    ch1, ch2 = AUDIOBOOK.split("Chapter Two.")
    tts(ch1, SOURCE, IN / "audiobook_ch1.mp3", model_id="eleven_multilingual_v2")
    tts("Chapter Two." + ch2, SOURCE, IN / "audiobook_ch2.mp3", model_id="eleven_multilingual_v2")
    if not (IN / "audiobook.mp3").exists():  # P10 needs one file longer than the 5-minute limit
        ff("-i", IN / "audiobook_ch1.mp3", "-i", IN / "audiobook_ch2.mp3", "-filter_complex",
           "[0:a][1:a]concat=n=2:v=0:a=1", "-b:a", "128k", IN / "audiobook.mp3")
    music(SING_PROMPT, IN / "sung.mp3", 20000)

    # P5 noise beds (0 credits): cafe chatter-like pink noise, car rumble, blender whine
    k = IN / "kitchen.mp3"
    beds = {"cafe": "anoisesrc=c=pink:a=0.25", "car": "anoisesrc=c=brown:a=0.5",
            "blender": "anoisesrc=c=white:a=0.6,highpass=f=500,lowpass=f=2500,tremolo=f=30:d=0.6",
            "quiet": "anullsrc=r=44100:cl=mono"}  # same timing, no noise: the reference take
    for name, src in beds.items():
        out = IN / f"kitchen_{name}.mp3"
        if not out.exists():
            ff("-i", k, "-f", "lavfi", "-i", src, "-filter_complex",
               "[0:a]adelay=1000|1000,apad=pad_dur=1[v];[v][1:a]amix=inputs=2:duration=first:normalize=0", "-ac", "1", out)
    # P11 demo video (0 credits): a title card with the pet monologue as its soundtrack
    mp4 = IN / "pet.mp4"
    if not mp4.exists():
        ff("-f", "lavfi", "-i", "color=c=0x0f172a:s=640x360:r=25", "-i", IN / "pet.mp3", "-vf",
           "drawbox=x=220:y=110:w=200:h=140:color=0xfb923c:t=fill", "-shortest", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", mp4)
    # P6 walkie-talkie input: raw 16-bit PCM, 16 kHz, mono, little-endian (file_format=pcm_s16le_16)
    pcm = IN / "walkie.pcm"
    if not pcm.exists():
        ff("-i", IN / "rushed.mp3", "-t", "5", "-f", "s16le", "-ar", "16000", "-ac", "1", pcm)


AUDIOBOOK = open(ROOT / "audiobook.txt", encoding="utf-8").read() if (ROOT / "audiobook.txt").exists() else ""

if __name__ == "__main__":
    main()
    for e in ledger("inputs"):
        print(e["out"], e["status"], e["credits"])
