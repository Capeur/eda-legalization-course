#!/usr/bin/env python3
"""Batch-4 end-to-end test (Labs 10-12 + the full course chain) in Chromium. Run from the repo root
after building:

  python3 tools/build_site.py && python3 tools/build_lessons.py && python3 tests/test_batch4.py

Checks, across docs/index.html, the three new lab pages, their lesson players/parts and the two
browser-lab widgets:
  - 0 console errors / 0 page errors everywhere
  - landing: 12 lab cards, ALL Active; card links to Lab 12
  - FULL Prev/Next chain: Home -> Lab 01 -> ... -> Lab 12 by clicking Next (Prev disabled on Lab 01,
    Next disabled on Lab 12), then Prev all the way back 12 -> 01, then the brand link back Home
  - each of Labs 10-12: lesson player iframe auto-loads Part 1; lab widget iframe present on 10/11 and
    ABSENT on Lab 12 (wrap page, per CURRICULUM_MAP); Lab 12 handoff links back to Course Home
  - engine v5.5: SA thermometer + side panel hidden in the "Your try" sandbox, floor + counter stay
  - pre-reveal Pause & Predict checkpoint: auto-pauses, card centered inside the stage (no bottom
    clipping), unanswered option labels carry no accent markup (**/!!/##), answering dismisses and
    auto-resumes cleanly
  - Light/Dark toggle on the lab page syncs to nav, lesson player iframe, part iframe (and lab
    iframe for Labs 10/11)
  - Lab 10 widget (side-by-side runner): 0/5 on load and after Reset; Apply Global -> results row
    global LEGAL disp 6 HPWL 32 + runtime, board A(4,2) B(6,2) C(8,2), verdict LEGAL; Apply Detailed
    -> row detailed LEGAL disp 4 HPWL 38, B(4,0) C(4,4); log lines per run; quizzes + Check pass 5/5
  - Lab 11 widget (benchmark table): 0/5 on load; 12 shell rows all "—"; Run benchmark fills all
    8 pipeline rows (+2 reference rows): tiny_legal global 6/32 LEGAL, detailed 4/38 LEGAL,
    macro_jam global ILLEGAL (1) / detailed LEGAL 2/14 / reference disp 1, half_site detailed
    HPWL 13.5; instance buttons switch the board; quizzes + Check pass 5/5; Reset back to 0/5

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

LABS = ["lab-10", "lab-11", "lab-12"]
ALL = [f"lab-{i:02d}" for i in range(1, 13)]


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


def bench_cell(page, inst, method, m):
    return page.locator(f'#bench tr[data-inst="{inst}"][data-method="{method}"] td[data-m="{m}"]').inner_text()


def main():
    if not (DOCS / "labs" / "lab-12" / "index.html").exists():
        print("docs/labs/lab-12 missing — run tools/build_site.py + tools/build_lessons.py first")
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
            ctx.check("landing: all 12 labs Active", badges == ["Active"] * 12, str(badges))
            page.locator('.lab-card[data-lab="12"] h3 a').click()
            page.wait_for_url("**/labs/lab-12/**")
            ctx.check("landing card links to Lab 12", "/labs/lab-12/" in page.url)

            # ---------- full Prev/Next chain: Home -> Lab 01 -> ... -> Lab 12 ----------
            print("== full Prev/Next chain (click-through)")
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_selector(".lab-card")
            page.locator('.lab-card[data-lab="01"] h3 a').click()
            page.wait_for_url("**/labs/lab-01/**")
            ctx.check("Home card -> Lab 01", "/labs/lab-01/" in page.url)
            # walk forward 01 -> 12 with Next
            for i in range(1, 13):
                lab = f"lab-{i:02d}"
                if f"/labs/{lab}/" not in page.url:
                    page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector("#nav-next")
                next_dis = page.locator("#nav-next").get_attribute("aria-disabled") == "true"
                prev_dis = page.locator("#nav-prev").get_attribute("aria-disabled") == "true"
                ctx.check(f"{lab}: prev {'disabled' if i == 1 else 'enabled'}", prev_dis == (i == 1))
                ctx.check(f"{lab}: next {'disabled' if i == 12 else 'enabled'}", next_dis == (i == 12))
                if i < 12:
                    page.click("#nav-next")
                    page.wait_for_url(f"**/labs/lab-{i + 1:02d}/**")
                    ctx.check(f"click Next: {lab} -> lab-{i + 1:02d}", f"/labs/lab-{i + 1:02d}/" in page.url)
            # walk back 12 -> 01 with Prev
            for i in range(12, 0, -1):
                lab = f"lab-{i:02d}"
                if f"/labs/{lab}/" not in page.url:
                    page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector("#nav-prev")
                if i > 1:
                    page.click("#nav-prev")
                    page.wait_for_url(f"**/labs/lab-{i - 1:02d}/**")
                    ctx.check(f"click Prev: {lab} -> lab-{i - 1:02d}", f"/labs/lab-{i - 1:02d}/" in page.url)
            # brand link back Home
            page.click(".top .brand")
            page.wait_for_timeout(600)
            ctx.check("brand link from Lab 01 returns to Course Home", "/labs/" not in page.url and page.url.endswith("/index.html"), page.url)

            # ---------- per-lab pages 10-12: lesson auto-load, widget presence, SA-hidden, checkpoint, theme ----------
            for lab in LABS:
                print(f"== {lab} page + lesson + theme")
                page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector(".lesson-frame")
                ctx.check(f"{lab}: lesson player iframe present", page.locator(".lesson-frame").count() == 1)
                want_lab_frame = 0 if lab == "lab-12" else 1
                ctx.check(f"{lab}: lab widget iframe {'absent (wrap page)' if lab == 'lab-12' else 'present'}",
                          page.locator(".lab-frame").count() == want_lab_frame)
                if lab == "lab-12":
                    href = page.locator(".handoff a").get_attribute("href")
                    ctx.check("lab12: handoff links back to Course Home (../../index.html)", href == "../../index.html", str(href))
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

                # theme sync: nav toggle -> lab page, player, part, (lab iframe for 10/11)
                page.evaluate("() => localStorage.setItem('site-theme','light')")
                page.reload(wait_until="load")
                page.wait_for_selector("#theme-toggle")
                page.click("#theme-toggle")
                page.wait_for_timeout(700)
                dark_lab = page.evaluate("() => document.documentElement.dataset.theme")
                want = ["/lessons/index.html", "/lessons/part-1/"] + (["/lab/index.html"] if lab != "lab-12" else [])
                fr = {n: frame_by_url(page, n) for n in want}
                themes = {n: (fr[n].evaluate("() => document.documentElement.dataset.theme") if fr[n] else None) for n in want}
                ctx.check(f"{lab}: theme dark on lab page + player + part" + (" + lab iframe" if lab != "lab-12" else ""),
                          dark_lab == "dark" and all(v == "dark" for v in themes.values()), f"page={dark_lab} {themes}")
                page.click("#theme-toggle")
                page.wait_for_timeout(400)
                light = page.evaluate("() => document.documentElement.dataset.theme")
                ctx.check(f"{lab}: toggles back to light", light == "light")

            # ---------- Lab 10 widget ----------
            print("== lab-10 browser lab widget (side-by-side Apply Global vs Apply Detailed)")
            page.goto(f"{base}/labs/lab-10/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab10: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab10: results rows start empty",
                      page.locator('#results tr[data-run="global"] td[data-m="legal"]').inner_text() == "—"
                      and page.locator('#results tr[data-run="detailed"] td[data-m="legal"]').inner_text() == "—")
            ctx.check("lab10: seed shows 3 overlaps, ILLEGAL",
                      page.locator("#ov").inner_text() == "3" and "ILLEGAL" in page.locator("#verdict").inner_text())
            page.click("#apply-global")
            page.wait_for_timeout(4200)   # 5 pack steps x 420ms + margins
            ctx.check("lab10: global row filled LEGAL disp 6 HPWL 32 + runtime",
                      page.locator('#results tr[data-run="global"] td[data-m="legal"]').inner_text() == "LEGAL"
                      and page.locator('#results tr[data-run="global"] td[data-m="disp"]').inner_text() == "6"
                      and page.locator('#results tr[data-run="global"] td[data-m="hpwl"]').inner_text() == "32"
                      and "µs" in page.locator('#results tr[data-run="global"] td[data-m="time"]').inner_text(),
                      " | ".join(page.locator(f'#results tr[data-run="global"] td[data-m="{m}"]').inner_text() for m in ["legal", "disp", "hpwl", "time"]))
            ctx.check("lab10: after Apply Global, verdict LEGAL, disp 6, HPWL 32, 0 overlaps",
                      "LEGAL" in page.locator("#verdict").inner_text() and page.locator("#disp").inner_text() == "6"
                      and page.locator("#hpwl").inner_text() == "32" and page.locator("#ov").inner_text() == "0",
                      f"{page.locator('#verdict').inner_text()}/{page.locator('#disp').inner_text()}/{page.locator('#hpwl').inner_text()}/{page.locator('#ov').inner_text()}")
            pos = page.evaluate("() => { const p = window.__lab.board.getPositions(); return [[p.A.x, p.A.y], [p.B.x, p.B.y], [p.C.x, p.C.y]]; }")
            ctx.check("lab10: golden global slots A(4,2) B(6,2) C(8,2)", pos == [[4, 2], [6, 2], [8, 2]], str(pos))
            ctx.check("lab10: run log has global lines", page.locator("#runlog li[data-run=global]").count() >= 5,
                      str(page.locator("#runlog li[data-run=global]").count()))
            page.click("#apply-detailed")
            page.wait_for_timeout(4200)   # 5 abacus steps x 420ms + margins
            ctx.check("lab10: detailed row filled LEGAL disp 4 HPWL 38 + runtime",
                      page.locator('#results tr[data-run="detailed"] td[data-m="legal"]').inner_text() == "LEGAL"
                      and page.locator('#results tr[data-run="detailed"] td[data-m="disp"]').inner_text() == "4"
                      and page.locator('#results tr[data-run="detailed"] td[data-m="hpwl"]').inner_text() == "38"
                      and "µs" in page.locator('#results tr[data-run="detailed"] td[data-m="time"]').inner_text(),
                      " | ".join(page.locator(f'#results tr[data-run="detailed"] td[data-m="{m}"]').inner_text() for m in ["legal", "disp", "hpwl", "time"]))
            pos = page.evaluate("() => { const p = window.__lab.board.getPositions(); return [[p.B.x, p.B.y], [p.C.x, p.C.y]]; }")
            ctx.check("lab10: golden detailed slots B(4,0) C(4,4)", pos == [[4, 0], [4, 4]], str(pos))
            ctx.check("lab10: both rows stay side by side (global row kept)",
                      page.locator('#results tr[data-run="global"] td[data-m="disp"]').inner_text() == "6")
            page.click("#reset")
            ctx.check("lab10: still 0/5 after Reset and rows cleared",
                      page.locator("#score").get_attribute("data-passed") == "0"
                      and page.locator('#results tr[data-run="global"] td[data-m="legal"]').inner_text() == "—")
            quiz(page, "pipe", "0")
            quiz(page, "det", "0")
            page.click("#apply-global")
            page.wait_for_timeout(4200)
            page.click("#apply-detailed")
            page.wait_for_timeout(4200)
            page.click("#check")
            ctx.check("lab10: Check passes 5/5 after quizzes + both Apply runs",
                      page.locator("#score").get_attribute("data-passed") == "5", page.locator("#score").get_attribute("data-passed"))

            # ---------- Lab 11 widget ----------
            print("== lab-11 browser lab widget (interactive benchmark results table)")
            page.goto(f"{base}/labs/lab-11/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab11: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab11: table shell = 4 instances x 3 methods, all empty",
                      page.locator("#bench tbody tr").count() == 12
                      and page.locator('#bench td[data-m="legal"]:has-text("—")').count() == 12)
            page.click("#run-bench")
            page.wait_for_timeout(5000)   # 12 jobs x 120ms + compute
            ctx.check("lab11: after Run benchmark all 8 pipeline rows filled",
                      page.locator('#bench tr[data-method="reference"]').count() == 4
                      and all(bench_cell(page, i, m, "legal") != "—"
                              for i in ["tiny_legal", "half_site", "macro_block", "macro_jam"] for m in ["global", "detailed"]))
            ctx.check("lab11: tiny_legal global LEGAL 6 / 32 with runtime",
                      bench_cell(page, "tiny_legal", "global", "legal") == "LEGAL"
                      and bench_cell(page, "tiny_legal", "global", "disp") == "6"
                      and bench_cell(page, "tiny_legal", "global", "hpwl") == "32"
                      and "µs" in bench_cell(page, "tiny_legal", "global", "time"))
            ctx.check("lab11: tiny_legal detailed LEGAL 4 / 38; reference 14 / 50",
                      bench_cell(page, "tiny_legal", "detailed", "legal") == "LEGAL"
                      and bench_cell(page, "tiny_legal", "detailed", "disp") == "4"
                      and bench_cell(page, "tiny_legal", "detailed", "hpwl") == "38"
                      and bench_cell(page, "tiny_legal", "reference", "disp") == "14"
                      and bench_cell(page, "tiny_legal", "reference", "hpwl") == "50")
            ctx.check("lab11: half_site detailed HPWL 13.5 LEGAL (tie instance)",
                      bench_cell(page, "half_site", "detailed", "legal") == "LEGAL"
                      and bench_cell(page, "half_site", "detailed", "hpwl") == "13.5")
            ctx.check("lab11: macro_block global 5/8 LEGAL, detailed 2/10 LEGAL",
                      bench_cell(page, "macro_block", "global", "disp") == "5"
                      and bench_cell(page, "macro_block", "global", "hpwl") == "8"
                      and bench_cell(page, "macro_block", "detailed", "disp") == "2"
                      and bench_cell(page, "macro_block", "detailed", "hpwl") == "10")
            ctx.check("lab11: macro_jam global ILLEGAL (1), detailed LEGAL 2/14, reference disp 1",
                      bench_cell(page, "macro_jam", "global", "legal") == "ILLEGAL (1)"
                      and bench_cell(page, "macro_jam", "detailed", "legal") == "LEGAL"
                      and bench_cell(page, "macro_jam", "detailed", "disp") == "2"
                      and bench_cell(page, "macro_jam", "detailed", "hpwl") == "14"
                      and bench_cell(page, "macro_jam", "reference", "disp") == "1")
            ctx.check("lab11: instances without a reference show — on the reference row",
                      bench_cell(page, "half_site", "reference", "legal") == "—"
                      and bench_cell(page, "macro_block", "reference", "legal") == "—")
            # instance buttons + preview on the board
            page.click(".btn.inst[data-inst=macro_jam]")
            page.wait_for_timeout(200)
            ctx.check("lab11: macro_jam on the board (instname + 1 overlap ILLEGAL)",
                      page.locator("#instname").inner_text() == "macro_jam" and page.locator("#ov").inner_text() == "1"
                      and "ILLEGAL" in page.locator("#verdict").inner_text())
            page.select_option("#preview", "detailed")
            page.wait_for_timeout(200)
            mpos = page.evaluate("() => { const p = window.__lab.board.getPositions(); return [p.M.x, p.M.y]; }")
            ctx.check("lab11: preview detailed puts M at (6,2) — LEGAL, disp 2",
                      mpos == [6, 2] and "LEGAL" in page.locator("#verdict").inner_text()
                      and page.locator("#disp").inner_text() == "2", f"{mpos}")
            page.click("#reset")
            ctx.check("lab11: Reset -> 0/5 and table empty again",
                      page.locator("#score").get_attribute("data-passed") == "0"
                      and page.locator('#bench td[data-m="legal"]:has-text("—")').count() == 12)
            quiz(page, "metrics", "0")
            quiz(page, "jam", "0")
            page.click("#run-bench")
            page.wait_for_timeout(5000)
            page.click("#check")
            ctx.check("lab11: Check passes 5/5 after quizzes + Run benchmark",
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
        print("BATCH4: FAIL")
        for n, ok, d in ctx.checks:
            if not ok:
                print(f"  FAIL {n}: {d}")
        return 1
    print("BATCH4: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
