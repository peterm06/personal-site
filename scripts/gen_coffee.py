#!/usr/bin/env python3
"""Generate coffee/index.html from data/coffee/bags.csv.

Three rows of beans, one bean per bag: loved in gold, ok in blue, nope as a
hollow outline (set apart by shape as well as hue, so it reads at this size and
for colourblind visitors). Rows wrap as they fill, so they grow slowly.
Selecting a row lists its bags underneath, under a heading per year.

Every bag is in the HTML. The script at the end of the page only decides which
rows are showing. Without JavaScript the list is complete.

Re-run after adding bags; this also refreshes the homepage:

    python3 scripts/gen_coffee.py

It reads:  data/coffee/bags.csv  roaster, coffee, drank, rating, decaf, notes
and writes: coffee/index.html    (served at /coffee/)
            index.html           (its Coffee card)

`drank` is a year ("2024") or a month ("2024-06"). Exact days are not asked
for: old bags rarely have one. Within a year, bags with a month sort by it and
bags without one count as earliest, keeping their row order, so bags.csv is
kept oldest first and new rows are appended at the bottom.
"""

import csv
import os
import re
import sys

from common import (LEDGER_CSS, MONTHS, ROOT, YEAR_CSS, esc, write_page)

BAGS = os.path.join(ROOT, "data", "coffee", "bags.csv")

RATINGS = ("loved", "ok", "nope")  # in the order the page shows them

PER_ROW = 15  # beans before a row wraps
BEAN_W = 18   # bean to bean, in SVG units
BEAN_H = 20


def fail(path, line, msg):
    sys.exit(f"{os.path.relpath(path, ROOT)}:{line}: {msg}")


def read_bags():
    """Every bag as a dict, in file order (oldest first)."""
    bags = []
    with open(BAGS, newline="") as f:
        for n, r in enumerate(csv.DictReader(f), start=2):
            roaster, coffee = r["roaster"].strip(), r["coffee"].strip()
            if not roaster and not coffee:
                continue
            if not roaster or not coffee:
                fail(BAGS, n, "every bag needs a roaster and a coffee")
            m = re.match(r"^(\d{4})(?:-(\d{1,2}))?$", r["drank"].strip())
            if not m:
                fail(BAGS, n, f"drank {r['drank']!r} should be YYYY or YYYY-MM")
            month = int(m.group(2)) if m.group(2) else 0
            if month > 12:
                fail(BAGS, n, f"drank {r['drank']!r} has no month {month}")
            rating = r["rating"].strip().lower()
            if rating not in RATINGS:
                fail(BAGS, n, f"rating {r['rating']!r} should be one of {', '.join(RATINGS)}")
            bags.append({
                "roaster": roaster,
                "coffee": coffee,
                "year": int(m.group(1)),
                "month": month,
                "rating": rating,
                "decaf": r["decaf"].strip().lower() in ("yes", "y", "true", "1"),
                "notes": r["notes"].strip(),
                "row": n,
            })
    return bags


def newest_first(bags):
    return sorted(bags, key=lambda b: (b["year"], b["month"], b["row"]),
                  reverse=True)


