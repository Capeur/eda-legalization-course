#!/usr/bin/env python3
"""Build the eda-legalization-course GitHub Pages site (docs/) from the course map + lab status.

  python3 tools/build_site.py [--map PATH] [--status PATH] [--out DIR]

The lab list is parsed from the course-level CURRICULUM_MAP.md "Lab sequence at a glance" table
(default: ../../tools/legalization-synthesis/CURRICULUM_MAP.md inside this workspace, falling back to
the vendored tools/CURRICULUM_MAP.md so the repo builds standalone). Per-lab build status comes from
tools/labs-status.json ("active" | "coming-soon").

Output layout (EN-first; /fr/ and /zh/ are added later as docs/fr/, docs/zh/ without restructuring —
nav.js picks the language from the URL path and course-data.js carries per-language i18n buckets):

  docs/index.html                  course landing page: hero + the 12 labs in order with status badges
  docs/assets/site.css             shared theme (light default, dark via [data-theme="dark"] + prefers-color-scheme)
  docs/assets/course-data.js       generated lab list + i18n (window.COURSE_DATA)
  docs/assets/nav.js               shared top navigation shell (Course Home, Prev/Next lab, Light/Dark toggle
                                   persisted in localStorage["site-theme"], synced via the "storage" event)
  docs/assets/legalization-core.js copy of shared/legalization-core.js (the canonical engine, bugs fixed)
  docs/labs/lab-NN/index.html      lab landing page, rendered from tools/lab-pages/lab-NN.json
  docs/labs/lab-NN/lessons/...     animated lessons (built by tools/build_lessons.py)
  docs/labs/lab-NN/lab/...         interactive browser lab, copied from lab-src/lab-NN/ (labs 02, 03)

Every lab page includes the shared assets, sets window.COURSE_BASE = "../../" and <body data-lab="NN">
so the nav fills Prev/Next lab links.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_MAP = ROOT.parent / "tools" / "legalization-synthesis" / "CURRICULUM_MAP.md"
VENDORED_MAP = ROOT / "tools" / "CURRICULUM_MAP.md"

I18N_EN = {
    "courseTitle": "Legalization for EDA",
    "tagline": "From floating global-placement coordinates to legal cells on the site/row grid — 12 labs, one running chip.",
    "prereq": "Prerequisite: learn_placement (global placement). Read this course after it.",
    "home": "Course Home",
    "prevLab": "← Prev lab",
    "nextLab": "Next lab →",
    "themeDark": "Dark",
    "themeLight": "Light",
    "statusActive": "Active",
    "statusSoon": "Coming soon",
    "labsHeading": "The 12 labs",
    "labsSub": "One idea per lab, in order. Boundaries come from the course CURRICULUM_MAP.",
    "conceptLabel": "Owns",
    "footerNote": "eda-legalization-course — lessons-only GitHub Pages build. Canonical engine: shared/legalization-core.js (Node/Python parity: 0 DELTA).",
    "langName": "English",
}

THEME_BOOTSTRAP = """(function () {
  var KEY = "site-theme", root = document.documentElement;
  function sysDark() { return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches; }
  var t = null; try { t = localStorage.getItem(KEY); } catch (e) {}
  root.dataset.theme = (t === "dark" || t === "light") ? t : (sysDark() ? "dark" : "light");
})();"""

SITE_CSS = """/* eda-legalization-course shared theme. Tokens match the course platform (platform/assets/site.css). */
:root {
  --bg: #f3efe6; --surface: #fffdf8; --surface2: #efe8db; --ink: #1c2421; --muted: #5c675f;
  --accent: #0f6b5c; --accent-hover: #0b5347; --accent-soft: #d7efe8; --line: #d5cdc0;
  --ok: #1f7a4c; --ok-bg: #e4f5eb; --err: #a33b3b; --err-bg: #f8e6e6;
  --radius: 12px; --shadow: 0 10px 30px rgba(28, 36, 33, 0.06);
  --font: "Source Sans 3", "Segoe UI", sans-serif;
  --display: "Fraunces", Georgia, serif;
  --mono: "IBM Plex Mono", ui-monospace, monospace;
  --max: 1000px;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #12100c; --surface: #1b1915; --surface2: #26231d; --ink: #ece7dc; --muted: #a8a294;
    --accent: #4ec3ae; --accent-hover: #6fd4c1; --accent-soft: #1d3a34; --line: #37332b;
    --ok: #5fce93; --ok-bg: #16301f; --err: #ef8f8f; --err-bg: #3a1f1f;
    --shadow: 0 10px 30px rgba(0, 0, 0, 0.35); color-scheme: dark;
  }
}
:root[data-theme="dark"] {
  --bg: #12100c; --surface: #1b1915; --surface2: #26231d; --ink: #ece7dc; --muted: #a8a294;
  --accent: #4ec3ae; --accent-hover: #6fd4c1; --accent-soft: #1d3a34; --line: #37332b;
  --ok: #5fce93; --ok-bg: #16301f; --err: #ef8f8f; --err-bg: #3a1f1f;
  --shadow: 0 10px 30px rgba(0, 0, 0, 0.35); color-scheme: dark;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; background: var(--bg); }
