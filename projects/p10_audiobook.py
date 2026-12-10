"""P10 - Two-Chunk Audiobook. A 6 min 4 s story is over the documented 5-minute limit. Send it whole to see
what the API does, then split at the chapter break, convert both chunks with one seed, and join them.
Measured 2026-12-10: the API accepted the whole 364 s file (HTTP 200, 4,009 credits) and a 315 s chunk.
The documented limit was not enforced; where the real cap sits is untested."""
from vc import *

D = ROOT / "outputs" / "p10_audiobook"
IN = ROOT / "inputs"


def main():
    full = IN / "audiobook.mp3"
    convert(GEORGE, full, D / "whole_file_attempt.mp3", seed=42)
    parts = [IN / "audiobook_ch1.mp3", IN / "audiobook_ch2.mp3"]  # the split point is the chapter break
    for p in parts:
        convert(GEORGE, p, D / p.name.replace("audiobook_", ""), seed=42)
    outs = [D / "ch1.mp3", D / "ch2.mp3"]
    book = D / "audiobook_george.mp3"
    if not book.exists():
        ff("-i", outs[0], "-i", outs[1], "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1", "-b:a", "128k", book)
    whole = ledger("outputs/p10_audiobook/whole")[-1]
    checks = [("whole file (over 5 minutes) sent in one request (informational: docs say 5 minutes maximum)", None,
               f"HTTP {whole['status']}, {whole['credits']} credits, "
               + (f"output {duration(D / 'whole_file_attempt.mp3'):.2f}s" if whole["status"] == 200 else whole.get("error", "")[:200])),
              ("each chunk is under 5 minutes", all(duration(p) < 300 for p in parts),
               ", ".join(f"{p.name} {duration(p):.1f}s" for p in parts)),
              ("joined book is as long as the input (within 1 s)", abs(duration(book) - duration(full)) < 1.0,
               f"input {duration(full):.2f}s, output {duration(book):.2f}s")]
    report("p10_audiobook", checks)


if __name__ == "__main__":
    main()
