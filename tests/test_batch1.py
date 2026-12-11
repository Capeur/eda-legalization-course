#!/usr/bin/env python3
"""Batch-1 end-to-end test (Labs 01-03) in Chromium. Run from the repo root after building:

  python3 tools/build_site.py && python3 tools/build_lessons.py && python3 tests/test_batch1.py

Checks, across docs/index.html, the three lab pages, their lesson players/parts and the two
browser-lab widgets:
  - 0 console errors / 0 page errors everywhere
  - Prev/Next nav end-to-end: landing -> Lab 01 -> Lab 02 -> Lab 03 (and back), Prev disabled on Lab 01
  - the lesson player auto-loads Part 1 on first visit
  - engine v5.5: in the Lab 02 sandbox ("Your try") the SA thermometer + side panel are hidden,
    chip floor + live wirelength counter stay visible
  - pre-reveal Pause & Predict checkpoint: auto-pauses, card centered inside the stage (no bottom
    clipping), unanswered option labels carry no accent markup (**/!!/##), answering dismisses and
    auto-resumes cleanly
  - Light/Dark toggle on the lab page syncs to nav, lesson player iframe, part iframe and lab iframe
  - Lab 02 widget: 0/5 passed on load and after Reset (anti-gaming); a real pointer drag changes the
    HPWL counter and can pass the "grid" challenge after Check
  - Lab 03 widget: 5 rule badges + verdict/reasons (seed = illegal, 3 overlap pairs); 0/5 on load and
    after Start; quiz answer + drag update badges/verdict; a legal placement flips the verdict LEGAL

Exit 0 on PASS.
"""
from __future__ import annotations

import http.server
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

LABS = ["lab-01", "lab-02", "lab-03"]
LEGAL_POS = {"A": {"x": 4, "y": 2}, "B": {"x": 4, "y": 0}, "C": {"x": 4, "y": 4},
             "D": {"x": 8, "y": 4}, "E": {"x": 0, "y": 4}, "F": {"x": 10, "y": 0}}


