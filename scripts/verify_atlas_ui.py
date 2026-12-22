"""Playbook & Signal Desk v0.5.0 Visual Atlas Verifier (served dist/ + Playwright)."""

from __future__ import annotations

import functools
import hashlib
import http.server
import pathlib
import re
import socketserver
import sys
import threading
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
SRC_DIR = ROOT / "src"
SQLITE_PATH = pathlib.Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"

BANNED_CLICHES = [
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
]

CDN_PATTERNS = [
    r"fonts\.googleapis\.com",
    r"fonts\.gstatic\.com",
    r"cdn\.jsdelivr\.net",
    r"unpkg\.com",
    r"cdnjs\.cloudflare\.com",
    r"esm\.sh",
    r'<script[^>]+src=["\']https?://',
    r'<link[^>]+href=["\']https?://',
    r'@import\s+url\(["\']?https?://',
]

VIEW_SPECS = [
    ("overview", "nav-overview", "mobile-nav-overview", "overview-headline"),
    ("domains", "nav-domains", "mobile-nav-domains", "domain-detail-panel"),
    ("crosswalk", "nav-crosswalk", "mobile-nav-crosswalk", "crosswalk-cluster-table"),
    ("matrix", "nav-matrix", "mobile-nav-matrix", "matrix-headline"),
    ("universe", "nav-universe", "mobile-nav-universe", "universe-headline"),
    ("dossiers", "nav-dossiers", "mobile-nav-dossiers", "dossier-summary"),
    ("patents", "nav-patents", "mobile-nav-patents", "patent-mechanism-text"),
    ("literature", "nav-literature", "mobile-nav-literature", "literature-q1"),
    ("synthesis", "nav-synthesis", "mobile-nav-synthesis", "synthesis-headline"),
    ("longitudinal", "nav-longitudinal", "mobile-nav-longitudinal", "longitudinal-headline"),
]


def compute_sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


