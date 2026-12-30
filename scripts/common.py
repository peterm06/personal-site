"""Everything the four generated pages share: the palette, the base CSS, the
<head>, the theme toggle, and a few SVG helpers.

Each page is still written out as one self-contained HTML file. This module only
keeps the shared parts in one place so the pages cannot drift apart. 404.html is
written by hand and carries its own copy of the palette and the theme toggle.
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGIN = "https://www.peterhmiller.com"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


def num(v):
    """Shortest useful form of an SVG coordinate: 3.0 -> 3, 4.166 -> 4.2."""
    return f"{v:.1f}".rstrip("0").rstrip(".")


def box(x, y, w, h):
    """One rectangle as path data, so a whole colour can share one <path>."""
    return f"M{num(x)} {num(y)}h{num(w)}v{num(h)}h-{num(w)}z"


def path(cls, d):
    return f'<path class="{cls}" d="{d}"/>' if d else ""


CSS = """\
      :root {
        --bg: #121130; /* page background */
        --ink: #eceeff; /* primary text */
        --muted: #a5a8d8; /* secondary text */
        --hair: #33335f; /* dividers */
        --card: #1d1c45; /* the homepage cards */
        --pick: #2d2d63; /* a selected row or month */
        --gold: #f8bc24; /* five-star books, loved coffee */
        --star: #f8bc24; /* the same gold as text */
        --blue-1: #4754b4; /* every other book; the two blues alternate */
        --blue-2: #6473db;
        --on-blue: #ffffff; /* text on either blue */
        --on-gold: #121130;
        --otf: #ff7657; /* Orangetheory */
        --cp: #7c93ff; /* CorePower */
        --empty: #25254f; /* a day off */
      }

      [data-theme='light'] {
        --bg: #e9edfc;
        --ink: #1a1947;
        --muted: #545586;
        --hair: #c3cbef;
        --card: #ffffff;
        --pick: #cdd6fa;
        --gold: #e8a200;
        --star: #c58300; /* deeper than --gold, which is too pale for a glyph */
        --blue-1: #a5b2f3;
        --blue-2: #7f92ec;
        --on-blue: #1a1947;
        --on-gold: #1a1947;
        --otf: #e0402a;
        --cp: #2f4be0;
        --empty: #d3daf6;
      }

      /* --- Cross-document view transitions ---
         Same-origin navigations cross-fade instead of hard-cutting. Requires
         http(s) (not file://); unsupported browsers just navigate instantly,
         so this is purely additive. */
      @view-transition {
        navigation: auto;
      }

      @media (prefers-reduced-motion: reduce) {
        @view-transition {
          navigation: none;
        }
      }

      * {
        box-sizing: border-box;
        margin: 0;
        padding: 0;
      }

      html {
        /* reserve the scrollbar gutter on every page, so content does not shift
           sideways between a page that scrolls and one that does not */
        scrollbar-gutter: stable;
        -webkit-text-size-adjust: 100%;
      }

      body {
        background: var(--bg);
        color: var(--ink);
        font-family: 'Figtree', system-ui, sans-serif;
        font-size: 1rem;
        line-height: 1.45;
        transition:
          background 240ms ease,
          color 240ms ease;
      }

      .page {
        max-width: 35rem;
        margin: 0 auto;
        padding: 1rem 1.5rem 3rem;
      }

      a {
        color: inherit;
        text-decoration: none;
      }

      a:hover {
        text-decoration: underline;
      }

      button {
        font: inherit;
        color: inherit;
        text-align: left;
        background: none;
        border: 0;
        cursor: pointer;
      }

      a:focus-visible,
      button:focus-visible,
      summary:focus-visible {
        outline: 2px solid var(--ink);
        outline-offset: 2px;
      }

      ul {
        list-style: none;
      }

      svg {
        display: block;
      }

      [hidden] {
        display: none !important;
      }

      .top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        min-height: 2.75rem;
      }

      .back {
        display: inline-flex;
        align-items: center;
        min-height: 2.75rem;
        font-size: 0.9375rem;
        color: var(--muted);
      }

      h1,
      h2,
      .display {
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 800;
        letter-spacing: -0.03em;
        line-height: 1.1;
      }

      h1 {
        margin-top: 0.25rem;
        font-size: 3.25rem;
        line-height: 1.02;
      }

      .lede {
        margin-top: 0.875rem;
        color: var(--muted);
        text-wrap: pretty;
      }

      .gold {
        fill: var(--gold);
      }
      .blue-1 {
        fill: var(--blue-1);
      }
      .blue-2 {
        fill: var(--blue-2);
      }
      .otf {
        fill: var(--otf);
      }
      .cp {
        fill: var(--cp);
      }
      .empty {
        fill: var(--empty);
      }
      .shelf {
        fill: var(--ink);
      }

      /* --- Theme toggle --- */
      #theme-toggle {
        /* the icon, not its larger tap target, lines up with the column */
        margin: 0 -0.8125rem 0 auto;
        width: 2.75rem;
        height: 2.75rem;
        display: grid;
        place-items: center;
        color: var(--muted);
        view-transition-name: theme-toggle; /* stays put across navigations */
      }

      #theme-toggle:hover {
        color: var(--ink);
      }

      #theme-toggle svg {
        width: 1.125rem;
        height: 1.125rem;
      }

      /* show the icon of the theme you'd switch to */
      #theme-toggle .moon,
      [data-theme='light'] #theme-toggle .sun {
        display: none;
      }
      [data-theme='light'] #theme-toggle .moon {
        display: block;
      }