class Ctx:
    def __init__(self):
        self.checks = []   # (name, ok, detail)
        self.console_errors = []
        self.page_errors = []

    def check(self, name, ok, detail=""):
        self.checks.append((name, bool(ok), detail))
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail and not ok else ""))

    def watch(self, page, tag):
        page.on("console", lambda m, t=tag: self.console_errors.append(f"{t}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e, t=tag: self.page_errors.append(f"{t}: {e}"))


def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(DOCS), **kw)

        def log_message(self, *a):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def frame_by_url(page, needle):
    for fr in page.frames:
        if needle in fr.url:
            return fr
    return None


def main():
    if not (DOCS / "labs" / "lab-03" / "index.html").exists():
        print("docs/labs/lab-03 missing — run tools/build_site.py + tools/build_lessons.py first")
        return 1
    httpd, base = serve()
    ctx = Ctx()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx0 = browser.new_context()
            page = ctx0.new_page()
            ctx.watch(page, "site")

            # ---------- landing ----------
            print("== landing docs/index.html")
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_selector(".lab-card")
            ctx.check("landing: 12 lab cards", page.locator(".lab-card").count() == 12)
            # batch-1 scope: labs 01-03 are Active (labs 04+ flip to Active when batch 2 lands;
            # tests/test_batch2.py owns the full 01-06 badge check)
            ctx.check("landing: labs 01-03 Active",
                      [page.locator(".lab-card .badge").nth(i).inner_text() for i in range(3)] == ["Active"] * 3)
            page.locator('.lab-card[data-lab="01"] h3 a').click()
            page.wait_for_url("**/labs/lab-01/**")
            ctx.check("landing card links to Lab 01", "/labs/lab-01/" in page.url)

            # ---------- nav Prev/Next across labs ----------
            print("== Prev/Next navigation")
            for lab, prev_ok, next_ok in [("lab-01", False, True), ("lab-02", True, True), ("lab-03", True, True)]:
                if f"/labs/{lab}/" not in page.url:
                    page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector("#nav-prev")
                prev_dis = page.locator("#nav-prev").get_attribute("aria-disabled") == "true"
                next_href = page.locator("#nav-next").get_attribute("href")
                ctx.check(f"{lab}: prev {'disabled' if prev_ok is False else 'enabled'}", prev_dis == (not prev_ok),
                          f"aria-disabled={prev_dis}")
                want_next = {"lab-01": "lab-02", "lab-02": "lab-03", "lab-03": "lab-04"}[lab]
                ctx.check(f"{lab}: next -> {want_next}", next_href and want_next in next_href, str(next_href))
                if lab == "lab-01":
                    page.click("#nav-next"); page.wait_for_url("**/labs/lab-02/**")
                    ctx.check("click Next from Lab 01 lands on Lab 02", "/labs/lab-02/" in page.url)
                    page.click("#nav-prev"); page.wait_for_url("**/labs/lab-01/**")
                    ctx.check("click Prev from Lab 02 lands on Lab 01", "/labs/lab-01/" in page.url)

            # ---------- per-lab pages: lesson auto-load, SA-hidden sandbox, checkpoint, theme sync ----------
            for lab in LABS:
                print(f"== {lab} page + lesson + theme")
                page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector(".lesson-frame")
                ctx.check(f"{lab}: lesson player iframe present", page.locator(".lesson-frame").count() == 1)
                page.wait_for_timeout(1200)
                player = frame_by_url(page, "/lessons/index.html")
                ctx.check(f"{lab}: player frame found", player is not None)
                part = None
                if player:
                    player.wait_for_load_state("load")
                    page.wait_for_timeout(1500)
                    part = frame_by_url(page, "/lessons/part-1/")
                    ctx.check(f"{lab}: Part 1 auto-loads in the player (no click)", part is not None,
                              "frames: " + ", ".join(f.url.split("/")[-3] for f in page.frames))
                if part:
                    part.wait_for_function("!!window.__lesson", timeout=15000)
                    # SA widgets hidden in the sandbox (engine v5.5, no SA run in these lessons)
                    part.evaluate("() => { const b = document.querySelector('[data-act=\"pl-reset\"]'); if (b) b.click(); }")
                    part.wait_for_timeout(400)
                    ops = part.evaluate("""() => {
                      const op = (s) => { const el = document.querySelector(s); return el ? (el.style.opacity === '' ? 1 : +el.style.opacity) : -1; };
                      return { thermo: op('.pl-thermo'), side: op('.pl-side'), floor: op('.pl-floor'),
                               counter: (() => { const c = document.querySelector('.ov-counter'); return c ? +c.style.opacity || 1 : -1; })() };
                    }""")
                    ctx.check(f"{lab}: sandbox hides SA thermometer+side, keeps floor+counter",
                              ops["thermo"] == 0 and ops["side"] == 0 and ops["floor"] > 0.5 and ops["counter"] > 0.5, str(ops))
                    # checkpoint: seek near the question, expect auto-pause, centered non-clipping card, no spoiler markup
                    qt = part.evaluate("() => window.__lesson.questions[0].t")
                    part.evaluate(f"() => window.__lesson.seek({qt} - 0.6)")
                    part.evaluate("() => window.__lesson.play()")
                    try:
                        part.wait_for_function("() => document.querySelector('.stage').classList.contains('asking')", timeout=8000)
                        asked = True
                    except Exception:
                        asked = False
                    ctx.check(f"{lab}: checkpoint auto-pauses playback", asked)
                    if asked:
                        geom = part.evaluate("""() => {
                          const stage = document.querySelector('.stage').getBoundingClientRect();
                          const card = document.querySelector('.stage.asking .ov-question.live .qcard');
                          if (!card) return null;
                          const r = card.getBoundingClientRect();
                          const labels = [...document.querySelectorAll('.qcard .qbtns .btn')].map(b => b.textContent);
                          return { inside: r.left >= stage.left - 1 && r.right <= stage.right + 1 && r.top >= stage.top - 1 && r.bottom <= stage.bottom + 1,
                                   bottomGap: stage.bottom - r.bottom, labels,
                                   spoiler: labels.some(l => /\\*\\*|!!|##/.test(l)) };
                        }""")
                        ctx.check(f"{lab}: card centered & non-clipping inside stage",
                                  geom and geom["inside"] and geom["bottomGap"] >= 4, str(geom))
                        ctx.check(f"{lab}: no spoiler accent markup in unanswered options",
                                  geom and not geom["spoiler"], str(geom and geom["labels"]))
                        n_opts = part.evaluate("() => document.querySelectorAll('.qcard .qbtns .btn').length")
                        ctx.check(f"{lab}: 2-4 options shown", 2 <= n_opts <= 4, str(n_opts))
                        part.evaluate("() => document.querySelector('.qcard .qbtns .btn').click()")
                        try:
                            part.wait_for_function("() => !document.querySelector('.stage').classList.contains('asking')", timeout=7000)
                            resumed = True
                        except Exception:
                            resumed = False
                        ctx.check(f"{lab}: answering dismisses card and auto-resumes", resumed)

                # theme sync: nav toggle -> lab page, player, part, lab widget iframes
                page.evaluate("() => localStorage.setItem('site-theme','light')")
                page.reload(wait_until="load")
                page.wait_for_selector("#theme-toggle")
                page.click("#theme-toggle")
                page.wait_for_timeout(700)
                dark_lab = page.evaluate("() => document.documentElement.dataset.theme")
                want = ["/lessons/index.html", "/lessons/part-1/"] + (["/lab/index.html"] if lab != "lab-01" else [])
                fr = {n: frame_by_url(page, n) for n in want}
                themes = {n: (fr[n].evaluate("() => document.documentElement.dataset.theme") if fr[n] else None) for n in want}
                ctx.check(f"{lab}: theme dark on lab page + player + part" + (" + lab iframe" if lab != "lab-01" else ""),
                          dark_lab == "dark" and all(v == "dark" for v in themes.values()), f"page={dark_lab} {themes}")
                page.click("#theme-toggle")
                page.wait_for_timeout(400)
                light = page.evaluate("() => document.documentElement.dataset.theme")
                ctx.check(f"{lab}: toggles back to light", light == "light")

            # ---------- Lab 02 widget ----------
            print("== lab-02 browser lab widget")
            page.goto(f"{base}/labs/lab-02/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab02: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            page.click("#reset")
            ctx.check("lab02: still 0/5 after Reset", page.locator("#score").get_attribute("data-passed") == "0")
            hpwl0 = page.locator("#hpwl").inner_text()
            # real pointer drag: cell A (3.7,1.2,w2) -> drop origin at chip (3.0, 0.1) => A=(3,0)
            box = page.locator("#board").bounding_box()
            sx, sy = box["width"] / 12, box["height"] / 6
            ax, ay = 3.9 * sx, (6 - 2.0) * sy
            tx, ty = 3.0 * sx, (6 - 0.1) * sy
            page.mouse.move(box["x"] + ax, box["y"] + ay)
            page.mouse.down()
            page.mouse.move(box["x"] + tx, box["y"] + ty, steps=8)
            page.mouse.up()
            page.wait_for_timeout(200)
            hpwl1 = page.locator("#hpwl").inner_text()
            ctx.check("lab02: drag changes live HPWL counter", hpwl0 != hpwl1, f"{hpwl0} -> {hpwl1}")
            posA = page.evaluate("() => window.__lab.board.getPositions().A")
            ctx.check("lab02: A dragged to (3, 0)", abs(posA["x"] - 3) < 1e-9 and abs(posA["y"]) < 1e-9, str(posA))
            page.click("#check")
            passed = int(page.locator("#score").get_attribute("data-passed"))
            ctx.check("lab02: Check passes the grid challenge after the drag", passed >= 1, f"passed={passed}")

            # ---------- Lab 03 widget ----------
            print("== lab-03 browser lab widget")
            page.goto(f"{base}/labs/lab-03/lab/index.html", wait_until="load")
            page.wait_for_selector("#badges .badge")
            ctx.check("lab03: 5 rule badges rendered", page.locator("#badges .badge").count() == 5)
            ov = page.locator('.badge[data-rule="OVERLAP"]').get_attribute("data-ok")
            verdict = page.locator("#verdict").inner_text()
            reasons = page.locator("#reasons li").count()
            ctx.check("lab03: seed verdict ILLEGAL with 3 overlap reasons, OVERLAP badge red",
                      ov == "false" and "ILLEGAL" in verdict and reasons == 3, f"ov={ov} verdict={verdict} reasons={reasons}")
            ctx.check("lab03: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            page.click("#start")
            ctx.check("lab03: still 0/5 after Start/Reset", page.locator("#score").get_attribute("data-passed") == "0")
            # real drag: move B from (4,2) to (6,2) -> only pair A/C remains
            box = page.locator("#board").bounding_box()
            sx, sy = box["width"] / 12, box["height"] / 6
            page.mouse.move(box["x"] + 5 * sx, box["y"] + (6 - 3) * sy)
            page.mouse.down()
            page.mouse.move(box["x"] + 6 * sx, box["y"] + (6 - 2.1) * sy, steps=6)
            page.mouse.up()
            page.wait_for_timeout(200)
            r2 = page.locator("#reasons li").count()
            ctx.check("lab03: dragging B away drops the report to 1 overlap pair", r2 == 1, f"reasons={r2}")
            # quiz answer 3 -> passes on Check
            page.evaluate("() => { const r = document.querySelector('.quiz input[value=\"3\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.click("#check")
            p1 = int(page.locator("#score").get_attribute("data-passed"))
            ctx.check("lab03: diagnose quiz (3 pairs) passes after answering", p1 >= 1, f"passed={p1}")
            # legal placement via the board API -> all badges green, verdict LEGAL
            page.evaluate(f"() => window.__lab.board.setPositions({__import__('json').dumps(LEGAL_POS)})")
            page.wait_for_timeout(200)
            allok = page.evaluate("() => [...document.querySelectorAll('#badges .badge')].every(b => b.dataset.ok === 'true')")
            v = page.locator("#verdict").inner_text()
            ctx.check("lab03: legal placement -> all 5 badges green + verdict LEGAL", allok and "LEGAL" in v, f"verdict={v}")
            page.click("#check")
            p2 = int(page.locator("#score").get_attribute("data-passed"))
            ctx.check("lab03: Check after legal placement passes >= 4/5", p2 >= 4, f"passed={p2}")

            browser.close()
    finally:
        httpd.shutdown()

    # ---------- summary ----------
    print("\n== console/page errors across all visited pages")
    ctx.check("0 console errors", not ctx.console_errors, "; ".join(ctx.console_errors[:5]))
    ctx.check("0 page errors", not ctx.page_errors, "; ".join(ctx.page_errors[:5]))
    n_fail = sum(1 for _, ok, _ in ctx.checks if not ok)
    print(f"\n{len(ctx.checks)} checks, {n_fail} failed")
    if n_fail:
        print("BATCH1: FAIL")
        for n, ok, d in ctx.checks:
            if not ok:
                print(f"  FAIL {n}: {d}")
        return 1
    print("BATCH1: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
