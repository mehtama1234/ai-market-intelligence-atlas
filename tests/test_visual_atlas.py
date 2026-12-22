from __future__ import annotations

import functools
import http.server
import os
import re
import socketserver
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
SRC_DIR = ROOT_DIR / "src"

BANNED_CLICHES: tuple[str, ...] = (
    "game-changer",
    "game changer",
    "game-changing",
    "revolutionary",
    "unleash the power",
    "unlock the power",
    "supercharge",
    "supercharge your",
    "seamless",
    "seamlessly",
    "seamless synergy",
    "cutting-edge",
    "world-class",
    "paradigm shift",
    "leverage synergies",
    "breakthrough",
    "unprecedented",
    "best-in-class",
    "state-of-the-art",
    "next-generation",
    "effortless",
    "turbocharge",
    "mission-critical",
    "enterprise-grade",
    "military-grade",
    "bank-grade",
)

EXTERNAL_CDN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"https?://fonts\.googleapis\.com", re.I),
    re.compile(r"https?://fonts\.gstatic\.com", re.I),
    re.compile(r"https?://cdn\.jsdelivr\.net", re.I),
    re.compile(r"https?://unpkg\.com", re.I),
    re.compile(r"https?://cdnjs\.cloudflare\.com", re.I),
    re.compile(r"https?://esm\.sh", re.I),
    re.compile(r"https?://use\.typekit\.net", re.I),
    re.compile(r"https?://ajax\.googleapis\.com", re.I),
    re.compile(r"https?://stackpath\.bootstrapcdn\.com", re.I),
    re.compile(r"<script[^>]+src=[\"']https?://", re.I),
    re.compile(r"<link[^>]+href=[\"']https?://", re.I),
    re.compile(r"@import\s+url\([\"']?https?://", re.I),
)

NAV_SLUGS: tuple[str, ...] = (
    "overview",
    "domains",
    "crosswalk",
    "matrix",
    "universe",
    "dossiers",
    "patents",
    "literature",
    "synthesis",
    "longitudinal",
)


def _skip_if_ci_missing_dist() -> None:
    if os.environ.get("CI") == "true" and not (DIST_DIR / "index.html").is_file():
        pytest.skip("CI=true and dist/index.html is absent (e.g., unauthenticated fork)")

REACT_DOM_BOOLEAN_ATTR_TABLE = (
    "disableRemotePlayback formNoValidate hidden loop noModule noValidate "
    "open playsInline readOnly required reversed scoped seamless itemScope"
)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


@pytest.fixture(scope="module")
def dist_base_url() -> Iterator[str]:
    _skip_if_ci_missing_dist()
    assert DIST_DIR.is_dir(), f"Missing built dist/ directory: {DIST_DIR}"
    assert (DIST_DIR / "index.html").is_file(), "Missing dist/index.html"

    handler = functools.partial(_QuietHandler, directory=str(DIST_DIR))
    server = _ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_dist_bundled_woff2_fonts_and_zero_external_cdns() -> None:
    _skip_if_ci_missing_dist()
    assert (DIST_DIR / "index.html").is_file(), "Missing dist/index.html"
    assert (DIST_DIR / ".nojekyll").is_file(), "Missing dist/.nojekyll for GitHub Pages"
    assets_dir = DIST_DIR / "assets"
    assert assets_dir.is_dir(), f"Missing {assets_dir}"

    woff2_files = list(assets_dir.glob("*.woff2"))
    assert woff2_files, "Expected bundled .woff2 font files in dist/assets/"

    index_html = (DIST_DIR / "index.html").read_text(encoding="utf-8")
    assert "<title>AI Market Intelligence Atlas — Wave 1–4</title>" in index_html, (
        "dist/index.html must use the Wave 1–4 title"
    )
    assert not re.search(r"https?://", index_html, re.I), (
        "dist/index.html must not reference external http(s):// URLs"
    )

    for css_file in DIST_DIR.rglob("*.css"):
        css_text = css_file.read_text(encoding="utf-8")
        assert not re.search(r"https?://", css_text, re.I), (
            f"{css_file.relative_to(ROOT_DIR)} contains external http(s):// URL"
        )

    for js_file in DIST_DIR.rglob("*.js"):
        js_text = js_file.read_text(encoding="utf-8")
        for pat in EXTERNAL_CDN_PATTERNS:
            match = pat.search(js_text)
            assert match is None, (
                f"{js_file.relative_to(ROOT_DIR)} contains forbidden external CDN/script/font URL: {match.group(0)!r}"
            )


def test_dist_contains_zero_banned_cliches() -> None:
    hits: list[str] = []

    has_dist = (DIST_DIR / "index.html").is_file()
    if not has_dist and os.environ.get("CI") != "true":
        raise AssertionError(f"Missing dist/index.html: {DIST_DIR / 'index.html'}")

    if has_dist:
        for html_or_css in [DIST_DIR / "index.html", *DIST_DIR.rglob("*.css")]:
            if not html_or_css.is_file():
                continue
            low = html_or_css.read_text(encoding="utf-8", errors="ignore").lower()
            for phrase in BANNED_CLICHES:
                if phrase in low:
                    hits.append(f"{html_or_css.relative_to(ROOT_DIR)}: {phrase!r}")

        for js_file in DIST_DIR.rglob("*.js"):
            if not js_file.is_file():
                continue
            js_text = js_file.read_text(encoding="utf-8", errors="ignore")
            # Exclude react-dom's built-in HTML5 <iframe seamless> boolean attribute table literal
            cleaned = js_text.replace(REACT_DOM_BOOLEAN_ATTR_TABLE, "")
            low = cleaned.lower()
            for phrase in BANNED_CLICHES:
                if phrase in low:
                    hits.append(f"{js_file.relative_to(ROOT_DIR)}: {phrase!r}")

    for src_file in [ROOT_DIR / "index.html", *SRC_DIR.rglob("*.ts"), *SRC_DIR.rglob("*.tsx"), *SRC_DIR.rglob("*.css")]:
        if not src_file.is_file():
            continue
        low = src_file.read_text(encoding="utf-8", errors="ignore").lower()
        for phrase in BANNED_CLICHES:
            if phrase in low:
                hits.append(f"{src_file.relative_to(ROOT_DIR)}: {phrase!r}")

    for json_file in (ROOT_DIR / "data").glob("*.json"):
        low = json_file.read_text(encoding="utf-8", errors="ignore").lower()
        for phrase in BANNED_CLICHES:
            if phrase in low:
                hits.append(f"{json_file.relative_to(ROOT_DIR)}: {phrase!r}")

    assert not hits, "Banned cliches found:\n" + "\n".join(hits)