body { margin: 0; background: var(--bg); color: var(--ink); font: 17px/1.6 var(--font); }
a { color: var(--accent); }
a:hover { color: var(--accent-hover); }
.wrap { max-width: var(--max); margin: 0 auto; padding: 0 16px; }

/* shared top navigation */
.top { border-bottom: 1px solid var(--line); background: var(--surface); position: sticky; top: 0; z-index: 5; }
.top .wrap { display: flex; flex-wrap: wrap; gap: 0.25rem 1.25rem; align-items: center; justify-content: space-between; padding-top: 0.6rem; padding-bottom: 0.6rem; }
.brand { font-family: var(--display); font-weight: 700; font-size: 1.15rem; color: var(--ink); text-decoration: none; }
.brand:hover { color: var(--accent); }
.nav-links { display: flex; flex-wrap: wrap; gap: 0.25rem 1rem; align-items: center; }
.nav-links a { color: var(--muted); text-decoration: none; font-size: 0.95rem; }
.nav-links a:hover { color: var(--accent); }
.nav-links a[aria-disabled="true"] { opacity: 0.45; pointer-events: none; }
.theme-toggle { font: inherit; font-size: 0.92rem; color: var(--muted); background: var(--surface); border: 1px solid var(--line); border-radius: 999px; padding: 0 0.7rem; height: 2rem; cursor: pointer; }
.theme-toggle:hover { border-color: var(--accent); color: var(--accent); }

/* landing hero + lab grid */
.hero { padding: 2.6rem 0 1.4rem; }
.hero h1 { font-family: var(--display); font-size: 2.3rem; margin: 0 0 0.5rem; }
.hero .lede { font-size: 1.1rem; color: var(--muted); max-width: 46rem; margin: 0 0 0.6rem; }
.hero .prereq { font-size: 0.95rem; color: var(--muted); }
.labs { padding-bottom: 3rem; }
.labs h2 { font-family: var(--display); font-size: 1.5rem; margin: 1.2rem 0 0.2rem; }
.labs .sub { color: var(--muted); margin: 0 0 1.2rem; }
.lab-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; list-style: none; margin: 0; padding: 0; }
.lab-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); padding: 0.9rem 1rem; display: flex; flex-direction: column; gap: 0.35rem; }
.lab-card .num { font-family: var(--mono); font-size: 0.8rem; color: var(--muted); }
.lab-card h3 { margin: 0; font-size: 1.05rem; font-family: var(--display); }
.lab-card h3 a { color: var(--ink); text-decoration: none; }
.lab-card h3 a:hover { color: var(--accent); }
.lab-card .concept { margin: 0; font-size: 0.92rem; color: var(--muted); flex: 1; }
.badge { align-self: flex-start; font-size: 0.78rem; font-weight: 700; border-radius: 999px; padding: 0.1rem 0.6rem; }
.badge.active { color: var(--ok); background: var(--ok-bg); }
.badge.soon { color: var(--muted); background: var(--surface2); }
footer.site { border-top: 1px solid var(--line); background: var(--surface); padding: 1.2rem 0 2rem; color: var(--muted); font-size: 0.9rem; }
"""

NAV_JS = """/* nav.js — shared navigation shell for every page of eda-legalization-course.
 * Pages set window.COURSE_BASE (relative path to docs/, e.g. "./" or "../../") and may set
 * <body data-lab="02">. The lab list + i18n come from assets/course-data.js (window.COURSE_DATA).
 * Language is picked from the URL path (/fr/ -> "fr"); i18n buckets fall back to "en", so /fr/ and
 * /zh/ pages can be added later without restructuring. Theme: localStorage["site-theme"], applied
 * early by the inline bootstrap in <head>, toggled here, synced across same-origin pages (and later
 * into the lesson iframes) via the "storage" event. */
