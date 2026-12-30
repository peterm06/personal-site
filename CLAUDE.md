# CLAUDE.md

Personal site for Peter Miller — a small, hand-authored static site. No framework,
no bundler, no dependencies at runtime.

## Philosophy: single-file pages

Each page is one self-contained `.html` file: CSS in a `<style>` block in the
`<head>`, JavaScript kept to a minimum. There is **no build step** on the host;
files are served as-is. Fonts (Bricolage Grotesque for headings, Figtree for
text) are the one external dependency, loaded from Google Fonts.

Pages:

- `index.html` — the homepage, served at `/`. **Generated.**
- `workouts/index.html` — the fitness page. **Generated.**
- `reading/index.html` — the reading page. **Generated.**
- `coffee/index.html` — the coffee page. **Generated.**
- `404.html` — the not-found page, **written by hand**. Cloudflare Pages serves a
  root `404.html` for any unmatched URL (without it, Pages falls back to
  `index.html` with a 200), so every asset and link in it is root-absolute
  (`/favicon.svg`, `/`). The 404 is drawn in the calendar's squares, with one
  square missing from the last 4; that square drifts underneath (CSS-only, after
  ascii.rest/not-found's ghost). It carries its own copy of the palette and the
  theme toggle: keep them in sync with `scripts/common.py`.

Never hand-edit a generated page: change the generator and re-run it. What the
four share (palette, base CSS, `<head>`, theme toggle) lives in
[`scripts/common.py`](scripts/common.py).

The directory-plus-index layout on subpages is deliberate: it yields clean
`/workouts` and `/reading` URLs on any static host without extensionless-URL
rewriting. Link to them **with the trailing slash** (`/reading/`) — `/reading`
301s to `/reading/`, and a redirect makes the browser skip the view transition.

Pages navigate with **cross-document view transitions** (`@view-transition`,
plus `view-transition-name: theme-toggle` so the toggle does not cross-fade with
the page). This is CSS-only and additive, but it requires `http(s)`, so it does
not appear over `file://`.

- **Don't pair mismatched elements with a shared `view-transition-name`.** A
  morph between the homepage `h1` and a subpage back-link was tried and
  reverted: snapshots are rasters stretched into one animating box, so very
  different aspect ratios squash and ghost the text.
- **`scrollbar-gutter: stable` on `html` is load-bearing.** Without it a
  scrollbar can appear mid-navigation and shift the page sideways.

## Link previews

Every page carries Open Graph tags plus `twitter:card` (`summary_large_image`;
X falls back to the `og:` title, description and image). They share one image,
`og.png` (1200×630, the name on the light `--bg`, over a red, gold and blue
stripe), and need **absolute** URLs, so
the site origin (`https://www.peterhmiller.com`) is written into each `<head>`. The tags live in
`scripts/common.py`.

## Palette & theming

Colors are CSS custom properties on `:root` (dark, the default) with overrides
under `[data-theme='light']`. Keep both themes in sync when adding a variable.

| var                    | role                                             |
| ---------------------- | ------------------------------------------------ |
| `--bg`, `--ink`        | page background, primary text                    |
| `--muted`, `--hair`    | secondary text, dividers                         |
| `--card`, `--pick`     | homepage cards, a selected row or month          |
| `--gold`, `--star`     | five stars and loved coffee: as a fill, as text  |
| `--blue-1`, `--blue-2` | every other book, alternating so a stack reads as separate spines; `--blue-2` is also ok/nope coffee |
| `--otf`, `--cp`, `--empty` | Orangetheory, CorePower, a day off           |

Color is always categorical, never a scale. `--star` is deeper than `--gold` in
light mode because a pale gold glyph is hard to see on the light background.

Theme selection: an inline script reads `localStorage.theme`, falling back to
`prefers-color-scheme`, so the site follows the visitor's OS until they use the
toggle. The toggle sets/removes `data-theme='light'` on `<html>`.

## Regenerating

```bash
python3 scripts/gen_workouts.py   # data/fitness/*.csv
python3 scripts/gen_reading.py    # data/reading/books.csv
python3 scripts/gen_coffee.py     # data/coffee/bags.csv
```

**Each of these also rewrites `index.html`**, whose cards show the latest data,
so commit `index.html` along with the page. (`scripts/gen_home.py` does only the
homepage.) Run all three after changing `common.py`. A check on pull requests
re-runs them and fails if any page is out of date.

Output depends only on the data, never the clock, or that check would start
failing by itself.

## The homepage

Name, profile links, then a card per page: two month calendars, the five latest
books as spines (gold for five stars), and the beans. No section headings, by
choice. `↗` marks links that leave the site, `→` the cards.

The Fitness card's "this month" is the month of the **most recent workout**, with
the month before it on the left.

## The fitness page

From `otf_workouts_full.csv` (Orangetheory) and `cp_classes.csv` (CorePower;
append new rows here). One native `<details>` per year, newest open: closed it
shows a bar per month, open it unfolds in place into twelve month calendars
(weeks start on Sunday). Each year's legend lists only the studios it has. No
JavaScript.

## The reading page

`data/reading/books.csv` is the **master copy** of the reading log. It began as a
StoryGraph export and keeps that export's exact header, so it can still be
imported elsewhere, but it is no longer replaced by one: append new books at the
bottom and never overwrite the file. For a new row:

- `Title`, `Authors`, `Contributors` — names comma-separated, contributors with
  their role, e.g. `Olga Meerson (Translator)`.
- `ISBN/UID` — the ISBN-13 of the edition read, digits only. Blank if unknown;
  never guess one, as every edition has its own.
- `Format` — `hardcover`, `paperback`, `digital` or `audio`.
- `Read Status` `read`, `Read Count` `1`, `Owned?` `No`.
- `Date Added`, `Last Date Read`, `Dates Read` — `YYYY/MM/DD`. The page only
  shows rows that have a `Last Date Read`.
- `Star Rating` — `1.0` to `5.0`, or blank. The page marks only `5.0`.
- Leave the other columns blank.

Each year is a chart of spines stacked by month, five stars at the bottom, with a
list underneath. Selecting the year opens its five-star books; selecting a month
lists everything from that month; the button switches to the whole year.

- **Every book is a row in the HTML**, and the script only toggles `hidden`.
  Without JavaScript a `<noscript>` style shows them all.
- **A year with no five-star books yet lists everything instead**, which is the
  normal state every January.
- **Subtitles are dropped** ("Caste: The Origins…" is "Caste"), except where that
  would give two different books the same name ("Batman: Hush", "Batman: Year
  One").
- Spine widths and offsets come from the title's length, so a stack looks
  hand-piled but is identical on every run.

## The coffee page

`data/coffee/bags.csv` is kept by hand (new bags usually arrive through the Site
Inbox): `roaster, coffee, drank, rating, decaf, notes`. `drank` is `YYYY` or
`YYYY-MM` (old bags rarely have a day, so none is asked for); `rating` is `nope`
/ `ok` / `loved`; `decaf` is `yes` or blank. Kept oldest first, new rows appended
at the bottom. The generator fails with a file and line number on a malformed
row.

Three rows of beans, one bean per bag. Horizontal rows that wrap at 15 were
chosen over vertical stacks so the page grows slowly. A nope is a **hollow**
bean, so it differs by shape and not only hue. Selecting a row lists its bags
under a heading per year, which is why a row only needs to say "Dec". Within a
year, bags sort by month, and bags without a month count as earliest.

## Previewing

`open index.html` is fine for most work, but two things only behave correctly
over `http(s)`: the `/workouts` URL and the view transitions. To see the site as
deployed, serve it:

```bash
python3 -m http.server 8000
```

Then visit <http://localhost:8000>. (`.claude/launch.json` defines this as the
`static` preview server.)

## Conventions

- Match the existing file's formatting: 2-space indentation, single quotes in JS.
- Keep pages self-contained and dependency-free; don't introduce a build tool.
- When adding a page, build it with `write_page` from `scripts/common.py`.