def start_static_server(directory: pathlib.Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    server = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def run_static_bundle_checks() -> None:
    if not DIST_DIR.exists():
        raise AssertionError(f"Missing built dist directory: {DIST_DIR}")
    if not (DIST_DIR / ".nojekyll").exists():
        raise AssertionError(f"Missing dist/.nojekyll for GitHub Pages static serving: {DIST_DIR / '.nojekyll'}")

    # 1. Zero inline style= attributes in src/**/*.tsx
    for tsx in SRC_DIR.rglob("*.tsx"):
        text = tsx.read_text(encoding="utf-8")
        if re.search(r"\bstyle\s*=\s*\{", text) or re.search(r'\bstyle\s*=\s*["\']', text):
            raise AssertionError(f"Inline style= attribute detected in {tsx}")

    # 2. Bundled Signal Desk .woff2 font files exist in dist/assets/
    woff2_files = list((DIST_DIR / "assets").glob("*.woff2")) if (DIST_DIR / "assets").exists() else []
    if not woff2_files:
        raise AssertionError("No bundled .woff2 font files found in dist/assets/")

    # 3. Scan src/ and data/*.json and dist/**/*.{html,js,css} for external CDNs and banned clichés
    for fpath in list(SRC_DIR.rglob("*")) + list((ROOT / "data").glob("*.json")) + [ROOT / "STATE.json"]:
        if not fpath.is_file():
            continue
        lower = fpath.read_text(encoding="utf-8", errors="replace").lower()
        for cliche in BANNED_CLICHES:
            if cliche in lower:
                raise AssertionError(f"Banned cliché {cliche!r} found in {fpath}")

    for ext in ("*.html", "*.js", "*.css"):
        for fpath in DIST_DIR.rglob(ext):
            content = fpath.read_text(encoding="utf-8", errors="replace")
            for pat in CDN_PATTERNS:
                if re.search(pat, content, flags=re.IGNORECASE):
                    raise AssertionError(f"External CDN pattern {pat!r} found in {fpath}")
            # Exclude ReactDOM's internal HTML5 <iframe seamless> attribute name table
            sanitized = content.replace("scoped seamless itemScope", "scoped itemScope")
            lower = sanitized.lower()
            for cliche in BANNED_CLICHES:
                if cliche in lower:
                    raise AssertionError(f"Banned cliché {cliche!r} found in {fpath}")


DOM_AUDIT_JS = r"""
({ expectedBg, rustRgb }) => {
  const issues = [];

  function parseRgb(str) {
    if (!str || str === 'none' || str === 'transparent') return null;
    const m = str.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
    if (!m) return null;
    const a = m[4] === undefined ? 1 : parseFloat(m[4]);
    if (a === 0) return null;
    return { r: parseInt(m[1], 10), g: parseInt(m[2], 10), b: parseInt(m[3], 10), a };
  }

  function isGreen(rgb) {
    if (!rgb) return false;
    return rgb.g > rgb.r + 15 && rgb.g > rgb.b + 15 && rgb.g > 80;
  }

  function isSameRgb(a, b) {
    return a && b && a.r === b.r && a.g === b.g && a.b === b.b;
  }

  function relLum(rgb) {
    const ch = [rgb.r, rgb.g, rgb.b].map((v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  }

  function contrastRatio(fg, bg) {
    const l1 = relLum(fg);
    const l2 = relLum(bg);
    const hi = Math.max(l1, l2);
    const lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  }

  function effectiveBg(el) {
    let cur = el;
    while (cur) {
      const bg = parseRgb(getComputedStyle(cur).backgroundColor);
      if (bg && bg.a >= 0.9) return bg;
      cur = cur.parentElement;
    }
    return expectedBg;
  }

  function isVisible(el) {
    const style = getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  // 1. Paper background
  const bodyBg = parseRgb(getComputedStyle(document.body).backgroundColor);
  if (!isSameRgb(bodyBg, expectedBg)) {
    issues.push(`Expected body background ${JSON.stringify(expectedBg)}, got ${JSON.stringify(bodyBg)}`);
  }

  // 2. Horizontal overflow
  if (document.documentElement.scrollWidth > window.innerWidth) {
    issues.push(`Horizontal overflow: scrollWidth=${document.documentElement.scrollWidth} > innerWidth=${window.innerWidth}`);
  }

  // 3. Inline style attributes in rendered DOM
  const styledEls = document.querySelectorAll('[style]');
  if (styledEls.length > 0) {
    issues.push(`Found ${styledEls.length} DOM elements with inline style= attribute`);
  }

  // 4. Desktop topbar single-line <= 52px & zero wrapped links (>= 1200px)
  const topbar = document.querySelector('[data-testid="topbar"]');
  if (window.innerWidth >= 1200 && topbar) {
    const tbRect = topbar.getBoundingClientRect();
    if (tbRect.height > 52) {
      issues.push(`Desktop topbar height ${tbRect.height.toFixed(1)}px exceeds 52px`);
    }
    const navItems = Array.from(topbar.querySelectorAll('.topbar__step, .topbar__btn')).filter(isVisible);
    const tops = [];
    for (const item of navItems) {
      const rects = item.getClientRects();
      if (rects.length > 1) {
        issues.push(`Wrapped topbar nav item: "${item.textContent.trim()}"`);
      }
      tops.push(item.getBoundingClientRect().top);
    }
    if (tops.length > 1 && Math.max(...tops) - Math.min(...tops) > 6) {
      issues.push(`Desktop topbar controls wrapped across rows (tops=${JSON.stringify(tops)})`);
    }
  } else if (window.innerWidth <= 1060) {
    const mobileNav = document.querySelector('.mobile-nav');
    if (!mobileNav || !isVisible(mobileNav)) {
      issues.push('Missing visible .mobile-nav on mobile viewport');
    } else {
      const mBtns = Array.from(mobileNav.querySelectorAll('.mobile-nav__btn')).filter(isVisible);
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

  // 5. All visible elements: zero green, <= 1 rust element, >= 14px text, contrast >= 4.5:1
  const rustNodes = new Set();
  const all = Array.from(document.querySelectorAll('*'));
  for (const el of all) {
    if (!isVisible(el)) continue;
    const cs = getComputedStyle(el);
    const props = [
      cs.color,
      cs.backgroundColor,
      cs.borderTopColor,
      cs.borderRightColor,
      cs.borderBottomColor,
      cs.borderLeftColor,
      cs.fill,
      cs.stroke,
    ];
    for (const raw of props) {
      const rgb = parseRgb(raw);
      if (isGreen(rgb)) {
        issues.push(`Green color detected on ${el.tagName}.${el.className}: ${raw}`);
      }
      if (isSameRgb(rgb, rustRgb)) {
        rustNodes.add(el);
      }
    }

    // Text size check on direct text-bearing elements and SVG text/tspan
    const isSvgText = el.tagName.toLowerCase() === 'text' || el.tagName.toLowerCase() === 'tspan';
    const hasSvgText = isSvgText && el.textContent && el.textContent.trim().length > 0;
    const hasDirectText =
      !isSvgText &&
      Array.from(el.childNodes).some(
        (n) => n.nodeType === Node.TEXT_NODE && n.textContent && n.textContent.trim().length > 0
      );
    if (hasSvgText || hasDirectText) {
      const fs = parseFloat(cs.fontSize);
      if (fs < 13.99) {
        issues.push(`Font size ${fs.toFixed(2)}px < 14px on ${el.tagName} ("${(el.textContent || '').trim().slice(0, 40)}")`);
      }
      if (!isSvgText) {
        const fg = parseRgb(cs.color);
        const bg = effectiveBg(el);
        if (fg && bg) {
          const cr = contrastRatio(fg, bg);
          if (cr < 4.5) {
            issues.push(`Low contrast ${cr.toFixed(2)}:1 < 4.5 on ${el.tagName} ("${(el.textContent || '').trim().slice(0, 35)}")`);
          }
        }
      }
    }
  }

  const topRustNodes = Array.from(rustNodes).filter((el) => {
    let p = el.parentElement;
    while (p) {
      if (rustNodes.has(p)) return false;
      p = p.parentElement;
    }
    return true;
  });
  if (topRustNodes.length > 1) {
    issues.push(`Expected <= 1 rust focal element per view, found ${topRustNodes.length}`);
  }

  // 6. Tap targets >= 44px on all visible interactive controls
  const interactives = Array.from(
    document.querySelectorAll('button, a, select, input, summary, [role="button"]')
  );
  for (const el of interactives) {
    if (!isVisible(el)) continue;
    const rect = el.getBoundingClientRect();
    if (rect.height < 43.5 || rect.width < 43.5) {
      issues.push(
        `Tap target too small (${rect.width.toFixed(1)}x${rect.height.toFixed(1)}) on ${el.tagName} ("${(el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 35)}")`
      );
    }
  }

  // 7. Explicit "What this does not show" boundary block on every view
  const boundaryBoxes = Array.from(document.querySelectorAll('.boundary-box')).filter(isVisible);
  const hasBoundary = boundaryBoxes.some((box) =>
    (box.textContent || '').toLowerCase().includes('what this does not show')
  );
  if (!hasBoundary) {
    issues.push('Missing visible "What this does not show" boundary block');
  }

  return { issues, rustCount: topRustNodes.length };
}
"""


def main() -> int:
    run_static_bundle_checks()
    server, port = start_static_server(DIST_DIR)
    base_url = f"http://127.0.0.1:{port}/"

    light_bg = {"r": 243, "g": 237, "b": 226}
    light_rust = {"r": 154, "g": 74, "b": 34}
    dark_bg = {"r": 25, "g": 22, "b": 20}
    dark_rust = {"r": 217, "g": 137, "b": 91}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            console_errors: list[str] = []
            page_errors: list[str] = []
            external_requests: list[str] = []

            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not req.url.startswith((base_url, "data:", "blob:"))
                else None,
            )

            page.goto(base_url, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            loaded_fonts = page.evaluate(
                "() => Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family)"
            )
            if not loaded_fonts:
                raise AssertionError("Expected bundled @font-face fonts to load in document.fonts")

            # Verify all combinations: (1440x900, 1200x800, 390x844) x (light, dark) x 10 views
            for width, height, is_mobile in [(1440, 900, False), (1200, 800, False), (390, 844, True)]:
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("research-light", "research-dark"):
                    current_theme = page.evaluate(
                        "() => document.documentElement.getAttribute('data-theme')"
                    )
                    if current_theme != theme:
                        page.get_by_test_id("theme-toggle-btn").click()
                        page.wait_for_timeout(50)

                    expected_bg = light_bg if theme == "research-light" else dark_bg
                    rust_rgb = light_rust if theme == "research-light" else dark_rust

                    for view_name, desk_tid, mob_tid, _ in VIEW_SPECS:
                        nav_tid = mob_tid if is_mobile else desk_tid
                        page.get_by_test_id(nav_tid).click()
                        page.wait_for_timeout(40)

                        result = page.evaluate(
                            DOM_AUDIT_JS,
                            {"expectedBg": expected_bg, "rustRgb": rust_rgb},
                        )
                        if result["issues"]:
                            joined = "\n  - ".join(result["issues"])
                            raise AssertionError(
                                f"DOM/Playbook check failed at {width}x{height} {theme} view={view_name}:\n  - {joined}"
                            )

                        rendered_low = page.evaluate("() => document.body.innerText.toLowerCase()")
                        for cliche in BANNED_CLICHES:
                            if cliche in rendered_low:
                                raise AssertionError(
                                    f"Banned cliché {cliche!r} rendered at {width}x{height} {theme} view={view_name}"
                                )

            # Interactive checks at 1440x900 in research-light
            page.set_viewport_size({"width": 1440, "height": 900})
            if page.evaluate("() => document.documentElement.getAttribute('data-theme')") != "research-light":
                page.get_by_test_id("theme-toggle-btn").click()

            # Check Plain <-> Technical toggle morphing across all 10 views
            for view_name, desk_tid, _, morph_tid in VIEW_SPECS:
                page.get_by_test_id(desk_tid).click()
                page.wait_for_timeout(30)
                before_text = page.get_by_test_id(morph_tid).first.inner_text().strip()
                page.get_by_test_id("tech-mode-toggle").click()
                page.wait_for_timeout(30)
                after_text = page.get_by_test_id(morph_tid).first.inner_text().strip()
                if before_text == after_text:
                    raise AssertionError(
                        f"Plain<->Technical toggle did not morph {morph_tid} on view={view_name}"
                    )
                # Toggle back to Plain mode
                page.get_by_test_id("tech-mode-toggle").click()

            # Check 1200x800 single-line topbar also holds in Technical codes mode across all 10 views
            page.set_viewport_size({"width": 1200, "height": 800})
            page.get_by_test_id("tech-mode-toggle").click()
            page.wait_for_timeout(40)
            for view_name, desk_tid, _, _ in VIEW_SPECS:
                page.get_by_test_id(desk_tid).click()
                page.wait_for_timeout(25)
                tech_1200_res = page.evaluate(
                    DOM_AUDIT_JS,
                    {"expectedBg": light_bg, "rustRgb": light_rust},
                )
                if tech_1200_res["issues"]:
                    joined = "\n  - ".join(tech_1200_res["issues"])
                    raise AssertionError(f"1200x800 tech-mode check failed on view={view_name}:\n  - {joined}")
            page.get_by_test_id("tech-mode-toggle").click()
            page.set_viewport_size({"width": 1440, "height": 900})

            # Check View 1: Wave 5 Overview telemetry & dynamic 7-startup tiles
            page.get_by_test_id("nav-overview").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("overview-wave5-telemetry").wait_for(state="visible")
            if "7 startups" not in page.get_by_test_id("overview-tile-D1").inner_text().lower():
                raise AssertionError("Expected overview-tile-D1 to display dynamic '7 startups' count")

            # Check 20-domain cutaway pins (D1-D20) and pin clicks update detail panel
            page.get_by_test_id("nav-domains").click()
            for idx in range(1, 21):
                pin = page.get_by_test_id(f"domain-pin-D{idx}")
                pin.wait_for(state="visible")
            page.get_by_test_id("domain-flagship-receipts").wait_for(state="visible")
            before_panel = page.get_by_test_id("domain-detail-panel").inner_text()
            page.get_by_test_id("domain-pin-D3").click()
            after_panel = page.get_by_test_id("domain-detail-panel").inner_text()
            if before_panel == after_panel or "Speed & Reliability Router" not in after_panel:
                raise AssertionError("Clicking domain-pin-D3 did not update domain-detail-panel")
            page.get_by_test_id("domain-pin-D7").click()
            if "Physical Robots & Safety Limits" not in page.get_by_test_id("domain-detail-panel").inner_text():
                raise AssertionError("Clicking domain-pin-D7 did not show Wave 2 D7 detail panel")
            page.get_by_test_id("domain-pin-D12").click()
            if "Finance Risk & Fraud Audits" not in page.get_by_test_id("domain-detail-panel").inner_text():
                raise AssertionError("Clicking domain-pin-D12 did not show Wave 3 D12 detail panel")
            page.get_by_test_id("domain-pin-D16").click()
            if "Coding Agents & Proof Checks" not in page.get_by_test_id("domain-detail-panel").inner_text():
                raise AssertionError("Clicking domain-pin-D16 did not show Wave 4 D16 detail panel")
            page.get_by_test_id("domain-pin-D19").click()
            if "Chip Kernels & Cluster Training" not in page.get_by_test_id("domain-detail-panel").inner_text():
                raise AssertionError("Clicking domain-pin-D19 did not show Wave 4 D19 detail panel")

            # Check View 3: Crosswalk + Live ATS Delta section
            page.get_by_test_id("nav-crosswalk").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("crosswalk-filter-ALL").click()
            page.get_by_test_id("crosswalk-ats-delta-section").wait_for(state="visible")
            if page.locator('[data-testid="crosswalk-ats-delta-table"] tbody tr').count() != 20:
                raise AssertionError("Expected 20 domain rows in crosswalk-ats-delta-table")

            # Check View 4: 12 x 20 Role-Function Matrix, Cell Inspector & ATS Velocity table
            page.get_by_test_id("nav-matrix").click()
            page.wait_for_timeout(40)
            page.get_by_test_id("matrix-domain-ALL").click()
            page.wait_for_timeout(30)
            if "view 4 of 10" not in page.get_by_test_id("view-counter").inner_text().lower():
                raise AssertionError("Expected View 4 of 10 counter on Role-Function Matrix view")
            page.get_by_test_id("role-matrix-table-wrap").wait_for(state="visible")
            matrix_rows = page.locator('[data-testid="role-matrix-table"] tbody tr')
            matrix_cols = page.locator('[data-testid="role-matrix-table"] thead th.matrix-col-head')
            matrix_cells = page.locator('[data-testid^="matrix-cell-JF"]')
            if matrix_rows.count() != 12 or matrix_cols.count() != 20 or matrix_cells.count() != 240:
                raise AssertionError(
                    f"Expected 12x20=240 matrix, got rows={matrix_rows.count()} cols={matrix_cols.count()} cells={matrix_cells.count()}"
                )
            page.get_by_test_id("matrix-cell-JF06-D19").click()
            page.wait_for_timeout(30)
            inspector_txt = page.get_by_test_id("matrix-cell-inspector").inner_text()
            if "Chip Kernels & Compilers" not in inspector_txt or "Chip Kernels & Cluster Training" not in inspector_txt:
                raise AssertionError("Clicking matrix-cell-JF06-D19 did not update matrix-cell-inspector")
            page.get_by_test_id("matrix-family-ats-delta").wait_for(state="visible")
            if page.locator('[data-testid="matrix-ats-velocity-table"] tbody tr').count() != 12:
                raise AssertionError("Expected 12 rows in matrix-ats-velocity-table")
            page.get_by_test_id("matrix-family-select").select_option("JF06")
            page.wait_for_timeout(30)
            if matrix_rows.count() != 1:
                raise AssertionError(f"Expected 1 row after family filter JF06, got {matrix_rows.count()}")
            page.get_by_test_id("matrix-family-select").select_option("ALL")
            page.get_by_test_id("matrix-domain-ALL").click()

            # Check View 5: 670/670 Startup Universe Directory (140 Tier-A + 530 Tier-B) & Conditional Dossier Gating
            page.get_by_test_id("nav-universe").click()
            page.wait_for_timeout(40)
            if "view 5 of 10" not in page.get_by_test_id("view-counter").inner_text().lower():
                raise AssertionError("Expected View 5 of 10 counter on Startup Universe view")
            if page.get_by_test_id("universe-filtered-count").inner_text().strip() != "670":
                raise AssertionError("Expected initial Startup Universe count = 670")
            page.get_by_test_id("universe-tier-select").select_option("tier_a")
            page.wait_for_timeout(30)
            if page.get_by_test_id("universe-filtered-count").inner_text().strip() != "140":
                raise AssertionError("Expected Tier-A count = 140")
            page.get_by_test_id("universe-open-dossier-btn").wait_for(state="visible")
            page.get_by_test_id("universe-four-pillar-preview").wait_for(state="visible")
            page.get_by_test_id("universe-tier-select").select_option("tier_b")
            page.wait_for_timeout(30)
            if page.get_by_test_id("universe-filtered-count").inner_text().strip() != "530":
                raise AssertionError("Expected Tier-B count = 530")
            page.get_by_test_id("universe-tier-b-preview").wait_for(state="visible")
            page.get_by_test_id("universe-reset-filters").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("universe-search-input").fill("Nuro")
            page.wait_for_timeout(30)
            page.get_by_test_id("universe-inspect-nuro").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("universe-four-pillar-preview").wait_for(state="visible")
            page.get_by_test_id("universe-no-dossier-note").wait_for(state="visible")
            if page.get_by_test_id("universe-open-dossier-btn").count() != 0:
                raise AssertionError("Nuro (tier_a_dossier_id=null) must not render universe-open-dossier-btn")
            page.get_by_test_id("universe-reset-filters").click()

            # Check View 6: 140 Dossiers including d18-goodfire (external_startup) & Wave 5 promoted startups
            page.get_by_test_id("nav-dossiers").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("dossiers-filter-ALL").click()
            if page.locator('[data-testid^="dossier-pick-"]').count() != 140:
                raise AssertionError("Expected 140 dossiers in DossiersView")
            page.get_by_test_id("dossiers-filter-D1").click()
            page.get_by_test_id("dossier-pick-d1-bishop-fox").click()
            page.get_by_test_id("dossier-wave5-badge").wait_for(state="visible")
            page.get_by_test_id("dossiers-filter-D18").click()
            page.get_by_test_id("dossier-pick-d18-goodfire").click()
            if "external startup" not in page.locator("main").inner_text().lower():
                raise AssertionError("Expected external startup label on d18-goodfire dossier")
            page.get_by_test_id("dossiers-filter-ALL").click()

            # Check View 7: 180 Patent Ledger & Provenance Drawer with Wave 5 live receipts
            page.get_by_test_id("nav-patents").click()
            page.get_by_test_id("patents-filter-ALL").click()
            page.get_by_test_id("patents-status-ALL").click()
            if page.locator('[data-testid^="patent-card-"]').count() != 180:
                raise AssertionError("Expected 180 patent entries in PatentsView")
            page.get_by_test_id("patents-status-negative").click()
            first_inspect = page.locator('[data-testid^="inspect-provenance-"]').first
            first_inspect.click()
            drawer = page.get_by_test_id("provenance-drawer")
            drawer.wait_for(state="visible")
            queries_txt = page.get_by_test_id("provenance-queries-run").inner_text()
            sources_txt = page.get_by_test_id("provenance-sources-checked").inner_text()
            if not queries_txt.strip() or not sources_txt.strip():
                raise AssertionError("Provenance drawer missing queries_run or sources_checked")
            page.get_by_test_id("provenance-live-receipts").wait_for(state="visible")
            page.get_by_test_id("close-provenance-drawer").click()

            # Check View 8: 120 Anchor Papers + Citation Velocity & Translation Lag
            page.get_by_test_id("nav-literature").click()
            page.get_by_test_id("literature-filter-ALL").click()
            if "120" not in page.get_by_test_id("literature-filter-ALL").inner_text():
                raise AssertionError("Expected 120 papers in LiteratureView")
            page.get_by_test_id("literature-velocity-kpis").wait_for(state="visible")
            page.get_by_test_id("literature-velocity-meta").wait_for(state="visible")
            page.get_by_test_id("literature-transition-note").wait_for(state="visible")
            if page.locator('[data-testid="literature-velocity-table"] tbody tr').count() != 20:
                raise AssertionError("Expected 20 domain rows in literature-velocity-table")

            # Check View 9: White-Space Radar interactive wave filters, sort metrics, boundary & drill-down
            page.get_by_test_id("nav-synthesis").click()
            page.wait_for_timeout(40)
            if "view 9 of 10" not in page.get_by_test_id("view-counter").inner_text().lower():
                raise AssertionError("Expected View 9 of 10 counter on synthesis view")
            boundary = page.get_by_test_id("synthesis-what-this-does-not-show")
            boundary.wait_for(state="visible")
            if "what this does not show" not in boundary.inner_text().lower():
                raise AssertionError("Synthesis boundary block missing 'What this does not show'")
            page.get_by_test_id("synthesis-barchart").wait_for(state="visible")

            all_cards = page.locator('[data-testid^="synthesis-card-"]')
            total_count = all_cards.count()
            if total_count != 40:
                raise AssertionError(f"Expected 40 synthesis opportunity cards, got {total_count}")
            if page.locator('[data-testid^="synthesis-receipt-"]').count() != 40:
                raise AssertionError("Expected 40 flagship receipt blocks on synthesis cards")

            for wave_slug, exp_cnt in (("wave-1", 12), ("wave-2", 10), ("wave-3", 8), ("wave-4", 10)):
                page.get_by_test_id(f"synthesis-wave-{wave_slug}").click()
                page.wait_for_timeout(30)
                w_cnt = all_cards.count()
                if w_cnt != exp_cnt:
                    raise AssertionError(
                        f"Expected synthesis-wave-{wave_slug} to filter to {exp_cnt} cards, got {w_cnt}"
                    )

            page.get_by_test_id("synthesis-wave-ALL").click()
            page.wait_for_timeout(30)
            if all_cards.count() != total_count:
                raise AssertionError("Expected synthesis-wave-ALL to restore all 40 opportunity cards")

            # Verify sort controls update ordering/scores cleanly
            first_composite_id = all_cards.first.get_attribute("data-testid")
            changed_sort = False
            for sort_tid in (
                "synthesis-sort-hiring",
                "synthesis-sort-patent_gap",
                "synthesis-sort-literature",
            ):
                page.get_by_test_id(sort_tid).click()
                page.wait_for_timeout(30)
                if all_cards.first.get_attribute("data-testid") != first_composite_id:
                    changed_sort = True
            page.get_by_test_id("synthesis-sort-composite").click()
            page.wait_for_timeout(30)
            if not changed_sort:
                raise AssertionError("Synthesis sort toggles did not change top-ranked opportunity order")

            # Verify drill-down CTA from White-Space Radar to Dossiers (View 6 of 10)
            page.get_by_test_id("synthesis-wave-wave-4").click()
            page.wait_for_timeout(30)
            page.locator('[data-testid^="synthesis-open-dossiers-"]').first.click()
            page.get_by_test_id("dossier-summary").wait_for(state="visible")
            if "view 6 of 10" not in page.get_by_test_id("view-counter").inner_text().lower():
                raise AssertionError("synthesis-open-dossiers-* did not navigate to Dossiers view (View 6 of 10)")

            # Check View 10: Longitudinal Deltas & Compute Supply Chain
            page.get_by_test_id("nav-longitudinal").click()
            page.wait_for_timeout(40)
            if "view 10 of 10" not in page.get_by_test_id("view-counter").inner_text().lower():
                raise AssertionError("Expected View 10 of 10 counter on longitudinal view")
            long_boundary = page.get_by_test_id("longitudinal-what-this-does-not-show")
            long_boundary.wait_for(state="visible")
            if "what this does not show" not in long_boundary.inner_text().lower():
                raise AssertionError("Longitudinal boundary block missing 'What this does not show'")
            page.get_by_test_id("longitudinal-snapshots").wait_for(state="visible")
            if page.locator('[data-testid="longitudinal-snapshots"] article').count() != 5:
                raise AssertionError("Expected 5 snapshot cards (W1->W5) on longitudinal view")
            page.get_by_test_id("longitudinal-wave5-telemetry").wait_for(state="visible")
            page.get_by_test_id("longitudinal-barchart").wait_for(state="visible")
            page.get_by_test_id("longitudinal-supply-chain").wait_for(state="visible")

            delta_rows = page.locator('[data-testid="longitudinal-domain-deltas-table"] tbody tr')
            if delta_rows.count() != 20:
                raise AssertionError(f"Expected 20 domain delta rows, got {delta_rows.count()}")

            page.get_by_test_id("longitudinal-filter-supply").click()
            page.wait_for_timeout(30)
            if delta_rows.count() != 3:
                raise AssertionError(f"Expected 3 compute supply delta rows (D3, D8, D19), got {delta_rows.count()}")

            page.get_by_test_id("longitudinal-filter-wave3").click()
            page.wait_for_timeout(30)
            if delta_rows.count() != 4:
                raise AssertionError(f"Expected 4 Wave 3 delta rows (D12-D15), got {delta_rows.count()}")

            page.get_by_test_id("longitudinal-filter-wave4").click()
            page.wait_for_timeout(30)
            if delta_rows.count() != 5:
                raise AssertionError(f"Expected 5 Wave 4 delta rows (D16-D20), got {delta_rows.count()}")

            page.get_by_test_id("longitudinal-filter-ALL").click()
            page.wait_for_timeout(30)
            if delta_rows.count() != 20:
                raise AssertionError("Expected longitudinal-filter-ALL to restore 20 domain delta rows")

            for cp_id in ("hbm_memory", "power_cooling", "photonics_optical", "fab_packaging", "sovereign_export"):
                page.get_by_test_id(f"supply-chokepoint-{cp_id}").wait_for(state="visible")

            page.get_by_test_id("longitudinal-chart-postings-w5").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("longitudinal-chart-score-w5").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("longitudinal-chart-ats-delta-w5").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("longitudinal-chart-postings-w2").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("longitudinal-chart-score-w4").click()
            page.wait_for_timeout(30)
            page.get_by_test_id("longitudinal-chart-score-w3").click()
            page.wait_for_timeout(30)
            score_w2_btn = page.get_by_test_id("longitudinal-chart-score-w2")
            score_w2_btn.click()
            page.wait_for_timeout(30)
            score_w2_btn.hover()
            page.wait_for_timeout(30)
            score_w2_audit = page.evaluate(
                DOM_AUDIT_JS,
                {"expectedBg": light_bg, "rustRgb": light_rust},
            )
            if score_w2_audit["issues"]:
                joined = "\n  - ".join(score_w2_audit["issues"])
                raise AssertionError(
                    f"DOM/Playbook check failed on longitudinal-chart-score-w2 hovered state:\n  - {joined}"
                )
            page.get_by_test_id("longitudinal-chart-postings-w4").click()
            page.wait_for_timeout(30)

            page.get_by_test_id("longitudinal-primary-cta").click()
            page.get_by_test_id("domain-detail-panel").wait_for(state="visible")
            if "view 2 of 10" not in page.get_by_test_id("view-counter").inner_text().lower():
                raise AssertionError("longitudinal-primary-cta did not navigate to Domains view (View 2 of 10)")
            if page.get_by_test_id("domain-pin-D19").get_attribute("aria-pressed") != "true":
                raise AssertionError("longitudinal-primary-cta did not focus D19 in Domains view")

            if external_requests:
                raise AssertionError(f"Unexpected external network requests: {external_requests}")
            if console_errors:
                raise AssertionError(f"Console errors detected: {console_errors}")
            if page_errors:
                raise AssertionError(f"Page errors detected: {page_errors}")

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    if SQLITE_PATH.exists():
        actual_sha = compute_sha256(SQLITE_PATH)
        if actual_sha != EXPECTED_SQLITE_SHA256:
            raise AssertionError(f"expansion.sqlite SHA-256 changed: {actual_sha} != {EXPECTED_SQLITE_SHA256}")

    print("verify_atlas_ui: PASS (all static + 1440/1200/390 light/dark 10-view Playbook checks passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