(function () {
  "use strict";
  var KEY = "site-theme";
  var DATA = window.COURSE_DATA || { labs: [], i18n: { en: {} } };
  var path = location.pathname;
  var m = path.match(/\\/(fr|zh)\\//);
  var lang = m ? m[1] : "en";
  var T = (DATA.i18n && (DATA.i18n[lang] || DATA.i18n.en)) || {};
  var BASE = window.COURSE_BASE || "./";
  var cur = document.body && document.body.dataset ? document.body.dataset.lab : null;

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) { if (k === "class") e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    if (text != null) e.textContent = text;
    return e;
  }

  function build() {
    var header = document.getElementById("site-top");
    if (!header) return;
    var wrap = header.querySelector(".wrap") || header.appendChild(el("div", { class: "wrap" }));
    wrap.textContent = "";
    var brand = el("a", { class: "brand", href: BASE + "index.html" }, T.courseTitle || "Legalization for EDA");
    var nav = el("nav", { class: "nav-links", "aria-label": "Course" });
    nav.appendChild(el("a", { href: BASE + "index.html" }, T.home || "Course Home"));
    var idx = cur ? DATA.labs.findIndex(function (l) { return l.id === cur; }) : -1;
    var prev = idx > 0 ? DATA.labs[idx - 1] : null;
    var next = idx >= 0 && idx < DATA.labs.length - 1 ? DATA.labs[idx + 1] : null;
    var p = el("a", { id: "nav-prev", href: prev ? BASE + prev.href : "#" }, T.prevLab || "← Prev lab");
    var n = el("a", { id: "nav-next", href: next ? BASE + next.href : "#" }, T.nextLab || "Next lab →");
    if (!prev) p.setAttribute("aria-disabled", "true");
    if (!next) n.setAttribute("aria-disabled", "true");
    nav.appendChild(p); nav.appendChild(n);
    var btn = el("button", { class: "theme-toggle", id: "theme-toggle", type: "button",
      "data-light": T.themeLight || "Light", "data-dark": T.themeDark || "Dark" });
    nav.appendChild(btn);
    wrap.appendChild(brand); wrap.appendChild(nav);
    wireTheme(btn);
  }

  function sysDark() { return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches; }
  function apply(t, btn) {
    document.documentElement.dataset.theme = t;
    if (btn) btn.textContent = t === "dark" ? btn.dataset.light : btn.dataset.dark;
  }
  function wireTheme(btn) {
    apply(document.documentElement.dataset.theme === "dark" ? "dark" : "light", btn);
    btn.addEventListener("click", function () {
      var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      try { localStorage.setItem(KEY, next); } catch (e) {}
      apply(next, btn); // the storage event flips the same-origin iframes; this page flips here
    });
    window.addEventListener("storage", function (e) {
      if (e.key !== KEY) return;
      var v = e.newValue;
      apply(v === "dark" || v === "light" ? v : (sysDark() ? "dark" : "light"), btn);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build);
  else build();
})();
"""


def parse_map(map_path: Path):
    """Parse the 'Lab sequence at a glance' table of CURRICULUM_MAP.md -> list of lab dicts."""
    text = map_path.read_text(encoding="utf-8")
    section = re.search(r"## Lab sequence at a glance\n(.*?)\n---", text, re.S)
    if not section:
        raise SystemExit(f"no 'Lab sequence at a glance' table in {map_path}")
    labs = []
    for line in section.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("| Lab") or set(line.replace("|", "").strip()) <= {"-", " "}:
            continue
        cells = [c.strip() for c in line.split("|")]
        # ['', lab, title (module · tool), concept, widgets, handoff, '']
        lab_id = cells[1]
        title_cell = cells[2]
        concept = cells[3]
        m = re.match(r"(.+?) \((.+)\)", title_cell)
        title, meta = (m.group(1), m.group(2)) if m else (title_cell, "")
        parts = [p.strip().strip("`") for p in meta.split("·")]
        module, tool = (parts + ["", ""])[:2]
        labs.append({
            "id": lab_id,
            "num": int(lab_id),
            "title": title,
            "module": module,
            "tool": tool,
            "concept": concept,
            "href": f"labs/lab-{lab_id}/",
        })
    if len(labs) != 12:
        raise SystemExit(f"expected 12 labs in {map_path}, got {len(labs)}")
    labs.sort(key=lambda l: l["num"])
    return labs


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


LAB_PAGE_CSS = """
/* lab landing page */
.lab-hero { padding: 2rem 0 1rem; }
.lab-hero .crumb { font-family: var(--mono); font-size: 0.85rem; color: var(--muted); }
.lab-hero h1 { font-family: var(--display); font-size: 2rem; margin: 0.2rem 0 0.4rem; }
.lab-hero .lede { color: var(--muted); max-width: 46rem; margin: 0 0 0.5rem; }
.bridge { border-left: 3px solid var(--accent); background: var(--accent-soft); padding: 0.6rem 1rem; border-radius: 0 var(--radius) var(--radius) 0; margin: 0.8rem 0; max-width: 46rem; }
.bridge .lbl, .handoff .lbl { font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); display: block; }
.panel { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); margin: 1.2rem 0; overflow: hidden; }
.panel > .panel-head { padding: 0.7rem 1rem; border-bottom: 1px solid var(--line); font-weight: 700; display: flex; justify-content: space-between; gap: 1rem; align-items: baseline; }
.panel > .panel-head .sub { font-weight: 400; color: var(--muted); font-size: 0.9rem; }
.panel iframe { display: block; width: 100%; border: 0; }
.panel .lesson-frame { height: 560px; }
.panel .lab-frame { height: 780px; }
.handoff { border-left: 3px solid var(--accent); background: var(--accent-soft); padding: 0.6rem 1rem; border-radius: 0 var(--radius) var(--radius) 0; margin: 1rem 0 2.5rem; max-width: 46rem; }
.handoff a { font-weight: 700; }
"""

LAB_PAGE_TMPL = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — {course}</title>
  <script>{bootstrap}</script>
  <link rel="stylesheet" href="../../assets/site.css">
  <style>{lab_css}</style>
  <script>window.COURSE_BASE = "../../";</script>
  <script src="../../assets/course-data.js"></script>
  <script src="../../assets/nav.js" defer></script>
</head>
<body data-lab="{lab_id}">
  <header class="top" id="site-top"></header>
  <main class="wrap">
    <section class="lab-hero">
      <span class="crumb">Lab {lab_id} · {module} · {tool}</span>
      <h1>{title}</h1>
      <p class="lede">{concept}</p>
      <p class="bridge"><span class="lbl">From the previous lab</span>{bridge}</p>
    </section>
    <section class="panel">
      <div class="panel-head"><span>Animated lesson{parts_note}</span><span class="sub">silent draft voice — word timings estimated</span></div>
      <iframe class="lesson-frame" src="lessons/index.html" title="Animated lesson — Lab {lab_id}"></iframe>
    </section>
{lab_section}
    <p class="handoff"><span class="lbl">Handoff</span>{handoff} {handoff_link}</p>
  </main>
  <footer class="site"><div class="wrap">{footer}</div></footer>
</body>
</html>
"""


