/* nav.js — shared navigation shell for every page of eda-legalization-course.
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
  var m = path.match(/\/(fr|zh)\//);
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
