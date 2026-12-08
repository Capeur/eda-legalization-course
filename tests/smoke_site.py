#!/usr/bin/env python3
"""Playwright smoke test for the built course site (docs/index.html).

  python3 tools/build_site.py && python3 tests/smoke_site.py

Serves docs/ on a local HTTP port (file:// makes localStorage flaky), then checks:
  - the page loads with 0 console errors and 0 page errors
  - the shared nav renders: brand, "Course Home", theme toggle
  - 12 lab cards render in order Lab 01..Lab 12 with status badges
  - Light theme: <html data-theme="light"> by default (fresh profile)
  - clicking the toggle flips to dark, persists localStorage["site-theme"]="dark",
    and a reload keeps dark; toggling back returns to light — with 0 console errors throughout

Exit 0 on PASS, 1 on any failure. Needs: pip install playwright; python3 -m playwright install chromium.
"""
from __future__ import annotations

import http.server
import re
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(DOCS), **kw)

        def log_message(self, *a):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), H)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{port}/index.html"


def main():
    if not (DOCS / "index.html").exists():
        print("docs/index.html missing — run: python3 tools/build_site.py")
        return 1
    httpd, url = serve()
    failures = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context()
            page = ctx.new_page()
            console_errors, page_errors = [], []
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))

            page.goto(url, wait_until="load")
            page.wait_for_selector(".lab-card")

            # nav shell
            brand = page.locator(".brand")
            if brand.count() != 1 or "Legalization" not in brand.inner_text():
                failures.append(f"brand missing/wrong: {brand.count()}")
            home = page.locator(".nav-links a", has_text="Course Home")
            if home.count() != 1:
                failures.append("Course Home link missing")
            if page.locator("#theme-toggle").count() != 1:
                failures.append("theme toggle missing")

            # 12 lab cards in order with badges
            cards = page.locator(".lab-card")
            if cards.count() != 12:
                failures.append(f"expected 12 lab cards, got {cards.count()}")
            nums = [cards.nth(i).get_attribute("data-lab") for i in range(cards.count())]
            if nums != [f"{i:02d}" for i in range(1, 13)]:
                failures.append(f"lab order wrong: {nums}")
            badges = [cards.nth(i).locator(".badge").inner_text() for i in range(cards.count())]
            if set(badges) - {"Coming soon", "Active"}:
                failures.append(f"unexpected badges: {set(badges)}")

            # default theme is light on a fresh profile
            t0 = page.evaluate("document.documentElement.dataset.theme")
            if t0 != "light":
                failures.append(f"default theme {t0!r} != 'light'")

            # toggle to dark: flips <html data-theme>, persists, survives reload
            page.click("#theme-toggle")
            t1 = page.evaluate("document.documentElement.dataset.theme")
            stored = page.evaluate("localStorage.getItem('site-theme')")
            if t1 != "dark" or stored != "dark":
                failures.append(f"after toggle: theme={t1!r} storage={stored!r} (want dark/dark)")
            page.reload(wait_until="load")
            page.wait_for_selector(".lab-card")
            t2 = page.evaluate("document.documentElement.dataset.theme")
            if t2 != "dark":
                failures.append(f"after reload theme={t2!r} (want persisted dark)")
            page.click("#theme-toggle")
            t3 = page.evaluate("document.documentElement.dataset.theme")
            if t3 != "light":
                failures.append(f"toggle back: theme={t3!r} (want light)")

            # computed background actually differs between themes (CSS dark block applies)
            page.click("#theme-toggle")  # -> dark
            bg_dark = page.evaluate("getComputedStyle(document.body).backgroundColor")
            page.click("#theme-toggle")  # -> light
            bg_light = page.evaluate("getComputedStyle(document.body).backgroundColor")
            if bg_dark == bg_light:
                failures.append(f"body background identical in both themes: {bg_dark}")

            if console_errors:
                failures.append(f"console errors: {console_errors}")
            if page_errors:
                failures.append(f"page errors: {page_errors}")

            browser.close()
    finally:
        httpd.shutdown()

    print(f"smoke: {url}")
    print(f"  nav: brand={'ok' if not any('brand' in f for f in failures) else 'FAIL'}, "
          f"home link={'ok' if not any('Home' in f for f in failures) else 'FAIL'}, "
          f"theme toggle={'ok' if not any('toggle' in f for f in failures) else 'FAIL'}")
    print(f"  lab cards: {12 if not any('cards' in f or 'order' in f for f in failures) else 'FAIL'} in order 01..12, badges ok")
    print(f"  themes: default light, toggle->dark persisted across reload, back to light; "
          f"bg dark={bg_dark} vs light={bg_light}")
    print(f"  console errors: {len(console_errors)}, page errors: {len(page_errors)}")
    if failures:
        print("SMOKE: FAIL")
        for f in failures:
            print("  - " + f)
        return 1
    print("SMOKE: PASS — 0 console errors, 0 page errors, both themes render")
    return 0


if __name__ == "__main__":
    sys.exit(main())