def render_lab_pages(out: Path, labs):
    """Render docs/labs/lab-NN/index.html from tools/lab-pages/lab-NN.json + copy lab-src widgets."""
    pages_dir = ROOT / "tools" / "lab-pages"
    lab_src = ROOT / "lab-src"
    by_id = {l["id"]: l for l in labs}
    for pf in sorted(pages_dir.glob("lab-*.json")) if pages_dir.exists() else []:
        desc = json.loads(pf.read_text(encoding="utf-8"))
        lab = by_id[desc["id"]]
        lab_dir = out / "labs" / f"lab-{lab['id']}"
        lab_dir.mkdir(parents=True, exist_ok=True)
        next_lab = by_id.get(f"{int(lab['id']) + 1:02d}")
        lab_section = ""
        if desc.get("lab_widget"):
            lab_section = (
                '    <section class="panel">\n'
                f'      <div class="panel-head"><span>{esc(desc["lab_widget"])}</span>'
                '<span class="sub">powered by assets/legalization-core.js</span></div>\n'
                '      <iframe class="lab-frame" src="lab/index.html" title="Browser lab"></iframe>\n'
                '    </section>\n'
            )
        if next_lab:
            handoff_link = f'<a href="../lab-{next_lab["id"]}/">Open Lab {next_lab["id"]} →</a>'
        else:
            handoff_link = '<a href="../../index.html">Back to Course Home →</a>'
        html = LAB_PAGE_TMPL.format(
            title=esc(lab["title"]), course=esc(I18N_EN["courseTitle"]), bootstrap=THEME_BOOTSTRAP,
            lab_css=LAB_PAGE_CSS, lab_id=lab["id"], module=esc(lab["module"]), tool=esc(lab["tool"]),
            concept=esc(lab["concept"]), bridge=esc(desc.get("bridge", "")),
            parts_note=f' — {desc["lesson_parts"]} part(s)' if desc.get("lesson_parts") else "",
            lab_section=lab_section,
            handoff=esc(desc.get("handoff", "")),
            handoff_link=handoff_link,
            footer=esc(I18N_EN["footerNote"]),
        )
        (lab_dir / "index.html").write_text(html, encoding="utf-8")
        src = lab_src / f"lab-{lab['id']}"
        if src.exists():
            import shutil
            dst = lab_dir / "lab"
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
        print(f"  lab page: docs/labs/lab-{lab['id']}/index.html"
              + (" + lab widget" if src.exists() else ""))