def test_src_tsx_contains_zero_inline_styles() -> None:
    tsx_files = sorted(SRC_DIR.rglob("*.tsx"))
    assert tsx_files, f"No .tsx files found under {SRC_DIR}"
    violations: list[str] = []
    for tsx in tsx_files:
        text = tsx.read_text(encoding="utf-8")
        if re.search(r"\bstyle\s*=", text):
            violations.append(str(tsx.relative_to(ROOT_DIR)))
    assert not violations, f"Found forbidden inline style= in TSX files: {violations}"


_DOM_AUDIT_JS = """
({ mode, isDesktop }) => {
  const issues = [];
  const parseRgb = (val) => {
    if (!val || val === "none" || val === "transparent") return null;
    const m = val.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/i);
    if (!m) return null;
    const a = m[4] !== undefined ? parseFloat(m[4]) : 1;
    if (a === 0) return null;
    return { r: parseInt(m[1], 10), g: parseInt(m[2], 10), b: parseInt(m[3], 10), a };
  };

  const isVisible = (el) => {
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || parseFloat(style.opacity) === 0) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };

  const isGreen = (c) => c && c.g > c.r + 15 && c.g > c.b + 15 && c.g > 80;
  const targetRust = mode === "light" ? { r: 154, g: 74, b: 34 } : { r: 217, g: 137, b: 91 };
  const isRust = (c) =>
    c &&
    Math.abs(c.r - targetRust.r) <= 4 &&
    Math.abs(c.g - targetRust.g) <= 4 &&
    Math.abs(c.b - targetRust.b) <= 4;

  const relLum = (rgb) => {
    const ch = [rgb.r, rgb.g, rgb.b].map((v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };
  const contrastRatio = (fg, bg) => {
    const l1 = relLum(fg);
    const l2 = relLum(bg);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };
  const effectiveBg = (el, fallbackBg) => {
    let cur = el;
    while (cur) {
      const bg = parseRgb(getComputedStyle(cur).backgroundColor);
      if (bg && bg.a >= 0.9) return bg;
      cur = cur.parentElement;
    }
    return fallbackBg;
  };

  // 1. Horizontal overflow
  if (document.documentElement.scrollWidth > window.innerWidth + 1) {
    issues.push(`Horizontal overflow: scrollWidth=${document.documentElement.scrollWidth} > innerWidth=${window.innerWidth}`);
  }

  // 2. Light mode #f3ede2 paper background / Dark mode dark background
  const rootChild = document.querySelector("#root > *");
  const bodyBg =
    parseRgb(getComputedStyle(document.body).backgroundColor) ||
    parseRgb(getComputedStyle(document.documentElement).backgroundColor) ||
    (rootChild ? parseRgb(getComputedStyle(rootChild).backgroundColor) : null);
  if (mode === "light") {
    if (!bodyBg || bodyBg.r !== 243 || bodyBg.g !== 237 || bodyBg.b !== 226) {
      issues.push(`Expected light paper background #f3ede2 (243,237,226), got ${JSON.stringify(bodyBg)}`);
    }
  } else {
    if (!bodyBg || bodyBg.r > 60 || bodyBg.g > 60 || bodyBg.b > 60) {
      issues.push(`Expected dark background in research-dark, got ${JSON.stringify(bodyBg)}`);
    }
  }

  // 3. Fonts loaded
  if (document.fonts.status !== "loaded") {
    issues.push(`document.fonts.status=${document.fonts.status}`);
  }
  const loadedFontCount = Array.from(document.fonts).filter((f) => f.status === "loaded").length;
  if (loadedFontCount === 0) {
    issues.push("No fonts loaded in document.fonts");
  }

  // 4. Desktop topbar <= 52px and zero wrapped nav links
  if (isDesktop) {
    const topbar = document.querySelector('[data-testid="topbar"]');
    if (!topbar) {
      issues.push('Missing [data-testid="topbar"]');
    } else {
      const tbRect = topbar.getBoundingClientRect();
      if (tbRect.height > 52.5) {
        issues.push(`Desktop topbar height ${tbRect.height.toFixed(1)}px > 52px`);
      }
      const navEls = Array.from(topbar.querySelectorAll("button, a")).filter(isVisible);
      const tops = navEls.map((el) => el.getBoundingClientRect().top);
      if (tops.length > 1 && Math.max(...tops) - Math.min(...tops) > 6) {
        issues.push(`Desktop topbar nav links wrapped across lines (tops=${JSON.stringify(tops)})`);
      }
      for (const navEl of navEls) {
        const navRect = navEl.getBoundingClientRect();
        if (navRect.height > 50) {
          issues.push(`Topbar item ${navEl.textContent?.trim()} height ${navRect.height.toFixed(1)}px suggests wrapping`);
        }
      }
    }
  } else if (window.innerWidth <= 1060) {
    const mobileNav = document.querySelector(".mobile-nav");
    if (!mobileNav || !isVisible(mobileNav)) {
      issues.push("Missing visible .mobile-nav on mobile viewport");
    } else {
      const mBtns = Array.from(mobileNav.querySelectorAll(".mobile-nav__btn")).filter(isVisible);
      if (mBtns.length !== 10) {
        issues.push(`Expected 10 mobile nav tabs, got ${mBtns.length}`);
      } else {
        const rowTops = [];
        for (const b of mBtns) {
          const top = Math.round(b.getBoundingClientRect().top);
          if (!rowTops.some((t) => Math.abs(t - top) <= 4)) rowTops.push(top);
        }
        if (rowTops.length !== 2) {
          issues.push(`Expected mobile nav in 2 rows x 5 tabs, found ${rowTops.length} rows`);
        }
      }
    }
  }

  // 5. Zero green, <= 1 rust focal element, >= 14px HTML & SVG text
  const allEls = Array.from(document.querySelectorAll("*"));
  const rustCandidates = new Set();

  for (const el of allEls) {
    if (!isVisible(el)) continue;
    const style = getComputedStyle(el);
    const colorProps = [
      ["color", style.color],
      ["backgroundColor", style.backgroundColor],
      ["borderTopColor", style.borderTopColor],
      ["borderRightColor", style.borderRightColor],
      ["borderBottomColor", style.borderBottomColor],
      ["borderLeftColor", style.borderLeftColor],
      ["fill", style.fill],
      ["stroke", style.stroke],
    ];

    let hasRust = false;
    for (const [prop, rawVal] of colorProps) {
      const rgb = parseRgb(rawVal);
      if (isGreen(rgb)) {
        issues.push(`Green color detected on <${el.tagName.toLowerCase()}> (${prop}=${rawVal})`);
      }
      if (isRust(rgb)) {
        hasRust = true;
      }
    }
    if (hasRust) {
      rustCandidates.add(el);
    }

    // Check HTML direct text nodes >= 14px
    const isSvg = el instanceof SVGElement;
    if (!isSvg) {
      const hasDirectText = Array.from(el.childNodes).some(
        (n) => n.nodeType === Node.TEXT_NODE && n.textContent && n.textContent.trim().length > 0
      );
      if (hasDirectText) {
        const fs = parseFloat(style.fontSize);
        if (fs < 13.99) {
          issues.push(`HTML text < 14px (${fs.toFixed(2)}px) on <${el.tagName.toLowerCase()}>: "${el.textContent?.trim().slice(0, 40)}"`);
        }
        const fg = parseRgb(style.color);
        const bg = effectiveBg(el, bodyBg || { r: 243, g: 237, b: 226 });
        if (fg && bg) {
          const cr = contrastRatio(fg, bg);
          if (cr < 4.5) {
            issues.push(`WCAG contrast ${cr.toFixed(2)}:1 < 4.5:1 on <${el.tagName.toLowerCase()}>: "${el.textContent?.trim().slice(0, 40)}"`);
          }
        }
      }
    } else if (el.tagName.toLowerCase() === "text" || el.tagName.toLowerCase() === "tspan") {
      if (el.textContent && el.textContent.trim().length > 0) {
        const fs = parseFloat(style.fontSize);
        if (fs < 13.99) {
          issues.push(`SVG <${el.tagName.toLowerCase()}> text < 14px (${fs.toFixed(2)}px): "${el.textContent.trim().slice(0, 40)}"`);
        }
      }
    }
  }

  // Deduplicate rust parent/child descendants into distinct focal elements
  const topRustElements = Array.from(rustCandidates).filter((el) => {
    let p = el.parentElement;
    while (p) {
      if (rustCandidates.has(p)) return false;
      p = p.parentElement;
    }
    return true;
  });
  if (topRustElements.length > 1) {
    const desc = topRustElements.map((e) => `${e.tagName.toLowerCase()}[data-testid=${e.getAttribute("data-testid")}]`);
    issues.push(`Expected <= 1 rust focal element per view, found ${topRustElements.length}: ${desc.join(", ")}`);
  }

  // 6. >= 44px tap targets on all visible interactive controls
  const interactive = Array.from(
    document.querySelectorAll('button, a, select, input, textarea, [role="button"], [tabindex]:not([tabindex="-1"])')
  );
  for (const el of interactive) {
    if (!isVisible(el)) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width < 43.5 || rect.height < 43.5) {
      const label = el.getAttribute("data-testid") || el.textContent?.trim().slice(0, 30) || el.tagName;
      issues.push(`Tap target < 44px (${rect.width.toFixed(1)}x${rect.height.toFixed(1)}) on ${label}`);
    }
  }

  // 7. Zero inline style= attributes in rendered DOM
  const styledEls = document.querySelectorAll("[style]");
  if (styledEls.length > 0) {
    issues.push(`Found ${styledEls.length} rendered DOM elements with inline style=`);
  }

  // 8. Explicit "What this does not show" boundary box visible on every view
  const boundaryBoxes = Array.from(document.querySelectorAll(".boundary-box")).filter(isVisible);
  const hasBoundary = boundaryBoxes.some((box) =>
    (box.textContent || "").toLowerCase().includes("what this does not show")
  );
  if (!hasBoundary) {
    issues.push('Missing visible "What this does not show" .boundary-box');
  }

  return issues;
}
"""


