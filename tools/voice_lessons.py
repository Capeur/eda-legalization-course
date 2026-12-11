#!/usr/bin/env python3
"""Voice all EN lesson parts of eda-legalization-course with edge-tts (real audio, exact word timings).

  python3 tools/voice_lessons.py [--lab lab-02] [--voice en-US-AndrewMultilingualNeural] [--rate -4%]

For every lessons-src/lab-NN/part-K/ (storyboard.json + transcript-en.md) this runs the lesson-animator's
voice_build.py (via _voice_paced.py, which pauses --delay seconds between sentences so edge-tts does not
rate-limit the run) and writes, next to the silent drafts in build/lessons/lab-NN/part-K/:

  lesson-en.m4a    real edge-tts narration (one clip per sentence + the designed pauses)
  timing-en.json   same format as the draft timing, but "source": "edge-tts", "words": "exact"
                   (per-word offsets from edge-tts WordBoundary events)

tools/build_lessons.py prefers these voiced files over re-drafting, so after this script a plain
  python3 tools/build_lessons.py && python3 tools/build_site.py
rebuilds docs/ with the real voice. Finished sentences are cached in --workdir (build/voice, gitignored)
by text + voice + rate, so a rerun after a network stall only synthesizes what is missing — run the same
command again until it completes.

Needs: pip install edge-tts (>= 7.1 for word boundaries) and network access to
speech.platform.bing.com (in mainland China use a VPN).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SK = Path.home() / ".vibe" / "skills" / "lesson-animator" / "scripts"
SRC = ROOT / "lessons-src"
BUILD = ROOT / "build" / "lessons"     # voiced audio + timing land here (gitignored via build/)
WORKDIR = ROOT / "build" / "voice"    # per-sentence edge-tts cache

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_RATE = "-4%"


def run(cmd, env=None):
    print("  $", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], env=env)
    if r.returncode != 0:
        raise SystemExit(f"command failed ({r.returncode}): {cmd[0]}")


def voice_lab(lab_dir: Path, voice: str, rate: str, tries: int, timeout: float, delay: float):
    lab = lab_dir.name                      # e.g. lab-02
    parts = sorted(p for p in lab_dir.iterdir() if p.is_dir() and p.name.startswith("part-"))
    if not parts:
        raise SystemExit(f"no part-* folders in {lab_dir}")
    for part in parts:
        sb = part / "storyboard.json"
        tr = part / "transcript-en.md"
        if not sb.exists() or not tr.exists():
            raise SystemExit(f"{part} needs storyboard.json + transcript-en.md")
        n_slides = sum(1 for l in tr.read_text(encoding="utf-8").splitlines() if l.startswith("## Slide"))
        bpart = BUILD / lab / part.name
        bpart.mkdir(parents=True, exist_ok=True)
        print(f"[{lab}/{part.name}] voicing slides 1-{n_slides} ({voice} @ {rate})", flush=True)
        env = dict(os.environ, VOICE_DELAY=str(delay))
        run([sys.executable, ROOT / "tools" / "_voice_paced.py", "--transcript", tr, "--slides", f"1-{n_slides}",
             "--lang", "en", "--voice", voice, f"--rate={rate.lstrip('=')}",
             "--storyboard", sb, "--workdir", WORKDIR, "--tries", str(tries), "--timeout", str(timeout),
             "--out-audio", bpart / "lesson-en.m4a", "--out-timing", bpart / "timing-en.json"], env=env)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lab", default=None, help="only this lab folder (e.g. lab-02)")
    ap.add_argument("--voice", default=DEFAULT_VOICE, help=f"edge-tts voice (default {DEFAULT_VOICE})")
    ap.add_argument("--rate", default=DEFAULT_RATE, help="edge-tts speaking rate, e.g. -4%% (default -4%%)")
    ap.add_argument("--tries", type=int, default=8,
                    help="edge-tts attempts per sentence before giving up (default 8; the service rate-limits "
                         "bursts, so give it room — finished sentences are cached and a rerun resumes)")
    ap.add_argument("--timeout", type=float, default=40, help="per-request timeout in seconds (default 40)")
    ap.add_argument("--delay", type=float, default=5,
                    help="pause in seconds after each synthesized sentence, so edge-tts does not rate-limit "
                         "the run (default 5; 0 disables)")
    args = ap.parse_args()
    labs = [SRC / args.lab] if args.lab else sorted(p for p in SRC.iterdir() if p.is_dir())
    for lab_dir in labs:
        voice_lab(lab_dir, args.voice, args.rate, args.tries, args.timeout, args.delay)
    print("voicing done.")


if __name__ == "__main__":
    main()