def build(map_path: Path, status_path: Path, out: Path):
    labs = parse_map(map_path)
    status = json.loads(status_path.read_text(encoding="utf-8"))["labs"]
    for lab in labs:
        lab["status"] = status.get(lab["id"], "coming-soon")

    data = {
        "course": "learn_legalization",
        "lang": "en",
        "labs": labs,
        "i18n": {"en": I18N_EN},  # fr/zh buckets are added here later; nav.js falls back to en
    }
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "site.css").write_text(SITE_CSS, encoding="utf-8")
    (assets / "nav.js").write_text(NAV_JS, encoding="utf-8")
    (assets / "course-data.js").write_text(
        "window.COURSE_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8"
    )
    # the canonical engine ships with the site so the browser labs run the fixed core
    import shutil
    shutil.copyfile(ROOT / "shared" / "legalization-core.js", assets / "legalization-core.js")
    shared_src = ROOT / "lab-src" / "shared"
    if shared_src.exists():
        for f in shared_src.iterdir():
            if f.is_file():
                shutil.copyfile(f, assets / f.name)

    T = I18N_EN
    cards = []
    for lab in labs:
        active = lab["status"] == "active"
        badge = f'<span class="badge active">{esc(T["statusActive"])}</span>' if active else f'<span class="badge soon">{esc(T["statusSoon"])}</span>'
        title_html = f'<a href="{lab["href"]}">{esc(lab["title"])}</a>' if active else esc(lab["title"])
        cards.append(
            f'      <li class="lab-card" data-lab="{lab["id"]}">\n'
            f'        <span class="num">Lab {lab["id"]} · {esc(lab["module"])}</span>\n'
            f'        <h3>{title_html}</h3>\n'
            f'        <p class="concept">{esc(lab["concept"])}</p>\n'
            f'        {badge}\n'
            f'      </li>'
        )

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(T["courseTitle"])} — course</title>
  <meta name="description" content="{esc(T["tagline"])}">
  <script>{THEME_BOOTSTRAP}</script>
  <link rel="stylesheet" href="./assets/site.css">
  <script>window.COURSE_BASE = "./";</script>
  <script src="./assets/course-data.js"></script>
  <script src="./assets/nav.js" defer></script>
</head>
<body>
  <header class="top" id="site-top"></header>
  <main class="wrap">
    <section class="hero">
      <h1>{esc(T["courseTitle"])}</h1>
      <p class="lede">{esc(T["tagline"])}</p>
      <p class="prereq">{esc(T["prereq"])}</p>
    </section>
    <section class="labs" id="labs">
      <h2>{esc(T["labsHeading"])}</h2>
      <p class="sub">{esc(T["labsSub"])}</p>
      <ul class="lab-grid">
{chr(10).join(cards)}
      </ul>
    </section>
  </main>
  <footer class="site">
    <div class="wrap">{esc(T["footerNote"])}</div>
  </footer>
</body>
</html>
"""
    (out / "index.html").write_text(html, encoding="utf-8")
    render_lab_pages(out, labs)
    n_active = sum(1 for l in labs if l["status"] == "active")
    print(f"built {out}/index.html + assets + lab pages from {map_path}")
    print(f"  labs: {len(labs)} (Lab {labs[0]['id']}..Lab {labs[-1]['id']}), active: {n_active}, coming soon: {len(labs) - n_active}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", type=Path, default=None,
                    help="CURRICULUM_MAP.md to parse (default: workspace map if present, else vendored copy)")
    ap.add_argument("--status", type=Path, default=ROOT / "tools" / "labs-status.json")
    ap.add_argument("--out", type=Path, default=ROOT / "docs")
    args = ap.parse_args()
    map_path = args.map or (WORKSPACE_MAP if WORKSPACE_MAP.exists() else VENDORED_MAP)
    build(map_path, args.status, args.out)


if __name__ == "__main__":
    main()
