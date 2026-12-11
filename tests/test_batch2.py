#!/usr/bin/env python3
"""Batch-2 end-to-end test (Labs 04-06) in Chromium. Run from the repo root after building:

  python3 tools/build_site.py && python3 tools/build_lessons.py && python3 tests/test_batch2.py

Checks, across docs/index.html, the three new lab pages, their lesson players/parts and the three
browser-lab widgets:
  - 0 console errors / 0 page errors everywhere
  - landing: all 12 labs Active (batch 4 flipped 10-12; test_batch4.py owns the full-chain check)
  - Prev/Next nav: Lab 03 -> Lab 04 -> Lab 05 -> Lab 06 -> Lab 07 links; Prev chain back to Lab 03
  - each lab page: lesson player iframe auto-loads Part 1; lab iframe present
  - engine v5.5: SA thermometer + side panel hidden in the "Your try" sandbox, floor + counter stay
  - pre-reveal Pause & Predict checkpoint: auto-pauses, card centered inside the stage (no bottom
    clipping), unanswered option labels carry no accent markup (**/!!/##), answering dismisses and
    auto-resumes cleanly
  - Light/Dark toggle on the lab page syncs to nav, lesson player iframe, part iframe and lab iframe
  - Lab 04 widget: 0/5 on load and after Reset; Snap all fills the 6-row snap table, all-cell L1 4.4 /
    movable-only 3.8, 3 overlaps, verdict ILLEGAL; prefix stepper walks 0,0,1,3,3,3(,3) via Next/Prev;
    quiz answers (2, 4) + Check pass all 5
  - Lab 05 widget: 0/5 on load and after Reset; Apply overlap removal animates the push-right
    (cursor log), verdict flips LEGAL, disp 6, HPWL 32, A(4,2) B(6,2) C(8,2); quiz (3, 8) + Check pass all 5
  - Lab 06 widget: 0/5 on load and after Reset; Apply Abacus -> disp 4, HPWL 38, LEGAL, B(4,0) C(4,4);
    the collapsible step-trace table opens with 15 candidate rows (5 cells x 3 rows) and chosen
    markers; NO lambda slider on the page; quiz (order, tie) + Check pass all 5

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

LABS = ["lab-04", "lab-05", "lab-06"]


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


def main():
    if not (DOCS / "labs" / "lab-06" / "index.html").exists():
        print("docs/labs/lab-06 missing — run tools/build_site.py + tools/build_lessons.py first")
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

            # ---------- nav Prev/Next across labs 03-07 ----------
            print("== Prev/Next navigation (03 -> 07)")
            page.goto(f"{base}/labs/lab-03/index.html", wait_until="load")
            for lab, want_next in [("lab-03", "lab-04"), ("lab-04", "lab-05"), ("lab-05", "lab-06"), ("lab-06", "lab-07")]:
                if f"/labs/{lab}/" not in page.url:
                    page.goto(f"{base}/labs/{lab}/index.html", wait_until="load")
                page.wait_for_selector("#nav-next")
                next_href = page.locator("#nav-next").get_attribute("href")
                ctx.check(f"{lab}: next -> {want_next}", next_href and want_next in next_href, str(next_href))
                prev_href = page.locator("#nav-prev").get_attribute("href")
                ctx.check(f"{lab}: prev enabled", page.locator("#nav-prev").get_attribute("aria-disabled") != "true" and prev_href,
                          str(prev_href))
                if lab == "lab-03":
                    page.click("#nav-next"); page.wait_for_url("**/labs/lab-04/**")
                    ctx.check("click Next from Lab 03 lands on Lab 04", "/labs/lab-04/" in page.url)
                    page.click("#nav-prev"); page.wait_for_url("**/labs/lab-03/**")
                    ctx.check("click Prev from Lab 04 lands on Lab 03", "/labs/lab-03/" in page.url)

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

            # ---------- Lab 04 widget ----------
            print("== lab-04 browser lab widget (greedy snap)")
            page.goto(f"{base}/labs/lab-04/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab04: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab04: stepper starts at 0 overlaps", page.locator("#step-read").get_attribute("data-ov") == "0")
            seq = page.evaluate("() => window.__lab.prefixOverlaps()")
            ctx.check("lab04: prefix overlap sequence starts 0,0,1,3,3,3", seq[:6] == [0, 0, 1, 3, 3, 3], str(seq))
            # step Next to the end, collecting the overlap readout
            ovs = [page.locator("#step-read").get_attribute("data-ov")]
            for _ in range(6):
                page.click("#step-next")
                ovs.append(page.locator("#step-read").get_attribute("data-ov"))
            ctx.check("lab04: Next walks the stepper 0,0,1,3,3,3,3", ovs == ["0", "0", "1", "3", "3", "3", "3"], str(ovs))
            page.click("#step-prev")
            ctx.check("lab04: Prev steps back (overlaps 3 at step 5)",
                      page.locator("#step-read").get_attribute("data-ov") == "3" and page.locator("#step-read").get_attribute("data-step") == "5")
            page.click("#reset")
            ctx.check("lab04: still 0/5 after Reset, stepper back at 0",
                      page.locator("#score").get_attribute("data-passed") == "0" and page.locator("#step-read").get_attribute("data-step") == "0")
            # Snap all
            page.click("#snapall")
            page.wait_for_timeout(200)
            ctx.check("lab04: Snap all fills the 6-row per-cell snap table", page.locator("#snaptable tbody tr").count() == 6)
            ctx.check("lab04: all-cell L1 = 4.4, movable-only = 3.8, overlaps = 3, verdict ILLEGAL",
                      page.locator("#disp-all").inner_text() == "4.4" and page.locator("#disp-mov").inner_text() == "3.8"
                      and page.locator("#ov").inner_text() == "3" and "ILLEGAL" in page.locator("#verdict").inner_text(),
                      f"{page.locator('#disp-all').inner_text()}/{page.locator('#disp-mov').inner_text()}/{page.locator('#ov').inner_text()}/{page.locator('#verdict').inner_text()}")
            ctx.check("lab04: snapped board shows A(4,2) B(4,2) C(5,2)",
                      page.evaluate("() => { const p = window.__lab.board.getPositions(); return [p.A.x, p.A.y, p.B.x, p.B.y, p.C.x, p.C.y].join(','); }") == "4,2,4,2,5,2")
            # quizzes + Check -> all 5
            page.evaluate("() => { const r = document.querySelector('.quiz input[name=\"quiz-tie25\"][value=\"2\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.evaluate("() => { const r = document.querySelector('.quiz input[name=\"quiz-tie35\"][value=\"4\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.click("#check")
            ctx.check("lab04: Check passes 5/5 after Snap all + both tie answers",
                      page.locator("#score").get_attribute("data-passed") == "5", page.locator("#score").get_attribute("data-passed"))

            # ---------- Lab 05 widget ----------
            print("== lab-05 browser lab widget (overlap removal)")
            page.goto(f"{base}/labs/lab-05/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab05: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab05: seed shows 3 overlaps, ILLEGAL",
                      page.locator("#ov").inner_text() == "3" and "ILLEGAL" in page.locator("#verdict").inner_text())
            page.click("#reset")
            ctx.check("lab05: still 0/5 after Reset", page.locator("#score").get_attribute("data-passed") == "0")
            page.click("#apply")
            page.wait_for_timeout(2200)   # push-right animation: 3 steps x 450 ms
            ctx.check("lab05: after Apply, verdict LEGAL, disp 6, HPWL 32",
                      "LEGAL" in page.locator("#verdict").inner_text() and page.locator("#disp").inner_text() == "6"
                      and page.locator("#hpwl").inner_text() == "32" and page.locator("#ov").inner_text() == "0",
                      f"{page.locator('#verdict').inner_text()}/{page.locator('#disp').inner_text()}/{page.locator('#hpwl').inner_text()}/{page.locator('#ov').inner_text()}")
            pos = page.evaluate("() => { const p = window.__lab.board.getPositions(); return [[p.A.x, p.A.y], [p.B.x, p.B.y], [p.C.x, p.C.y]]; }")
            ctx.check("lab05: golden cursor pack A(4,2) B(6,2) C(8,2)", pos == [[4, 2], [6, 2], [8, 2]], str(pos))
            ctx.check("lab05: cursor pack log written", page.locator("#packlog li").count() >= 4)
            page.evaluate("() => { const r = document.querySelector('.quiz input[name=\"quiz-pairs\"][value=\"3\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.evaluate("() => { const r = document.querySelector('.quiz input[name=\"quiz-cursor\"][value=\"8\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.click("#check")
            ctx.check("lab05: Check passes 5/5 after Apply + both quiz answers",
                      page.locator("#score").get_attribute("data-passed") == "5", page.locator("#score").get_attribute("data-passed"))

            # ---------- Lab 06 widget ----------
            print("== lab-06 browser lab widget (Abacus)")
            page.goto(f"{base}/labs/lab-06/lab/index.html", wait_until="load")
            page.wait_for_selector("#score")
            ctx.check("lab06: 0/5 passed on load (anti-gaming)", page.locator("#score").get_attribute("data-passed") == "0")
            ctx.check("lab06: no lambda slider on the page (Lab 09 owns it)",
                      page.locator("input[type=range]").count() == 0 and page.locator("#trace").count() == 1)
            page.click("#reset")
            ctx.check("lab06: still 0/5 after Reset", page.locator("#score").get_attribute("data-passed") == "0")
            page.click("#apply")
            page.wait_for_timeout(300)
            ctx.check("lab06: after Apply Abacus, LEGAL, disp 4, HPWL 38",
                      "LEGAL" in page.locator("#verdict").inner_text() and page.locator("#disp").inner_text() == "4"
                      and page.locator("#hpwl").inner_text() == "38" and page.locator("#ov").inner_text() == "0",
                      f"{page.locator('#verdict').inner_text()}/{page.locator('#disp').inner_text()}/{page.locator('#hpwl').inner_text()}/{page.locator('#ov').inner_text()}")
            pos = page.evaluate("() => { const p = window.__lab.board.getPositions(); return [[p.B.x, p.B.y], [p.C.x, p.C.y]]; }")
            ctx.check("lab06: golden B(4,0), C(4,4)", pos == [[4, 0], [4, 4]], str(pos))
            ctx.check("lab06: step-trace table auto-opens (collapsible details)",
                      page.evaluate("() => document.getElementById('trace').open") is True)
            n_tr = page.locator("#tracetable tbody tr").count()
            n_chosen = page.locator("#tracetable tbody tr[data-chosen]").count()
            ctx.check("lab06: trace table has 15 candidate rows (5 cells x 3 rows), 5 chosen",
                      n_tr == 15 and n_chosen == 5, f"tr={n_tr} chosen={n_chosen}")
            order = page.evaluate("() => window.__lab.abacusTrace().order.join(',')")
            ctx.check("lab06: processing order E,A,B,C,F (increasing original x)", order == "E,A,B,C,F", order)
            page.evaluate("() => { const r = document.querySelector('.quiz input[name=\"quiz-order\"][value=\"0\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.evaluate("() => { const r = document.querySelector('.quiz input[name=\"quiz-tie\"][value=\"1\"]'); r.checked = true; r.dispatchEvent(new Event('change')); }")
            page.click("#check")
            ctx.check("lab06: Check passes 5/5 after Apply Abacus + both quiz answers",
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
        print("BATCH2: FAIL")
        for n, ok, d in ctx.checks:
            if not ok:
                print(f"  FAIL {n}: {d}")
        return 1
    print("BATCH2: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
