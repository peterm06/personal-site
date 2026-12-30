#!/usr/bin/env python3
"""Generate workouts/index.html from the CSVs in data/fitness/.

One row per year, newest on top. Each row is a native <details>: closed, it
shows a small bar per month; open, it unfolds in place into twelve month
calendars, one square per day. The newest year starts open. Colour marks the
studio, never intensity: red for Orangetheory, blue for CorePower. Each year's
legend lists only the studios it has.

The page is pre-rendered and needs no JavaScript beyond the theme toggle.
Re-run after adding rows; this also refreshes the homepage:

    python3 scripts/gen_workouts.py

It reads:  data/fitness/otf_workouts_full.csv
           data/fitness/cp_classes.csv
and writes: workouts/index.html  (served at /workouts/)
            index.html           (its Fitness card)
"""

import calendar
import csv
import datetime as dt
import os

from common import MONTHS, ROOT, YEAR_CSS, box, path, write_page

DATA = os.path.join(ROOT, "data", "fitness")

STUDIOS = {"otf": "Orangetheory", "cp": "CorePower"}

CELL = 12    # one day, in SVG units
PITCH = 14   # day to day
BAR_H = 26   # the tallest bar in a closed year


def read_workouts():
    """Every class as (date, "otf" or "cp"), oldest first."""
    out = []
    for name, col, kind in (("otf_workouts_full.csv", "workout_date", "otf"),
                            ("cp_classes.csv", "date", "cp")):
        with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out.append((dt.date.fromisoformat(r[col].strip()), kind))
    return sorted(out)


def month_svg(workouts, year, month, rows=6):
    """One month as a calendar, weeks starting on Sunday.

    `rows` is how many weeks tall to draw it, so months in one line match.
    """
    done = {}
    count = 0
    for d, kind in workouts:
        if (d.year, d.month) == (year, month):
            count += 1
            done.setdefault(d.day, kind)
    first, days = calendar.monthrange(year, month)
    offset = (first + 1) % 7  # monthrange counts from Monday
    shapes = {"empty": "", "otf": "", "cp": ""}
    for day in range(1, days + 1):
        i = offset + day - 1
        shapes[done.get(day, "empty")] += box(i % 7 * PITCH, i // 7 * PITCH,
                                              CELL, CELL)
    label = (f"{calendar.month_name[month]} {year}: {count} "
             f"workout{'' if count == 1 else 's'}")
    w, h = 6 * PITCH + CELL, (rows - 1) * PITCH + CELL
    return count, (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
                   + "".join(path(k, d) for k, d in shapes.items()) + "</svg>")


def weeks(year, month):
    first, days = calendar.monthrange(year, month)
    return -(-((first + 1) % 7 + days) // 7)


def month_block(workouts, year, month, rows=6):
    count, svg = month_svg(workouts, year, month, rows)
    return (f'<div class="month"><p><span>{MONTHS[month - 1]}</span>'
            f'<span>{count or ""}</span></p>{svg}</div>')


# shared with the homepage, whose Fitness card shows two of these
MONTH_CSS = """
      .month p {
        display: flex;
        justify-content: space-between;
        margin-bottom: 0.375rem;
        font-size: 0.8125rem;
        color: var(--muted);
      }

      .month svg {
        width: 100%;
        height: auto;
      }
"""

CSS = YEAR_CSS + MONTH_CSS + """
      .years {
        margin-top: 1.5rem;
      }

      summary {
        min-height: 4.25rem;
        padding: 0.625rem 0;
      }

      summary h2 {
        font-size: 1.625rem;
      }

      .name {
        flex: 1 0 auto;
      }

      .key {
        display: flex;
        align-items: center;
        gap: 0.4375rem;
        font-size: 0.8125rem;
        line-height: 1.4;
        color: var(--muted);
      }

      h2 + .key {
        margin-top: 0.25rem;
      }

      .key i {
        flex: none;
        width: 11px;
        height: 11px;
      }

      .key .otf {
        background: var(--otf);
      }

      .key .cp {
        background: var(--cp);
      }

      .bars {
        flex: 0 1 7rem;
        min-width: 0;
        height: auto;
      }

      .n {
        min-width: 1.875rem;
        font-size: 0.9375rem;
        text-align: right;
      }

      /* the bars stand in for the calendar, so they go once it is showing */
      details[open] .bars,
      details:not([open]) .unit {
        display: none;
      }

      .months {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 1.25rem;
        padding: 0.625rem 0 1.5rem;
      }
"""


def bars(workouts):
    """A year's twelve monthly totals, scaled to its own busiest month."""
    per = [[sum(1 for d, k in workouts if d.month == m and k == kind)
            for kind in STUDIOS] for m in range(1, 13)]
    top = max(sum(p) for p in per)
    w = 11
    shapes = dict.fromkeys(STUDIOS, "")
    for i, counts in enumerate(per):
        y = BAR_H
        for kind, c in zip(STUDIOS, counts):
            if c:
                h = c / top * BAR_H
                y -= h
                shapes[kind] += box(i * w + 1, y, w - 2, h)
    return (f'<svg class="bars" viewBox="0 0 {12 * w} {BAR_H}" aria-hidden="true">'
            + "".join(path(k, d) for k, d in shapes.items()) + "</svg>")


def year_block(workouts, year, is_open):
    mine = [w for w in workouts if w[0].year == year]
    kinds = {k for _, k in mine}
    keys = "".join(f'<span class="key"><i class="{k}"></i>{name}</span>'
                   for k, name in STUDIOS.items() if k in kinds)
    months = "\n              ".join(month_block(mine, year, m)
                                     for m in range(1, 13))
    return f"""\
          <details{" open" if is_open else ""}>
            <summary>
              <div class="name"><h2>{year}</h2>{keys}</div>
              {bars(mine)}
              <span class="n">{len(mine)}<span class="unit"> workouts</span></span>
            </summary>
            <div class="months">
              {months}
            </div>
          </details>"""


def main():
    workouts = read_workouts()
    years = sorted({d.year for d, _ in workouts}, reverse=True)
    n = {k: sum(1 for _, kind in workouts if kind == k) for k in STUDIOS}
    blocks = "\n".join(year_block(workouts, y, y == years[0]) for y in years)
    write_page(
        "/workouts/",
        "Fitness — Peter Miller",
        f"Every workout since {years[-1]}, one square per day.",
        CSS,
        f"""
        <h1>Fitness</h1>
        <p class="lede">
          {len(workouts):,} workouts since {years[-1]}. {n["otf"]:,} at Orangetheory, then {n["cp"]:,} at
          CorePower.
        </p>

        <div class="years">
{blocks}
        </div>
""")


if __name__ == "__main__":
    main()
    import gen_home
    gen_home.main()
