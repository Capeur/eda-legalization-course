#!/usr/bin/env python3
"""Run the lesson-animator's voice_build.py with a pause after every synthesized sentence.

  VOICE_DELAY=5 python3 tools/_voice_paced.py <voice_build.py args...>

edge-tts rate-limits sustained back-to-back bursts (requests then fail fast with NoAudioReceived).
voice_build.py itself has no inter-sentence delay, so this wrapper patches asyncio.run — which
voice_build calls exactly once per synthesized sentence (cache hits skip it) — to sleep VOICE_DELAY
seconds (default 5) after each one. The storyboard, cache and outputs are untouched.
"""
from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path

SK = Path.home() / ".vibe" / "skills" / "lesson-animator" / "scripts"
sys.path.insert(0, str(SK))

import voice_build  # noqa: E402

DELAY = float(os.environ.get("VOICE_DELAY", "5"))
_orig_run = asyncio.run


def paced_run(coro, *a, **k):
    try:
        return _orig_run(coro, *a, **k)
    finally:
        time.sleep(DELAY)


asyncio.run = paced_run
sys.argv = ["voice_build.py"] + sys.argv[1:]
raise SystemExit(voice_build.main())