def beans(rating, n):
    """`n` beans, wrapping at PER_ROW, each turned a little differently."""
    s = 5.3 if rating == "nope" else 6  # the outline adds the difference
    crease = f"M.8 {-s - 1.6:.1f}C-3 -2.6 3 2.4 -.8 {s + 1.6:.1f}"
    out = []
    for i in range(n):
        x = 9 + i % PER_ROW * BEAN_W
        y = 10 + i // PER_ROW * BEAN_H
        turn = (28, 40, 20, 34)[i % 4]
        out.append(f'<g transform="translate({x} {y}) rotate({turn})">'
                   f'<ellipse rx="{s}" ry="{s + 2}"/><path d="{crease}"/></g>')
    rows = max(1, -(-n // PER_ROW))
    return (f'<svg class="beans {rating}" viewBox="0 0 {PER_ROW * BEAN_W} '
            f'{rows * BEAN_H}" aria-hidden="true">' + "".join(out) + "</svg>")


# Shared with the homepage. --surface is whatever the beans sit on, and is what
# the crease in a filled bean is drawn in.
BEAN_CSS = """
      .beans {
        width: 100%;
        height: auto;
        fill: var(--blue-2);
        stroke: var(--surface);
        stroke-width: 1.4;
        stroke-linecap: round;
      }

      .beans.loved {
        fill: var(--gold);
      }

      .beans ellipse {
        stroke: none;
      }

      .beans.nope,
      .beans.nope ellipse {
        fill: none;
        stroke: var(--blue-2);
      }
"""

CSS = YEAR_CSS + LEDGER_CSS + BEAN_CSS + """
      .groups {
        margin: 1.25rem -0.5rem 0;
        border-bottom: 1px solid var(--hair);
      }

      .groups button {
        --surface: var(--bg);
        display: grid;
        grid-template-columns: 3.875rem minmax(0, 1fr);
        align-items: center;
        width: 100%;
        padding: 0.75rem 0.5rem;
        border-top: 1px solid var(--hair);
        font-size: 0.9375rem;
        line-height: 1.25rem;
      }

      .groups button:hover,
      .groups button[aria-pressed='true'] {
        --surface: var(--pick);
        background: var(--pick);
      }

      #showing {
        margin: 1.75rem 0 0.875rem;
        font-size: 1.625rem;
      }

      details {
        margin-top: 0.5rem;
      }

      summary {
        min-height: 3rem;
      }

      summary h3 {
        flex: 1;
        font-size: 1.25rem;
      }

      summary .n {
        font-size: 0.9375rem;
        color: var(--muted);
      }

      .ledger .note {
        display: block;
        font-size: 0.875rem;
      }

      /* the rating is only worth saying when the ratings are mixed together */
      .ledger:not([data-view='all']) .rate {
        display: none;
      }
"""

NOSCRIPT = """\
    <noscript>
      <style>
        .ledger [hidden] {
          display: block !important;
        }
        .ledger li[hidden] {
          display: flex !important;
        }
        #showing {
          display: none;
        }
      </style>
    </noscript>
"""

SCRIPT = """
    <script>
      /* Which bags are listed: one rating (loved to begin with) or all of them.
         Every row is already in the page. */
      ;(function () {
        var ledger = document.querySelector('.ledger')
        var heading = document.getElementById('showing')
        var more = ledger.querySelector('.more')
        var groups = Array.from(document.querySelectorAll('.groups button'))
        var years = Array.from(ledger.querySelectorAll('details'))
        var total = ledger.querySelectorAll('li').length
        var last = ledger.dataset.view

        function show(view) {
          var n = 0
          var newest = null
          ledger.dataset.view = view
          years.forEach(function (year) {
            var here = 0
            year.querySelectorAll('li').forEach(function (r) {
              r.hidden = view !== 'all' && r.dataset.r !== view
              if (!r.hidden) here++
            })
            year.hidden = !here
            year.querySelector('.n').textContent = here
            if (here && !newest) newest = year
            n += here
          })
          if (newest) newest.open = true
          groups.forEach(function (b) {
            b.setAttribute('aria-pressed', b.dataset.r === view)
          })
          heading.textContent = view === 'all' ? 'All ' + n + ' bags' : n + ' ' + view
          more.textContent =
            view === 'all' ? 'Back to one group' : 'Show all ' + total
        }

        groups.forEach(function (b) {
          b.addEventListener('click', function () {
            last = b.dataset.r
            show(last)
          })
        })
        more.addEventListener('click', function () {
          show(ledger.dataset.view === 'all' ? last : 'all')
        })
        show(last)
      })()
    </script>
"""


def row(b):
    star = ('<span class="star" role="img" aria-label="loved">★</span>'
            if b["rating"] == "loved" else "")
    sub = esc(b["roaster"]) + (" · decaf" if b["decaf"] else "")
    if b["rating"] != "loved":
        sub += f'<span class="rate"> · {b["rating"]}</span>'
    note = f'<span class="note">{esc(b["notes"])}</span>' if b["notes"] else ""
    return (f'<li data-r="{b["rating"]}">'
            f'<span class="mo">{MONTHS[b["month"] - 1] if b["month"] else ""}</span>'
            f'<span><span class="t">{esc(b["coffee"])}{star}</span>'
            f'<span class="a">{sub}</span>{note}</span></li>')


def year_block(bags, year, is_open):
    rows = "\n              ".join(row(b) for b in bags)
    return f"""\
          <details{" open" if is_open else ""}>
            <summary><h3 class="display">{year}</h3><span class="n">{len(bags)}</span></summary>
            <ul>
              {rows}
            </ul>
          </details>"""


def main():
    bags = newest_first(read_bags())
    if not bags:
        sys.exit("data/coffee/bags.csv has no bags")
    count = {r: sum(b["rating"] == r for b in bags) for r in RATINGS}
    years = sorted({b["year"] for b in bags}, reverse=True)
    groups = "\n".join(
        f'          <button type="button" data-r="{r}" aria-pressed="false">'
        f'<span><strong>{count[r]}</strong> {r}</span>{beans(r, count[r])}</button>'
        for r in RATINGS)
    blocks = "\n".join(
        year_block([b for b in bags if b["year"] == y], y, y == years[0])
        for y in years)
    first = "loved" if count["loved"] else "all"
    span = f"in {years[0]}" if len(years) == 1 else f"since {years[-1]}"
    write_page(
        "/coffee/",
        "Coffee — Peter Miller",
        f"Every bag of coffee since {years[-1]}, one bean at a time.",
        CSS,
        f"""
        <h1>Coffee</h1>
        <p class="lede">
          {len(bags):,} bag{"" if len(bags) == 1 else "s"} {span}. Tap a group to see what’s in it.
        </p>

        <div class="groups">
{groups}
        </div>

        <h2 id="showing" role="status"></h2>
        <div class="ledger" data-view="{first}">
{blocks}
          <button type="button" class="more"></button>
        </div>
""", SCRIPT, NOSCRIPT)


if __name__ == "__main__":
    main()
    import gen_home
    gen_home.main()