def _click_visible(page: Page, selector: str) -> None:
    locator = page.locator(f"{selector}:visible").first
    locator.wait_for(state="visible", timeout=5000)
    locator.click()


def _nav_selector(vp_name: str, slug: str) -> str:
    prefix = "nav" if vp_name == "desktop" else "mobile-nav"
    return f'[data-testid="{prefix}-{slug}"]'


def test_playwright_visual_atlas_playbook_guards_and_toggles(dist_base_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for vp_name, width, height in (
                ("desktop", 1440, 900),
                ("desktop-1200", 1200, 800),
                ("mobile", 390, 844),
            ):
                is_desktop = vp_name.startswith("desktop")
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()

                def _on_console(msg: Any, label: str = vp_name) -> None:
                    if msg.type == "error":
                        console_errors.append(f"[{label}] {msg.text}")

                def _on_pageerror(err: Any, label: str = vp_name) -> None:
                    page_errors.append(f"[{label}] {err}")

                def _on_request(req: Any, label: str = vp_name) -> None:
                    url = req.url
                    if not (
                        url.startswith("http://127.0.0.1:")
                        or url.startswith("data:")
                        or url.startswith("blob:")
                    ):
                        external_requests.append(f"[{label}] {url}")

                page.on("console", _on_console)
                page.on("pageerror", _on_pageerror)
                page.on("request", _on_request)

                page.goto(dist_base_url, wait_until="networkidle")
                page.evaluate("() => document.fonts.ready")

                for mode in ("light", "dark"):
                    if mode == "dark":
                        _click_visible(page, '[data-testid="theme-toggle-btn"]')
                        page.wait_for_timeout(120)

                    for slug in NAV_SLUGS:
                        _click_visible(page, _nav_selector("desktop" if is_desktop else "mobile", slug))
                        page.wait_for_timeout(120)

                        issues = page.evaluate(
                            _DOM_AUDIT_JS,
                            {"mode": mode, "isDesktop": is_desktop},
                        )
                        assert not issues, (
                            f"Playbook DOM/CSS guard failed ({vp_name}, {mode}, {slug}):\n"
                            + "\n".join(issues)
                        )

                        rendered_low = page.evaluate("() => document.body.innerText.toLowerCase()")
                        cliche_hits = [p for p in BANNED_CLICHES if p in rendered_low]
                        assert not cliche_hits, (
                            f"Rendered DOM ({vp_name}, {mode}, {slug}) contains banned cliches: {cliche_hits}"
                        )

                # Verify Plain words <-> Technical codes toggle mutates rendered copy on all 10 views (and stays 1-line at 1200px)
                if is_desktop:
                    _click_visible(page, '[data-testid="theme-toggle-btn"]')
                    page.wait_for_timeout(100)
                    for slug in NAV_SLUGS:
                        _click_visible(page, _nav_selector("desktop", slug))
                        page.wait_for_timeout(100)

                        plain_text = page.evaluate(
                            "() => (document.querySelector('main') || document.body).innerText"
                        )
                        _click_visible(page, '[data-testid="tech-mode-toggle"]')
                        page.wait_for_timeout(100)
                        tech_text = page.evaluate(
                            "() => (document.querySelector('main') || document.body).innerText"
                        )

                        assert tech_text.strip(), f"{slug}: empty content in technical mode"
                        assert plain_text != tech_text, (
                            f"{slug}: Plain words <-> Technical codes toggle did not update rendered copy"
                        )
                        if vp_name == "desktop-1200":
                            tech_issues = page.evaluate(
                                _DOM_AUDIT_JS,
                                {"mode": "light", "isDesktop": True},
                            )
                            assert not tech_issues, (
                                f"1200x800 tech-mode DOM/topbar guard failed ({slug}):\n"
                                + "\n".join(tech_issues)
                            )

                        # Toggle back to Plain words so each view starts clean
                        _click_visible(page, '[data-testid="tech-mode-toggle"]')
                        page.wait_for_timeout(100)
                        restored_text = page.evaluate(
                            "() => (document.querySelector('main') || document.body).innerText"
                        )
                        assert restored_text != tech_text, (
                            f"{slug}: toggling back from Technical codes did not restore plain copy"
                        )

                context.close()
        finally:
            browser.close()

    assert not console_errors, "Console errors detected:\n" + "\n".join(console_errors)
    assert not page_errors, "Uncaught page errors detected:\n" + "\n".join(page_errors)
    assert not external_requests, "External network requests detected:\n" + "\n".join(external_requests)


def test_playwright_whitespace_radar_filters_sort_morph_and_drilldown(dist_base_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not req.url.startswith(("http://127.0.0.1:", "data:", "blob:"))
                else None,
            )

            page.goto(dist_base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            _click_visible(page, '[data-testid="nav-synthesis"]')
            page.wait_for_timeout(100)
            assert "view 9 of 10" in page.get_by_test_id("view-counter").inner_text().lower()

            # Plain <-> Technical morphing on synthesis-headline
            headline = page.get_by_test_id("synthesis-headline")
            plain_headline = headline.inner_text().strip()
            _click_visible(page, '[data-testid="tech-mode-toggle"]')
            page.wait_for_timeout(80)
            tech_headline = headline.inner_text().strip()
            assert tech_headline and tech_headline != plain_headline
            _click_visible(page, '[data-testid="tech-mode-toggle"]')
            page.wait_for_timeout(80)
            assert headline.inner_text().strip() == plain_headline

            # Boundary block and BarChart visible
            boundary = page.get_by_test_id("synthesis-what-this-does-not-show")
            assert boundary.is_visible()
            boundary_text = boundary.inner_text().strip()
            assert "what this does not show" in boundary_text.lower()
            assert len(boundary_text) > len("What this does not show") + 10
            assert page.get_by_test_id("synthesis-barchart").locator("svg").is_visible()

            # Wave 5 synthesis receipt blocks on all 40 pockets
            assert page.locator('[data-testid^="synthesis-receipt-"]').count() == 40

            # Wave filters
            def _card_ids_and_scores() -> tuple[list[str], list[float]]:
                rows = page.evaluate(
                    """() => Array.from(document.querySelectorAll('[data-testid^="synthesis-card-"]')).map((el) => {
                        const tid = el.getAttribute('data-testid') || '';
                        const oid = tid.replace('synthesis-card-', '');
                        const scoreEl = el.querySelector(`[data-testid="synthesis-score-${oid}"]`);
                        const scoreTxt = scoreEl ? scoreEl.textContent || '' : '';
                        const m = scoreTxt.match(/([0-9]+(?:\\.[0-9]+)?)/);
                        return { oid, score: m ? parseFloat(m[1]) : -1 };
                    })"""
                )
                return [r["oid"] for r in rows], [float(r["score"]) for r in rows]

            all_ids, all_scores = _card_ids_and_scores()
            assert len(all_ids) == 40
            assert all_scores == sorted(all_scores, reverse=True)

            _click_visible(page, '[data-testid="synthesis-wave-wave-1"]')
            page.wait_for_timeout(60)
            w1_ids, _ = _card_ids_and_scores()
            assert len(w1_ids) == 12
            assert all(oid.startswith(("ws-d1-", "ws-d2-", "ws-d3-", "ws-d4-", "ws-d5-", "ws-d6-")) for oid in w1_ids)

            _click_visible(page, '[data-testid="synthesis-wave-wave-2"]')
            page.wait_for_timeout(60)
            w2_ids, _ = _card_ids_and_scores()
            assert len(w2_ids) == 10
            assert all(oid.startswith(("ws-d7-", "ws-d8-", "ws-d9-", "ws-d10-", "ws-d11-")) for oid in w2_ids)

            _click_visible(page, '[data-testid="synthesis-wave-wave-3"]')
            page.wait_for_timeout(60)
            w3_ids, _ = _card_ids_and_scores()
            assert len(w3_ids) == 8
            assert all(oid.startswith(("ws-d12-", "ws-d13-", "ws-d14-", "ws-d15-")) for oid in w3_ids)
            first_w3_card_text = page.locator('[data-testid^="synthesis-card-"]').first.inner_text().lower()
            assert "wave 3" in first_w3_card_text and "wave 2" not in first_w3_card_text

            _click_visible(page, '[data-testid="synthesis-wave-wave-4"]')
            page.wait_for_timeout(60)
            w4_ids, _ = _card_ids_and_scores()
            assert len(w4_ids) == 10
            assert all(oid.startswith(("ws-d16-", "ws-d17-", "ws-d18-", "ws-d19-", "ws-d20-")) for oid in w4_ids)
            first_w4_card_text = page.locator('[data-testid^="synthesis-card-"]').first.inner_text().lower()
            assert "wave 4" in first_w4_card_text

            _click_visible(page, '[data-testid="synthesis-wave-ALL"]')
            page.wait_for_timeout(60)
            restored_ids, _ = _card_ids_and_scores()
            assert len(restored_ids) == 40

            # Rubric sort modes
            for sort_slug in ("hiring", "patent_gap", "literature"):
                _click_visible(page, f'[data-testid="synthesis-sort-{sort_slug}"]')
                page.wait_for_timeout(60)
                sorted_ids, sorted_scores = _card_ids_and_scores()
                assert len(sorted_ids) == 40
                assert sorted_scores == sorted(sorted_scores, reverse=True), (
                    f"Sort {sort_slug} did not produce descending scores: {sorted_scores}"
                )
                assert sorted_ids != all_ids, f"Sort {sort_slug} did not reorder cards vs composite"

            _click_visible(page, '[data-testid="synthesis-sort-composite"]')
            page.wait_for_timeout(60)

            # Drill-down to Dossiers (View 6 of 10)
            _click_visible(page, '[data-testid="synthesis-open-dossiers-ws-d7-01"]')
            page.wait_for_timeout(80)
            assert page.get_by_test_id("nav-dossiers").get_attribute("aria-current") == "page"
            assert "view 6 of 10" in page.get_by_test_id("view-counter").inner_text().lower()
            assert page.get_by_test_id("dossier-summary").is_visible()
            assert page.get_by_test_id("dossier-pick-d7-apptronik").get_attribute("aria-pressed") == "true"

            # Return to White-Space Radar, clear domain filter, and drill-down to Patents
            _click_visible(page, '[data-testid="nav-synthesis"]')
            page.wait_for_timeout(80)
            _click_visible(page, '[data-testid="synthesis-domain-ALL"]')
            page.wait_for_timeout(60)
            _click_visible(page, '[data-testid="synthesis-open-patents-ws-d8-01"]')
            page.wait_for_timeout(80)
            assert page.get_by_test_id("nav-patents").get_attribute("aria-current") == "page"
            assert page.get_by_test_id("patent-card-pat-d8-d-matrix").is_visible()
            assert page.get_by_test_id("patent-mechanism-text").is_visible()

            context.close()
        finally:
            browser.close()

    assert not console_errors, "Console errors detected:\n" + "\n".join(console_errors)
    assert not page_errors, "Uncaught page errors detected:\n" + "\n".join(page_errors)
    assert not external_requests, "External network requests detected:\n" + "\n".join(external_requests)


def test_playwright_domains_all_twenty_cutaway_pins(dist_base_url: str) -> None:
    expected_domains = (
        ("D7", "Physical Robots & Safety Limits", "390 baseline", "39 companies"),
        ("D8", "Custom Chips & Light Links", "260 baseline", "27 companies"),
        ("D9", "Power Grids & Factory Control", "129 baseline", "41 companies"),
        ("D10", "Live Voice & Turn Timing", "67 baseline", "31 companies"),
        ("D11", "Defense Autonomy & Flight Checks", "32 baseline", "10 companies"),
        ("D12", "Finance Risk & Fraud Audits", "93 baseline", "18 companies"),
        ("D13", "Legal Contracts & Rule Proof", "44 baseline", "14 companies"),
        ("D14", "Learning Tools & Media Proof", "47 baseline", "16 companies"),
        ("D15", "Farms, Water & Earth Sensors", "23 baseline", "6 companies"),
        ("D16", "Coding Agents & Proof Checks", "63 baseline", "16 companies"),
        ("D17", "Biotech & Automated Lab AI", "107 baseline", "21 companies"),
        ("D18", "Frontier Models & Glass-Box Checks", "73 baseline", "23 companies"),
        ("D19", "Chip Kernels & Cluster Training", "136 baseline", "32 companies"),
        ("D20", "Field Engineers, Product & Policy Ops", "371 baseline", "120 companies"),
    )

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.goto(dist_base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            _click_visible(page, '[data-testid="nav-domains"]')
            page.wait_for_timeout(100)

            cutaway = page.get_by_test_id("domains-cutaway")
            assert cutaway.is_visible()
            cutaway_text = cutaway.text_content() or ""
            for row_lbl in ("ROW 1", "ROW 2", "ROW 3", "ROW 4"):
                assert row_lbl in cutaway_text

            for i in range(1, 21):
                assert page.get_by_test_id(f"domain-pin-D{i}").is_visible()
            assert page.get_by_test_id("domain-flagship-receipts").is_visible()

            for dom_id, plain_title, postings_str, companies_str in expected_domains:
                pin = page.get_by_test_id(f"domain-pin-{dom_id}")
                pin.click()
                page.wait_for_timeout(60)
                assert pin.get_attribute("aria-pressed") == "true"

                panel_text = page.get_by_test_id("domain-detail-panel").inner_text()
                assert plain_title in panel_text, f"{dom_id}: missing {plain_title!r} in detail panel"
                assert postings_str in panel_text, f"{dom_id}: missing {postings_str!r} in detail panel"
                assert companies_str in panel_text, f"{dom_id}: missing {companies_str!r} in detail panel"
                assert "what this does not show" in panel_text.lower()

            context.close()
        finally:
            browser.close()


def test_playwright_role_matrix_12x20_and_inspector(dist_base_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not req.url.startswith(("http://127.0.0.1:", "data:", "blob:"))
                else None,
            )

            page.goto(dist_base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            page.keyboard.press("4")
            page.wait_for_timeout(80)
            assert page.get_by_test_id("nav-matrix").get_attribute("aria-current") == "page"
            assert "view 4 of 10" in page.get_by_test_id("view-counter").inner_text().lower()

            wrap = page.get_by_test_id("role-matrix-table-wrap")
            assert wrap.is_visible()
            assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

            rows = page.locator('[data-testid="role-matrix-table"] tbody tr')
            cols = page.locator('[data-testid="role-matrix-table"] thead th.matrix-col-head')
            cells = page.locator('[data-testid^="matrix-cell-JF"]')
            assert rows.count() == 12
            assert cols.count() == 20
            assert cells.count() == 240

            _click_visible(page, '[data-testid="matrix-cell-JF06-D19"]')
            page.wait_for_timeout(50)
            inspector_txt = page.get_by_test_id("matrix-cell-inspector").inner_text()
            assert "Chip Kernels & Compilers" in inspector_txt
            assert "Chip Kernels & Cluster Training" in inspector_txt

            page.get_by_test_id("matrix-family-select").select_option("JF06")
            page.wait_for_timeout(40)
            assert rows.count() == 1

            _click_visible(page, '[data-testid="matrix-domain-D19"]')
            page.wait_for_timeout(40)
            assert cols.count() == 1
            assert cells.count() == 1

            page.get_by_test_id("matrix-family-select").select_option("ALL")
            _click_visible(page, '[data-testid="matrix-domain-ALL"]')
            page.wait_for_timeout(40)
            assert rows.count() == 12 and cols.count() == 20

            boundary = page.get_by_test_id("matrix-what-this-does-not-show")
            assert boundary.is_visible()
            assert "what this does not show" in boundary.inner_text().lower()

            context.close()
        finally:
            browser.close()

    assert not console_errors, "Console errors detected:\n" + "\n".join(console_errors)
    assert not page_errors, "Uncaught page errors detected:\n" + "\n".join(page_errors)
    assert not external_requests, "External network requests detected:\n" + "\n".join(external_requests)


def test_playwright_startup_universe_670_filters_and_dossier_gating(dist_base_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not req.url.startswith(("http://127.0.0.1:", "data:", "blob:"))
                else None,
            )

            page.goto(dist_base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            page.keyboard.press("5")
            page.wait_for_timeout(80)
            assert page.get_by_test_id("nav-universe").get_attribute("aria-current") == "page"
            assert "view 5 of 10" in page.get_by_test_id("view-counter").inner_text().lower()
            assert page.get_by_test_id("universe-filtered-count").inner_text().strip() == "670"

            page.get_by_test_id("universe-tier-select").select_option("tier_a")
            page.wait_for_timeout(40)
            assert page.get_by_test_id("universe-filtered-count").inner_text().strip() == "140"
            assert page.get_by_test_id("universe-four-pillar-preview").is_visible()
            assert page.get_by_test_id("universe-open-dossier-btn").is_visible()

            page.get_by_test_id("universe-tier-select").select_option("tier_b")
            page.wait_for_timeout(40)
            assert page.get_by_test_id("universe-filtered-count").inner_text().strip() == "530"
            assert page.get_by_test_id("universe-tier-b-preview").is_visible()
            assert page.get_by_test_id("universe-open-dossier-btn").count() == 0

            _click_visible(page, '[data-testid="universe-reset-filters"]')
            page.wait_for_timeout(40)
            assert page.get_by_test_id("universe-filtered-count").inner_text().strip() == "670"

            # Verify Nuro, Skydio, Hadrian show 4-pillar preview without Open 7-Q Dossier CTA
            for slug in ("nuro", "skydio", "hadrian"):
                page.get_by_test_id("universe-search-input").fill(slug)
                page.wait_for_timeout(40)
                _click_visible(page, f'[data-testid="universe-inspect-{slug}"]')
                page.wait_for_timeout(40)
                assert page.get_by_test_id("universe-four-pillar-preview").is_visible()
                assert page.get_by_test_id("universe-no-dossier-note").is_visible()
                assert page.get_by_test_id("universe-open-dossier-btn").count() == 0

            # Verify linked Tier-A entity (Akto -> d1-akto) opens Dossiers view
            page.get_by_test_id("universe-search-input").fill("Akto")
            page.wait_for_timeout(40)
            _click_visible(page, '[data-testid="universe-inspect-akto"]')
            page.wait_for_timeout(40)
            assert page.get_by_test_id("universe-open-dossier-btn").is_visible()
            _click_visible(page, '[data-testid="universe-open-dossier-btn"]')
            page.wait_for_timeout(80)
            assert "view 6 of 10" in page.get_by_test_id("view-counter").inner_text().lower()
            assert page.get_by_test_id("dossier-pick-d1-akto").get_attribute("aria-pressed") == "true"

            context.close()
        finally:
            browser.close()

    assert not console_errors, "Console errors detected:\n" + "\n".join(console_errors)
    assert not page_errors, "Uncaught page errors detected:\n" + "\n".join(page_errors)
    assert not external_requests, "External network requests detected:\n" + "\n".join(external_requests)


def test_playwright_dossiers_patents_literature_wave5_counts(dist_base_url: str) -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.goto(dist_base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            # Overview: Wave 5 telemetry card & dynamic 7-startup tiles
            assert page.get_by_test_id("overview-wave5-telemetry").is_visible()
            assert "7 startups" in page.get_by_test_id("overview-tile-D1").inner_text().lower()

            # Crosswalk & Role Matrix: Wave 5 ATS delta & velocity tables
            _click_visible(page, '[data-testid="nav-crosswalk"]')
            page.wait_for_timeout(40)
            assert page.get_by_test_id("crosswalk-ats-delta-section").is_visible()
            assert page.locator('[data-testid="crosswalk-ats-delta-table"] tbody tr').count() == 20

            _click_visible(page, '[data-testid="nav-matrix"]')
            page.wait_for_timeout(40)
            assert page.get_by_test_id("matrix-family-ats-delta").is_visible()
            assert page.locator('[data-testid="matrix-ats-velocity-table"] tbody tr').count() == 12

            # Dossiers: 140 including Wave 5 promoted d1-bishop-fox and d18-goodfire (external_startup)
            _click_visible(page, '[data-testid="nav-dossiers"]')
            page.wait_for_timeout(50)
            assert page.locator('[data-testid^="dossier-pick-"]').count() == 140
            _click_visible(page, '[data-testid="dossiers-filter-D1"]')
            page.wait_for_timeout(40)
            _click_visible(page, '[data-testid="dossier-pick-d1-bishop-fox"]')
            page.wait_for_timeout(40)
            assert page.get_by_test_id("dossier-wave5-badge").is_visible()
            _click_visible(page, '[data-testid="dossiers-filter-D18"]')
            page.wait_for_timeout(40)
            _click_visible(page, '[data-testid="dossier-pick-d18-goodfire"]')
            page.wait_for_timeout(40)
            assert "external startup" in page.locator("main").inner_text().lower()
            _click_visible(page, '[data-testid="dossiers-filter-ALL"]')

            # Patents: 180 entries + Wave 5 live receipts in provenance drawer
            _click_visible(page, '[data-testid="nav-patents"]')
            page.wait_for_timeout(50)
            assert page.locator('[data-testid^="patent-card-"]').count() == 180
            _click_visible(page, '[data-testid="patents-status-negative"]')
            page.wait_for_timeout(40)
            page.locator('[data-testid^="inspect-provenance-"]').first.click()
            page.wait_for_timeout(40)
            assert page.get_by_test_id("provenance-live-receipts").is_visible()
            _click_visible(page, '[data-testid="close-provenance-drawer"]')

            # Literature: 120 papers + citation velocity & translation lag table
            _click_visible(page, '[data-testid="nav-literature"]')
            page.wait_for_timeout(50)
            assert "120" in page.get_by_test_id("literature-filter-ALL").inner_text()
            assert page.get_by_test_id("literature-velocity-kpis").is_visible()
            assert page.get_by_test_id("literature-velocity-meta").is_visible()
            assert page.get_by_test_id("literature-transition-note").is_visible()
            assert page.locator('[data-testid="literature-velocity-table"] tbody tr').count() == 20

            context.close()
        finally:
            browser.close()


def test_playwright_longitudinal_supply_chain_view(dist_base_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not req.url.startswith(("http://127.0.0.1:", "data:", "blob:"))
                else None,
            )

            page.goto(dist_base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            assert page.title() == "AI Market Intelligence Atlas — Wave 1–4"

            # Keyboard shortcut '0' switches to Longitudinal view (View 10 of 10)
            page.keyboard.press("0")
            page.wait_for_timeout(80)
            assert page.get_by_test_id("nav-longitudinal").get_attribute("aria-current") == "page"
            assert "view 10 of 10" in page.get_by_test_id("view-counter").inner_text().lower()

            # Plain <-> Technical morphing on longitudinal-headline
            headline = page.get_by_test_id("longitudinal-headline")
            plain_headline = headline.inner_text().strip()
            _click_visible(page, '[data-testid="tech-mode-toggle"]')
            page.wait_for_timeout(60)
            tech_headline = headline.inner_text().strip()
            assert tech_headline and tech_headline != plain_headline
            assert "T08" in tech_headline and "T04" in tech_headline
            _click_visible(page, '[data-testid="tech-mode-toggle"]')
            page.wait_for_timeout(60)
            assert headline.inner_text().strip() == plain_headline

            # Snapshots (W1->W5), Wave 5 telemetry, BarChart, Supply-Chain panel & explicit boundary visible
            assert page.get_by_test_id("longitudinal-snapshots").is_visible()
            assert page.locator('[data-testid="longitudinal-snapshots"] article').count() == 5
            assert page.get_by_test_id("longitudinal-wave5-telemetry").is_visible()
            assert page.get_by_test_id("longitudinal-barchart").locator("svg").is_visible()
            assert page.get_by_test_id("longitudinal-supply-chain").is_visible()
            boundary = page.get_by_test_id("longitudinal-what-this-does-not-show")
            assert boundary.is_visible()
            assert "what this does not show" in boundary.inner_text().lower()

            # Domain deltas table & opportunity delta cards filter cleanly
            delta_rows = page.locator('[data-testid="longitudinal-domain-deltas-table"] tbody tr')
            opp_cards = page.locator('[data-testid="longitudinal-opportunity-deltas"] article')
            assert delta_rows.count() == 20
            assert opp_cards.count() == 40

            _click_visible(page, '[data-testid="longitudinal-filter-supply"]')
            page.wait_for_timeout(50)
            assert delta_rows.count() == 3
            assert opp_cards.count() == 6

            _click_visible(page, '[data-testid="longitudinal-filter-wave3"]')
            page.wait_for_timeout(50)
            assert delta_rows.count() == 4
            assert opp_cards.count() == 8

            _click_visible(page, '[data-testid="longitudinal-filter-wave4"]')
            page.wait_for_timeout(50)
            assert delta_rows.count() == 5
            assert opp_cards.count() == 10

            _click_visible(page, '[data-testid="longitudinal-filter-ALL"]')
            page.wait_for_timeout(50)
            assert delta_rows.count() == 20
            assert opp_cards.count() == 40

            # Chart modes toggle cleanly, including longitudinal-chart-score-w2 with hovered .btn-ink.is-selected contrast & D12-D15 labels
            for mode_tid in (
                "longitudinal-chart-postings-w5",
                "longitudinal-chart-score-w5",
                "longitudinal-chart-ats-delta-w5",
                "longitudinal-chart-postings-w2",
                "longitudinal-chart-score-w4",
                "longitudinal-chart-score-w3",
                "longitudinal-chart-score-w2",
            ):
                _click_visible(page, f'[data-testid="{mode_tid}"]')
                page.wait_for_timeout(40)
                assert page.get_by_test_id("longitudinal-barchart").locator("svg").is_visible()

            score_w2_btn = page.get_by_test_id("longitudinal-chart-score-w2")
            assert "is-selected" in (score_w2_btn.get_attribute("class") or "")
            chart_text = page.get_by_test_id("longitudinal-barchart").inner_text()
            for w3_label in (
                "Finance Risk & Fraud Audits",
                "Legal Contracts & Rule Proof",
                "Learning Tools & Media Proof",
                "Farms, Water & Earth Sensors",
            ):
                assert w3_label in chart_text, f"longitudinal-chart-score-w2 missing {w3_label!r}"

            score_w2_btn.hover()
            page.wait_for_timeout(40)
            hover_issues = page.evaluate(
                _DOM_AUDIT_JS,
                {"mode": "light", "isDesktop": True},
            )
            assert not hover_issues, (
                "Playbook DOM/contrast guard failed on hovered .btn-ink.is-selected (longitudinal-chart-score-w2):\n"
                + "\n".join(hover_issues)
            )

            _click_visible(page, '[data-testid="longitudinal-chart-postings-w4"]')
            page.wait_for_timeout(40)
            assert page.get_by_test_id("longitudinal-barchart").locator("svg").is_visible()

            # Supply-chain chokepoints, regions, jurisdiction mix, and flagship hooks
            for cp_id in (
                "hbm_memory",
                "power_cooling",
                "photonics_optical",
                "fab_packaging",
                "sovereign_export",
            ):
                assert page.get_by_test_id(f"supply-chokepoint-{cp_id}").is_visible()
            assert page.get_by_test_id("supply-regional-footprints").locator(".ledger-card").count() == 3
            assert "USPTO" in page.get_by_test_id("supply-jurisdiction-mix").inner_text()
            hooks_text = page.get_by_test_id("supply-flagship-hooks").inner_text()
            for hook in (
                "ai-hardware-analysis",
                "inferlens-bench",
                "llm-training-inference",
                "inference-north-star",
                "gridcompute-os",
                "agentic-commerce-os",
            ):
                assert hook in hooks_text

            # Primary CTA jumps to D19 in Domains view (View 2 of 10)
            _click_visible(page, '[data-testid="longitudinal-primary-cta"]')
            page.wait_for_timeout(80)
            assert "view 2 of 10" in page.get_by_test_id("view-counter").inner_text().lower()
            assert page.get_by_test_id("domain-pin-D19").get_attribute("aria-pressed") == "true"

            context.close()
        finally:
            browser.close()

    assert not console_errors, "Console errors detected:\n" + "\n".join(console_errors)
    assert not page_errors, "Uncaught page errors detected:\n" + "\n".join(page_errors)
    assert not external_requests, "External network requests detected:\n" + "\n".join(external_requests)
