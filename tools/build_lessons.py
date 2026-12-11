#!/usr/bin/env python3
"""Build all animated lesson parts of eda-legalization-course into docs/labs/lab-NN/lessons/.

  python3 tools/build_lessons.py [--lab lab-02] [--skip-player]

For every lessons-src/lab-NN/part-K/ (storyboard.json + transcript-en.md):
  1. if tools/voice_lessons.py already voiced the part (build/lessons/lab-NN/part-K/lesson-en.m4a +
     timing-en.json with "source": "edge-tts"), those real audio + exact word timings are used;
     otherwise draft_timing.py makes the silent draft audio (estimated word times) + timing-en.json
     (tools/voice_lessons.py replaces the audio later WITHOUT touching the storyboard)
  2. build_lesson.py  — docs/labs/lab-NN/lessons/part-K/index.html (+ shared lesson-engine.js
                        copied next to the part folders by build_lesson itself, engine v5.5)
  3. build_player.py  — docs/labs/lab-NN/lessons/index.html (all-parts player; Part 1 auto-loads)

The engine comes from ~/.vibe/skills/lesson-animator/engine/lesson-engine.js (v5.5: SA widgets
auto-hidden in the sandbox of lessons with no SA run, pre-reveal checkpoints, theme sync).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SK = Path.home() / ".vibe" / "skills" / "lesson-animator" / "scripts"
SRC = ROOT / "lessons-src"
DOCS = ROOT / "docs"
BUILD = ROOT / "build" / "lessons"   # intermediate: draft audio + timing (gitignored via *.log? no — see .gitignore)


def run(cmd):
    print("  $", " ".join(str(c) for c in cmd))
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:], file=sys.stderr)
        raise SystemExit(f"command failed: {cmd[0]}")
    tail = [l for l in r.stdout.splitlines() if l.strip()][-3:]
    for l in tail:
        print("   ", l)


def build_lab(lab_dir: Path, skip_player: bool):
    lab = lab_dir.name                      # e.g. lab-02
    out_lessons = DOCS / "labs" / lab / "lessons"
    bdir = BUILD / lab
    parts = sorted(p for p in lab_dir.iterdir() if p.is_dir() and p.name.startswith("part-"))
    if not parts:
        raise SystemExit(f"no part-* folders in {lab_dir}")
    for part in parts:
        sb = part / "storyboard.json"
        tr = part / "transcript-en.md"
        if not sb.exists() or not tr.exists():
            raise SystemExit(f"{part} needs storyboard.json + transcript-en.md")
        n_slides = sum(1 for l in tr.read_text(encoding="utf-8").splitlines() if l.startswith("## Slide"))
        bpart = bdir / part.name
        bpart.mkdir(parents=True, exist_ok=True)
        out_part = out_lessons / part.name
        out_part.mkdir(parents=True, exist_ok=True)
        voiced_audio, voiced_timing = bpart / "lesson-en.m4a", bpart / "timing-en.json"
        if voiced_audio.is_file() and voiced_timing.is_file() \
                and json.loads(voiced_timing.read_text(encoding="utf-8")).get("source") == "edge-tts":
            audio, timing = voiced_audio, voiced_timing      # real voice from tools/voice_lessons.py
            print(f"[{lab}/{part.name}] slides 1-{n_slides} (voiced: edge-tts, exact word timings)")
        else:
            print(f"[{lab}/{part.name}] slides 1-{n_slides} (silent draft)")
            run([sys.executable, SK / "draft_timing.py", "--transcript", tr, "--slides", f"1-{n_slides}",
                 "--lang", "en", "--storyboard", sb, "--out-audio", bpart / "draft-en.m4a",
                 "--out-timing", bpart / "timing-en.json"])
            audio, timing = bpart / "draft-en.m4a", bpart / "timing-en.json"
        run([sys.executable, SK / "build_lesson.py", "--storyboard", sb, "--timing", timing,
             "--audio", audio, "--lang", "en", "--out", out_part,
             "--storage-key", f"{lab}-{part.name}-speed"])
    if not skip_player:
        heading = f"{lab} animated lessons"
        run([sys.executable, SK / "build_player.py", "--lessons", out_lessons, "--lang", "en",
             "--heading", heading, "--eyebrow", f"Lab {lab.split('-')[1]} · animated lessons",
             "--back", "../index.html", "--storage-key", f"{lab}-lessons"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lab", default=None, help="only this lab folder (e.g. lab-02)")
    ap.add_argument("--skip-player", action="store_true")
    args = ap.parse_args()
    labs = [SRC / args.lab] if args.lab else sorted(p for p in SRC.iterdir() if p.is_dir())
    for lab_dir in labs:
        build_lab(lab_dir, args.skip_player)
    print("lessons built.")


if __name__ == "__main__":
    main()
