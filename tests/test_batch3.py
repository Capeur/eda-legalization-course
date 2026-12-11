#!/usr/bin/env python3
"""Batch-3 end-to-end test (Labs 07-09) in Chromium. Run from the repo root after building:

  python3 tools/build_site.py && python3 tools/build_lessons.py && python3 tests/test_batch3.py

Checks, across docs/index.html, the three new lab pages, their lesson players/parts and the three
browser-lab widgets:
  - 0 console errors / 0 page errors everywhere
  - landing: all 12 labs Active (batch 4 flipped 10-12; test_batch4.py owns the full-chain check)
  - Prev/Next nav: Lab 06 -> Lab 07 -> Lab 08 -> Lab 09 -> Lab 10 links; click-through 06 -> 07 -> 06
  - each lab page: lesson player iframe auto-loads Part 1; lab iframe present
  - engine v5.5: SA thermometer + side panel hidden in the "Your try" sandbox, floor + counter stay
  - pre-reveal Pause & Predict checkpoint: auto-pauses, card centered inside the stage (no bottom
    clipping), unanswered option labels carry no accent markup (**/!!/##), answering dismisses and
    auto-resumes cleanly
  - Light/Dark toggle on the lab page syncs to nav, lesson player iframe, part iframe and lab iframe
  - Lab 07 widget: 0/5 on load and after Reset; Apply Tetris runs the assign-then-pack animation
    (5 assignment log lines, then 3 pack lines), verdict flips LEGAL, disp 6, HPWL 32,
    A(4,2) B(6,2) C(8,2); quiz (order, rows) + Check pass all 5
  - Lab 08 widget: 0/5 on load and after Reset; hatched-zone board + FIXED toggle present; on
    macro_jam Row-pack FAILS (M clamped to x=9, still overlapping D, verdict ILLEGAL, log says
    "failed search"); fixed toggle off makes the FIXED challenge pass; quiz (zone, shared) + Check
    pass all 5
  - Lab 09 widget: 0/5 on load and after Reset; λ slider 0-10 with quick λ=1/λ=5; winner badge
    Tetris (38 vs 42) at λ=1, tie at λ=3, Abacus (58 vs 62) at λ=5; before/after panel shows the
    illegal starter (HPWL 32, disp 0) and the selected result (reference 50/14); quiz (cost, λ=1)
    + Check pass all 5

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

LABS = ["lab-07", "lab-08", "lab-09"]


class Ctx:
    def __init__(self):
        self.checks = []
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


def quiz(page, name, value):
    page.evaluate(
        "([n, v]) => { const r = document.querySelector(`.quiz input[name=\"quiz-${n}\"][value=\"${v}\"]`);"
        " r.checked = true; r.dispatchEvent(new Event('change')); }",
        [name, value],
    )


def main():
    if not (DOCS / "labs" / "lab-09" / "index.html").exists():
        print("docs/labs/lab-09 missing — run tools/build_site.py + tools/build_lessons.py first")
        return 1
    httpd, base = serve()
    ctx = Ctx()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_context().new_page()
            ctx.watch(page, "site")

            # ---------- landing ----------
            print("== landing docs/index.html")
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_selector(".lab-card")
            ctx.check("landing: 12 lab cards", page.locator(".lab-card").count() == 12)
            badges = [page.locator(".lab-card .badge").nth(i).inner_text() for i in range(12)]
            ctx.check("landing: all 12 labs Active (batch 4 flipped 10-12)",
                      badges == ["Active"] * 12, str(badges))

            # ---------- nav Prev/Next across labs 06-10 ----------
            print("== Prev/Next navigation (06 -> 10)")
            page.goto(f"{base}/labs/lab-06/index.html", wait_until="load")
            for lab, want_next in [("lab-06", "lab-07"), ("lab-07", "lab-08"), ("lab-08", "lab-09"), ("lab-09", "lab-10")]:
                if f"/labs/{lab}/" not in page.url:
                    page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector("#nav-next")
                next_href = page.locator("#nav-next").get_attribute("href")
                ctx.check(f"{lab}: next -> {want_next}", next_href and want_next in next_href, str(next_href))
                prev_href = page.locator("#nav-prev").get_attribute("href")
                ctx.check(f"{lab}: prev enabled", page.locator("#nav-prev").get_attribute("aria-disabled") != "true" and prev_href,
                          str(prev_href))
                if lab == "lab-06":
                    page.click("#nav-next"); page.wait_for_url("**/labs/lab-07/**")
                    ctx.check("click Next from Lab 06 lands on Lab 07", "/labs/lab-07/" in page.url)
                    page.click("#nav-prev"); page.wait_for_url("**/labs/lab-06/**")
                    ctx.check("click Prev from Lab 07 lands on Lab 06", "/labs/lab-06/" in page.url)

            # ---------- per-lab pages: lesson auto-load, SA-hidden sandbox, checkpoint, theme sync ----------
            for lab in LABS:
                print(f"== {lab} page + lesson + theme")
                page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector(".lesson-frame")
                ctx.check(f"{lab}: lesson player iframe present", page.locator(".lesson-frame").count() == 1)
                ctx.check(f"{lab}: lab widget iframe present", page.locator(".lab-frame").count() == 1)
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
                    part.evaluate("() => { const b = document.querySelector('[data-act=\"pl-reset\"]'); if (b) b.click(); }")
                    part.wait_for_timeout(400)
                    ops = part.evaluate("""() => {
                      const op = (s) => { const el = document.querySelector(s); return el ? (el.style.opacity === '' ? 1 : +el.style.opacity) : -1; };
                      return { thermo: op('.pl-thermo'), side: op('.pl-side'), floor: op('.pl-floor'),
                               counter: (() => { const c = document.querySelector('.ov-counter'); return c ? +c.style.opacity || 1 : -1; })() };
                    }""")
                    ctx.check(f"{lab}: sandbox hides SA thermometer+side, keeps floor+counter",
                              ops["thermo"] == 0 and ops["side"] == 0 and ops["floor"] > 0.5 and ops["counter"] > 0.5, str(ops))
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
                want = ["/lessons/index.html", "/lessons/part-1/", "/lab/index.html"]
                fr = {n: frame_by_url(page, n) for n in want}
                themes = {n: (fr[n].evaluate("() => document.documentElement.dataset.theme") if fr[n] else None) for n in want}
                ctx.check(f"{lab}: theme dark on lab page + player + part + lab iframe",
                          dark_lab == "dark" and all(v == "dark" for v in themes.values()), f"page={dark_lab} {themes}")
                page.click("#theme-toggle")
                page.wait_for_timeout(400)
                light = page.evaluate("() => document.documentElement.dataset.theme")
                ctx.check(f"{lab}: toggles back to light", light == "light")

            # ---------- Lab 07 widget ----------
            print("== lab-07 browser lab widget (Tetris assign-then-pack)")
            page.goto(f"{base}/labs/lab-07/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab07: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab07: seed shows 3 overlaps, ILLEGAL",
                      page.locator("#ov").inner_text() == "3" and "ILLEGAL" in page.locator("#verdict").inner_text())
            page.click("#reset")
            ctx.check("lab07: still 0/5 after Reset", page.locator("#score").get_attribute("data-passed") == "0")
            page.click("#apply")
            page.wait_for_timeout(5200)   # assign phase 5x420ms + pack phase 3x450ms + margins
            ctx.check("lab07: after Apply Tetris, verdict LEGAL, disp 6, HPWL 32",
                      "LEGAL" in page.locator("#verdict").inner_text() and page.locator("#disp").inner_text() == "6"
                      and page.locator("#hpwl").inner_text() == "32" and page.locator("#ov").inner_text() == "0",
                      f"{page.locator('#verdict').inner_text()}/{page.locator('#disp').inner_text()}/{page.locator('#hpwl').inner_text()}/{page.locator('#ov').inner_text()}")
            pos = page.evaluate("() => { const p = window.__lab.board.getPositions(); return [[p.A.x, p.A.y], [p.B.x, p.B.y], [p.C.x, p.C.y]]; }")
            ctx.check("lab07: golden cursor slots A(4,2) B(6,2) C(8,2)", pos == [[4, 2], [6, 2], [8, 2]], str(pos))
            n_assign = page.locator("#packlog li[data-phase=assign]").count()
            n_pack = page.locator("#packlog li[data-phase=pack]").count()
            ctx.check("lab07: assign-then-pack log (5 assignment lines + frozen note, then 5 pack slots)",
                      n_assign == 6 and n_pack == 5, f"assign={n_assign} pack={n_pack}")
            quiz(page, "order", "0")
            quiz(page, "rows", "0")
            page.click("#check")
            ctx.check("lab07: Check passes 5/5 after Apply Tetris + both quiz answers",
                      page.locator("#score").get_attribute("data-passed") == "5", page.locator("#score").get_attribute("data-passed"))

            # ---------- Lab 08 widget ----------
            print("== lab-08 browser lab widget (fixed macros, forbidden zone, FIXED toggle)")
            page.goto(f"{base}/labs/lab-08/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab08: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab08: board + zones + fixed toggle present",
                      page.locator("#board").count() == 1 and page.locator("#fixedmode").count() == 1
                      and page.evaluate("() => !!window.__lab"))
            ctx.check("lab08: tiny_legal seed shows 3 overlaps, ILLEGAL",
                      page.locator("#ov").inner_text() == "3" and "ILLEGAL" in page.locator("#verdict").inner_text())
            # switch to macro_jam and row-pack: the search must FAIL
            page.click(".btn.inst[data-inst=macro_jam]")
            page.wait_for_timeout(200)
            ctx.check("lab08: macro_jam loads (M,A,B,D; 1 overlap, ILLEGAL)",
                      page.locator("#instname").inner_text() == "macro_jam" and page.locator("#ov").inner_text() == "1",
                      f"{page.locator('#instname').inner_text()}/{page.locator('#ov').inner_text()}")
            page.click("#jam")
            page.wait_for_timeout(300)
            ctx.check("lab08: Row-pack on macro_jam FAILS — M clamped to x=9, still overlaps D",
                      "ILLEGAL" in page.locator("#verdict").inner_text() and "overlap" in page.locator("#reason").inner_text()
                      and page.evaluate("() => window.__lab.board.getPositions().M.x") == 9,
                      f"{page.locator('#verdict').inner_text()}/{page.locator('#reason').inner_text()}")
            ctx.check("lab08: pack log states the failed search",
                      page.locator("#packlog li.failmark").count() == 1
                      and "FAILED" in page.locator("#packlog li.failmark").inner_text()
                      and "infeasible" in page.locator("#packlog li.failmark").inner_text().lower())
            page.click("#reset")
            ctx.check("lab08: still 0/5 after Reset", page.locator("#score").get_attribute("data-passed") == "0")
            # full pass: quizzes + jam on macro_jam + FIXED toggle off
            quiz(page, "zone", "0")
            quiz(page, "shared", "0")
            page.click(".btn.inst[data-inst=macro_jam]")
            page.click("#jam")
            page.locator("#fixedmode").uncheck()
            page.wait_for_timeout(200)
            page.click("#check")
            ctx.check("lab08: Check passes 5/5 after quizzes + Row-pack on macro_jam + FIXED toggle off",
                      page.locator("#score").get_attribute("data-passed") == "5", page.locator("#score").get_attribute("data-passed"))
            page.locator("#fixedmode").check()
            page.click("#check")
            ctx.check("lab08: re-enabling FIXED fails the toggle challenge again (no stale pass)",
                      page.locator("#score").get_attribute("data-passed") == "4",
                      page.locator("#score").get_attribute("data-passed"))

            # ---------- Lab 09 widget ----------
            print("== lab-09 browser lab widget (λ slider + winner badge + before/after)")
            page.goto(f"{base}/labs/lab-09/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab09: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            slider = page.locator("#lambda-slider")
            ctx.check("lab09: λ slider 0-10 step 0.5 + quick λ=1/λ=5 buttons",
                      slider.get_attribute("min") == "0" and slider.get_attribute("max") == "10"
                      and slider.get_attribute("step") == "0.5"
                      and page.locator("[data-lambda=\"1\"]").count() == 1 and page.locator("[data-lambda=\"5\"]").count() == 1)
            ctx.check("lab09: at λ=1 the winner badge is Tetris (38 vs 42)",
                      page.locator("#lambda-winner").get_attribute("data-winner") == "tetris"
                      and "38" in page.locator("#lambda-winner").inner_text() and "42" in page.locator("#lambda-winner").inner_text(),
                      page.locator("#lambda-winner").inner_text())
            ctx.check("lab09: before/after shows illegal starter before (HPWL 32, disp 0)",
                      "HPWL 32" in page.locator("#before-line").inner_text()
                      and "disp 0" in page.locator("#before-line").inner_text()
                      and "ILLEGAL" in page.locator("#before-line").inner_text(),
                      page.locator("#before-line").inner_text())
            # slider to λ=3 -> tie; λ=5 -> Abacus
            slider.fill("3")
            page.wait_for_timeout(150)
            ctx.check("lab09: λ=3 -> tie badge (50 = 50)",
                      page.locator("#lambda-winner").get_attribute("data-winner") == "tie"
                      and "50" in page.locator("#lambda-winner").inner_text(),
                      page.locator("#lambda-winner").inner_text())
            page.click("[data-lambda=\"5\"]")
            page.wait_for_timeout(150)
            ctx.check("lab09: quick λ=5 -> winner flips to Abacus (58 vs 62)",
                      page.locator("#lambda-winner").get_attribute("data-winner") == "abacus"
                      and "58" in page.locator("#lambda-winner").inner_text() and "62" in page.locator("#lambda-winner").inner_text(),
                      page.locator("#lambda-winner").inner_text())
            ctx.check("lab09: λ lines show live costs (tetris 62, abacus 58 at λ=5)",
                      "62" in page.locator("#lambda-tetris").inner_text() and "58" in page.locator("#lambda-abacus").inner_text(),
                      f"{page.locator('#lambda-tetris').inner_text()} | {page.locator('#lambda-abacus').inner_text()}")
            # result selector: reference then tetris
            page.select_option("#result", "reference")
            page.wait_for_timeout(200)
            ctx.check("lab09: reference result -> after line HPWL 50 · disp 14 · LEGAL; board moved",
                      "HPWL 50" in page.locator("#after-line").inner_text() and "disp 14" in page.locator("#after-line").inner_text()
                      and "LEGAL" in page.locator("#after-line").inner_text()
                      and page.evaluate("() => { const p = window.__lab.board.getPositions(); return p.A.x === 0 && p.B.x === 2 && p.C.y === 2; }"))
            page.select_option("#result", "tetris")
            page.wait_for_timeout(200)
            ctx.check("lab09: tetris result -> after line HPWL 32 · disp 6; before unchanged",
                      "HPWL 32" in page.locator("#after-line").inner_text() and "disp 6" in page.locator("#after-line").inner_text()
                      and "ILLEGAL" in page.locator("#before-line").inner_text())
            page.click("#reset")
            ctx.check("lab09: Reset -> 0/5, λ back to 1, badge tetris, selector back to starter",
                      page.locator("#score").get_attribute("data-passed") == "0"
                      and page.locator("#lambda-val").inner_text() == "λ=1"
                      and page.locator("#lambda-winner").get_attribute("data-winner") == "tetris"
                      and page.locator("#result").input_value() == "starter")
            # full pass: quizzes + λ=5 + a non-starter result
            quiz(page, "cost", "0")
            quiz(page, "lambda1", "0")
            page.click("[data-lambda=\"5\"]")
            page.select_option("#result", "reference")
            page.wait_for_timeout(200)
            page.click("#check")
            ctx.check("lab09: Check passes 5/5 after quizzes + λ=5 + reference selected",
                      page.locator("#score").get_attribute("data-passed") == "5", page.locator("#score").get_attribute("data-passed"))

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
        print("BATCH3: FAIL")
        for n, ok, d in ctx.checks:
            if not ok:
                print(f"  FAIL {n}: {d}")
        return 1
    print("BATCH3: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
