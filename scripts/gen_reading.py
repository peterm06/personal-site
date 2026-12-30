#!/usr/bin/env python3
"""Generate reading/index.html from the reading log in data/reading/.

One block per year, newest on top. Each has a chart of that year's books as
spines stacked by the month they were finished, five-star books in gold at the
bottom of each stack. Selecting a year opens the list of its five-star books
underneath; selecting a month lists everything from that month.

Every book is in the HTML. The script at the end of the page only decides which
rows are showing. Without JavaScript the lists are all open and complete.

Re-run after updating the log; this also refreshes the homepage:

    python3 scripts/gen_reading.py

It reads:  data/reading/books.csv
and writes: reading/index.html  (served at /reading/)
            index.html          (its Reading card)
"""

import calendar
import csv
import datetime as dt
import os

from common import (LEDGER_CSS, MONTHS, ROOT, box, esc, path, write_page)

SRC = os.path.join(ROOT, "data", "reading", "books.csv")

# --- chart geometry, in SVG units ---
WIDTH = 342
COL = WIDTH / 12  # one month
SPINE = 6         # one book, including the 1-unit gap above it


def read_books():
    """Every finished book, oldest first."""
    books = []
    with open(SRC, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            raw = r["Last Date Read"].strip()
            if not raw:
                continue
            author = r["Authors"].strip()
            if len(author) > 60:  # a few rows list a dozen contributors
                author = author[:57].rstrip(", ") + "…"
            books.append({
                "date": dt.date(*(int(p) for p in raw.split("/"))),
                "full": r["Title"].strip(),
                "author": author,
                "five": r["Star Rating"].strip() == "5.0",
            })
    books.sort(key=lambda b: b["date"])

    # Drop subtitles, except where that would leave two different books with
    # the same name (a series prefix, say).
    heads = {}
    for b in books:
        heads.setdefault(b["full"].split(": ")[0], set()).add(b["full"])
    for b in books:
        head = b["full"].split(": ")[0]
        b["title"] = head if len(heads[head]) == 1 else b["full"]
    return books


def chart(books, year):
    """The year's books as spines, stacked by month, five stars at the bottom.

    Widths and offsets come from the title's length, so a stack looks hand-piled
    but never changes between runs.
    """
    height = [0] * 12
    spines = []
    for b in sorted(books, key=lambda b: not b["five"]):
        m = b["date"].month - 1
        n = len(b["title"])
        w = 15 + min(10, n / 3.2)
        x = m * COL + (COL - w) / 2 + (n * 7 % 5 - 2) * 0.6
        cls = "gold" if b["five"] else ("blue-2", "blue-1")[height[m] % 2]
        spines.append((cls, x, height[m], w))
        height[m] += 1
    h = max(height) * SPINE + 2
    shapes = {"blue-1": "", "blue-2": "", "gold": ""}
    for cls, x, level, w in spines:
        shapes[cls] += box(x, h - 2 - (level + 1) * SPINE + 1, w, SPINE - 1)
    return (f'<svg viewBox="0 0 {WIDTH} {h}" aria-hidden="true">'
            + "".join(path(k, d) for k, d in shapes.items())
            + path("shelf", box(0, h - 1.5, WIDTH, 1.5)) + "</svg>")


def month_button(books, year, m):
    n = sum(1 for b in books if b["date"].month == m)
    label = f"{calendar.month_name[m]} {year}: {n} book{'' if n == 1 else 's'}"
    return (f'<button type="button" data-m="{m}" aria-pressed="false" '
            f'aria-label="{label}"{"" if n else " disabled"}>{MONTHS[m - 1][0]}</button>')


def row(b, default):
    star = ('<span class="star" role="img" aria-label="five stars">★</span>'
            if b["five"] else "")
    author = f'<span class="a">{esc(b["author"])}</span>' if b["author"] else ""
    return (f'<li data-m="{b["date"].month}"{" data-five" if b["five"] else ""}'
            f'{"" if default else " hidden"}>'
            f'<span class="mo">{MONTHS[b["date"].month - 1]}</span>'
            f'<span><span class="t">{esc(b["title"])}{star}</span>{author}</span></li>')


def year_block(books, year, is_open):
    five = sum(b["five"] for b in books)
    # a new year may not have a five-star book yet: list everything instead
    rows = "\n              ".join(row(b, b["five"] or not five)
                                   for b in reversed(books))
    months = "".join(month_button(books, year, m) for m in range(1, 13))
    n = f"{len(books)} book{'' if len(books) == 1 else 's'}"
    return f"""\
          <section class="year">
            <h2>
              <button type="button" class="head" aria-expanded="{str(is_open).lower()}">
                <span class="y">{year}</span>
                <span class="n">{n}, <b>{five}</b> <span class="star">★</span></span>
              </button>
            </h2>
            <div class="chart">
              {chart(books, year)}
              <div class="cols">{months}</div>
            </div>
            <div class="ledger"{"" if is_open else " hidden"}>
              <p class="showing" role="status"></p>
              <ul>
              {rows}
              </ul>
              <button type="button" class="more" hidden></button>
            </div>
          </section>"""


CSS = LEDGER_CSS + """
      .years {
        margin-top: 1.5rem;
      }

      .year {
        border-top: 1px solid var(--hair);
        padding: 0.375rem 0 0.5rem;
      }

      .head {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        width: 100%;
        min-height: 3rem;
        letter-spacing: inherit;
      }

      .head .y {
        flex: 1;
        font: 800 1.625rem/1.1 'Bricolage Grotesque', sans-serif;
      }

      .head .n {
        font: 400 0.9375rem/1.45 'Figtree', system-ui, sans-serif;
        letter-spacing: 0;
        color: var(--muted);
      }

      .head b {
        font-weight: 400;
        color: var(--ink);
      }

      .head::after {
        content: '+';
        width: 0.875rem;
        font: 400 1.25rem/1 'Figtree', system-ui, sans-serif;
        text-align: center;
      }

      .head[aria-expanded='true']::after {
        content: '\\2013';
      }

      /* --- The chart: spines, with a full-height button behind each month --- */
      .chart {
        position: relative;
        margin-top: 0.75rem;
        padding-bottom: 1.75rem;
      }

      .chart svg {
        position: relative;
        z-index: 1;
        width: 100%;
        height: auto;
        pointer-events: none;
      }

      .cols {
        position: absolute;
        inset: 0 0 0.25rem;
        display: grid;
        grid-template-columns: repeat(12, minmax(0, 1fr));
      }

      .cols button {
        display: flex;
        align-items: flex-end;
        justify-content: center;
        font-size: 0.75rem;
        line-height: 1.375rem;
        color: var(--muted);
      }

      .cols button:disabled {
        cursor: default;
      }

      .cols button:not(:disabled):hover,
      .cols button[aria-pressed='true'] {
        background: var(--pick);
      }

      .ledger {
        padding-bottom: 0.875rem;
      }

      .showing {
        margin: 0.5rem 0 0.375rem;
        font-size: 0.875rem;
        color: var(--muted);
      }
"""

NOSCRIPT = """\
    <noscript>
      <style>
        .ledger[hidden] {
          display: block !important;
        }
        .ledger li[hidden] {
          display: flex !important;
        }
      </style>
    </noscript>
"""

SCRIPT = """
    <script>
      /* Which of a year's books are listed: its five stars (the default), one
         month, or all of them. Every row is already in the page. */
      ;(function () {
        document.querySelectorAll('.year').forEach(function (year) {
          var head = year.querySelector('.head')
          var ledger = year.querySelector('.ledger')
          var showing = year.querySelector('.showing')
          var more = year.querySelector('.more')
          var rows = Array.from(year.querySelectorAll('li'))
          var months = Array.from(year.querySelectorAll('.cols button'))
          var name = year.querySelector('.y').textContent
          var five = rows.filter(function (r) {
            return r.hasAttribute('data-five')
          }).length
          var start = five ? 'five' : 'all'
          var view = start

          function open(yes) {
            head.setAttribute('aria-expanded', yes)
            ledger.hidden = !yes
          }

          function books(n) {
            return n + (n === 1 ? ' book' : ' books')
          }

          function show(next) {
            var n = 0
            view = next
            rows.forEach(function (r) {
              var on =
                view === 'all' ||
                (view === 'five'
                  ? r.hasAttribute('data-five')
                  : r.dataset.m === view)
              r.hidden = !on
              if (on) n++
            })
            months.forEach(function (b) {
              b.setAttribute('aria-pressed', b.dataset.m === view)
            })
            if (view === 'five') {
              showing.textContent = n + ' five-star book' + (n === 1 ? '' : 's')
              more.textContent = 'Show all ' + rows.length
            } else if (view === 'all') {
              showing.textContent = 'All ' + books(n)
              more.textContent = 'Just the five stars'
            } else {
              var label = months[view - 1].getAttribute('aria-label')
              showing.textContent = label.split(' ')[0] + ' ' + name + ', ' + books(n)
              more.textContent = five ? 'Back to five stars' : 'Show all ' + rows.length
            }
            more.hidden =
              view === start && (start === 'all' || five === rows.length)
          }

          head.addEventListener('click', function () {
            open(ledger.hidden)
          })
          more.addEventListener('click', function () {
            show(view === 'five' ? 'all' : start)
          })
          months.forEach(function (b) {
            b.addEventListener('click', function () {
              show(view === b.dataset.m ? start : b.dataset.m)
              open(true)
            })
          })
          show(start)
        })
      })()
    </script>
"""


def main():
    books = read_books()
    years = {}
    for b in books:
        years.setdefault(b["date"].year, []).append(b)
    order = sorted(years, reverse=True)
    five = sum(b["five"] for b in books)
    blocks = "\n".join(year_block(years[y], y, y == order[0]) for y in order)
    write_page(
        "/reading/",
        "Reading — Peter Miller",
        f"Every book finished since {order[-1]}, stacked by month.",
        CSS,
        f"""
        <h1>Reading</h1>
        <p class="lede">
          {len(books):,} books since {order[-1]}, {five:,} with five stars. Tap a year for its
          five-star books, or a month for everything from it.
        </p>

        <div class="years">
{blocks}
        </div>
""", SCRIPT, NOSCRIPT)


if __name__ == "__main__":
    main()
    import gen_home
    gen_home.main()