"""

# A year that opens in place, on the fitness and coffee pages. Native <details>,
# so it needs no JavaScript.
YEAR_CSS = """
      /* --- Years that open in place --- */
      details {
        border-top: 1px solid var(--hair);
      }

      summary {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        cursor: pointer;
        list-style: none;
      }

      summary::-webkit-details-marker {
        display: none;
      }

      summary::after {
        content: '+';
        width: 0.875rem;
        font-size: 1.25rem;
        text-align: center;
      }

      details[open] > summary::after {
        content: '\\2013';
      }
"""

# A dated list of titles, on the reading and coffee pages.
LEDGER_CSS = """
      /* --- Titles --- */
      .ledger li {
        display: flex;
        gap: 0.625rem;
        padding: 0.4375rem 0;
      }

      .ledger .mo {
        flex: none;
        width: 2.25rem;
        font-size: 0.8125rem;
        line-height: 1.375rem;
        color: var(--muted);
      }

      .ledger .t {
        display: block;
        font-weight: 600;
        line-height: 1.35;
      }

      .ledger .a {
        display: block;
        font-size: 0.875rem;
        color: var(--muted);
      }

      .star {
        color: var(--star);
      }

      .ledger .star {
        margin-left: 0.3125rem;
      }

      .more {
        display: block;
        width: 100%;
        min-height: 2.75rem;
        margin-top: 0.625rem;
        border: 1.5px solid var(--ink);
        font-size: 0.9375rem;
        font-weight: 600;
        text-align: center;
      }
"""

PAGE = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>@TITLE@</title>
    <meta
      name="description"
      content="@DESCRIPTION@"
    />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="Peter Miller" />
    <meta property="og:title" content="@TITLE@" />
    <meta
      property="og:description"
      content="@DESCRIPTION@"
    />
    <meta property="og:url" content="@ORIGIN@@URL@" />
    <meta property="og:image" content="@ORIGIN@/og.png" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta
      property="og:image:alt"
      content="Peter Miller, software engineer in Washington, DC."
    />
    <meta name="twitter:card" content="summary_large_image" />
    <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
    <link rel="icon" href="/favicon.ico" sizes="32x32" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,800&family=Figtree:wght@400;600;700&display=swap"
      rel="stylesheet"
    />
    <style>
@CSS@    </style>
@NOSCRIPT@    <script>
      /* Runs before first paint so the theme is already applied when the page
         renders. Otherwise light-mode visitors would see a flash of the default
         dark palette on every navigation. */
      ;(function () {
        var theme = null
        try {
          theme = localStorage.getItem('theme')
        } catch (e) {
          /* no persistence available */
        }
        if (!theme) {
          theme = window.matchMedia('(prefers-color-scheme: light)').matches
            ? 'light'
            : 'dark'
        }
        if (theme === 'light') {
          document.documentElement.setAttribute('data-theme', 'light')
        }
      })()
    </script>
  </head>
  <body>
    <div class="page">
      <header class="top">
@BACK@        <button id="theme-toggle" type="button" aria-label="Switch to light mode">
          <!-- sun: shown in dark mode (click to go light) -->
          <svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
          </svg>
          <!-- moon: shown in light mode (click to go dark) -->
          <svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
          </svg>
        </button>
      </header>

      <main>
@MAIN@
      </main>
    </div>

    <script>
      /* The theme itself is applied by the inline script in <head>; this only
         wires up the toggle. */
      ;(function () {
        var root = document.documentElement
        var btn = document.getElementById('theme-toggle')

        function isLight() {
          return root.getAttribute('data-theme') === 'light'
        }

        function label() {
          btn.setAttribute(
            'aria-label',
            isLight() ? 'Switch to dark mode' : 'Switch to light mode'
          )
        }

        label()

        btn.addEventListener('click', function () {
          var next = isLight() ? 'dark' : 'light'
          if (next === 'light') {
            root.setAttribute('data-theme', 'light')
          } else {
            root.removeAttribute('data-theme')
          }
          try {
            localStorage.setItem('theme', next)
          } catch (e) {
            /* no persistence available */
          }
          label()
        })
      })()
    </script>
@SCRIPT@  </body>
</html>
"""

BACK = """\
        <a class="back" href="/">&larr; Peter Miller</a>
"""


def write_page(url, title, description, css, main, script="", noscript=""):
    """Write the page served at `url` ("/" or "/reading/") and return its path."""
    parts = {
        "TITLE": esc(title),
        "DESCRIPTION": esc(description),
        "ORIGIN": ORIGIN,
        "URL": url,
        "CSS": CSS + css,
        "BACK": "" if url == "/" else BACK,
        "MAIN": main.strip("\n"),
        "SCRIPT": script,
        "NOSCRIPT": noscript,
    }
    # one pass, so nothing inside the data is ever substituted
    out = re.sub(r"@([A-Z]+)@", lambda m: parts[m.group(1)], PAGE)
    dest = os.path.join(ROOT, url.strip("/"), "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"Wrote {os.path.relpath(dest, ROOT)} ({os.path.getsize(dest) / 1024:.0f} KB)")
    return dest
