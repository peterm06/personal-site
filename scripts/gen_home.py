#!/usr/bin/env python3
"""Generate index.html, the homepage, from all three logs in data/.

Name, profile links, then a card per page: the latest two months of workouts,
the latest books as a stack of spines, and every bag of coffee as a bean.

The other generators run this one when they finish, so it only needs running
by hand after changing this file or common.py:

    python3 scripts/gen_home.py

"This month" comes from the data, not the clock: it is the month of the most
recent workout. The site is static, so a page built from the clock would go
stale on its own, and the check on pull requests would start failing.
"""

import gen_coffee
import gen_reading
import gen_workouts
from common import esc, write_page

PROFILES = [
    ("LinkedIn", "peterhmiller", "https://www.linkedin.com/in/peterhmiller/"),
    ("GitHub", "peterm06", "https://github.com/peterm06"),
    ("Bluesky", "@peterhmiller.bsky.social",
     "https://bsky.app/profile/peterhmiller.bsky.social"),
]

# how the five spines are piled: width and left offset, in percent
PILE = [(88, 5), (100, 0), (80, 12), (94, 3), (97, 0)]

CSS = gen_workouts.MONTH_CSS + gen_coffee.BEAN_CSS + """
      h1 {
        font-size: clamp(2.75rem, 14.4vw, 3.5rem);
      }

      .tagline {
        margin-top: 0.625rem;
        font-size: 1.0625rem;
        color: var(--muted);
      }

      /* --- Profile links --- */
      nav {
        margin-top: 1.625rem;
        border-bottom: 1px solid var(--hair);
      }

      nav a {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
        min-height: 3rem;
        border-top: 1px solid var(--hair);
      }

      nav .display {
        font-size: 1.25rem;
        letter-spacing: 0;
      }

      nav .handle {
        white-space: nowrap;
        font-size: 0.875rem;
        color: var(--muted);
      }

      /* --- A card per page --- */
      .cards {
        display: grid;
        gap: 0.875rem;
        margin-top: 2rem;
      }

      .card {
        --surface: var(--card);
        display: block;
        padding: 1.125rem 1.125rem 1rem;
        background: var(--card);
      }

      .card:hover {
        text-decoration: none;
      }

      .card header {
        display: flex;
        align-items: baseline;
        gap: 0.4375rem;
        margin-bottom: 1rem;
      }

      .card h2,
      .card .total {
        font-size: 1.5625rem;
      }

      .card h2 {
        flex: 1;
      }

      .card .sum {
        white-space: nowrap;
      }

      .card .unit {
        font-size: 0.9375rem;
        color: var(--muted);
      }

      .card .arrow {
        margin-left: 0.1875rem;
        font-size: 1.125rem;
        transition: transform 160ms ease;
      }

      .card:hover .arrow {
        transform: translateX(3px);
      }

      /* the narrowest phones: keep each heading on one line */
      @media (max-width: 350px) {
        .card h2,
        .card .total {
          font-size: 1.3125rem;
        }

        nav .handle {
          font-size: 0.8125rem;
        }
      }

      @media (prefers-reduced-motion: reduce) {
        .card:hover .arrow {
          transform: none;
        }
      }

      .two {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 1.5rem;
      }

      .pile {
        display: grid;
        gap: 2px;
        border-bottom: 3px solid var(--ink);
      }

      .pile li {
        padding: 0.3125rem 0.75rem;
        font-size: 0.875rem;
        font-weight: 600;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        color: var(--on-blue);
        background: var(--blue-2);
      }

      .pile li:nth-child(odd) {
        background: var(--blue-1);
      }

      .pile li.five {
        color: var(--on-gold);
        background: var(--gold);
      }

      .cap {
        display: flex;
        justify-content: space-between;
        margin-top: 0.3125rem;
        font-size: 0.8125rem;
        color: var(--muted);
      }

      .two + .cap {
        margin-top: 0.625rem;
      }

      .bags {
        display: grid;
        gap: 0.625rem;
      }

      .bags li {
        display: grid;
        grid-template-columns: 3.5rem minmax(0, 1fr);
        align-items: center;
        font-size: 0.8125rem;
        line-height: 1.125rem;
        color: var(--muted);
      }

      footer {
        margin-top: 2rem;
        font-size: 0.875rem;
        color: var(--muted);
      }
"""


def card(url, name, total, unit, body):
    # the trailing slash is deliberate: /reading would 301 to /reading/, and a
    # redirect makes the browser skip the view transition
    return f"""\
          <a class="card" href="{url}">
            <header>
              <h2>{name}</h2>
              <span class="sum"><span class="display total">{total:,}</span> <span class="unit">{unit}</span></span>
              <span class="arrow" aria-hidden="true">&rarr;</span>
            </header>
            {body}
          </a>"""


def fitness():
    workouts = gen_workouts.read_workouts()
    last = workouts[-1][0]
    this = (last.year, last.month)
    prev = (last.year - 1, 12) if last.month == 1 else (last.year, last.month - 1)
    rows = max(gen_workouts.weeks(*m) for m in (prev, this))
    months = "\n              ".join(
        gen_workouts.month_block(workouts, *m, rows) for m in (prev, this))
    return card("/workouts/", "Fitness", len(workouts), "workouts",
                f"""<div class="two">
              {months}
            </div>
            <p class="cap">Latest workouts</p>""")


def reading():
    books = gen_reading.read_books()
    pile = "\n              ".join(
        f'<li{" class=" + chr(34) + "five" + chr(34) if b["five"] else ""} '
        f'style="width: {w}%; margin-left: {x}%">{esc(b["title"])}</li>'
        for b, (w, x) in zip(reversed(books), PILE))
    return card("/reading/", "Reading", len(books), "books",
                f"""<ul class="pile">
              {pile}
            </ul>
            <p class="cap"><span>Latest books</span><span>Gold is five stars</span></p>""")


def coffee():
    bags = gen_coffee.read_bags()
    rows = []
    for r in gen_coffee.RATINGS:
        n = sum(b["rating"] == r for b in bags)
        rows.append(f"<li><span>{n} {r}</span>{gen_coffee.beans(r, n)}</li>")
    body = "\n              ".join(rows)
    return card("/coffee/", "Coffee", len(bags), "bags",
                f"""<ul class="bags">
              {body}
            </ul>""")


def main():
    links = "\n".join(
        f'          <a href="{url}"><span class="display">{name}</span>'
        f'<span class="handle">{handle} <span aria-hidden="true">↗</span></span></a>'
        for name, handle, url in PROFILES)
    write_page(
        "/",
        "Peter Miller",
        "Peter Miller — software engineer in Washington, DC.",
        CSS,
        f"""
        <h1>Peter Miller</h1>
        <p class="tagline">Software engineer in Washington,&nbsp;DC.</p>

        <nav aria-label="Profiles">
{links}
        </nav>

        <section class="cards" aria-label="Pages">
{fitness()}
{reading()}
{coffee()}
        </section>

        <footer>&copy; 2026 Peter Miller</footer>
""")


if __name__ == "__main__":
    main()
