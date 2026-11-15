# CarVal design base

The base new pages are built on. The home page uses it throughout; the header and its search use it on every
page. `/valuation`, `/valuation/result`, `/showroom` and `/listings/[id]` still have their older styling
(rounded boxed panels, condensed headings) and can move over one at a time.

## Principles

1. **Photo first.** A car is shown as a photo, a bold name, one line of facts and one grey line. No box around it.
2. **Flat.** No shadows, no gradients, no glow. Structure comes from hairlines (`--line`), spacing and type weight.
3. **Few type sizes.** Five text styles (below). If a page seems to need a sixth, use weight or colour instead.
4. **Honest, dense facts.** Every number comes from the data or the model: engine and power from the catalog,
   prices from the API. Nothing typed by hand, nothing rounded up to sound better.
5. **Green means "do this".** The accent is for actions (buttons, links, focus). Text and figures are ink-coloured.
6. **Left-aligned.** Text starts at the page's left edge. Nothing centred and floating.
7. **A price chip is our price.** CarVal values cars; it has no bids, timers or "live" badges.

## Tokens (`app/globals.css`)

| Token | What it is |
|---|---|
| `--ground`, `--panel`, `--panel-2`, `--line` | page, raised surface, empty photo slot / hover, hairline |
| `--ink`, `--ink-2`, `--ink-3` | text, secondary text, grey text |
| `--accent` (`--accent-dark` / `--accent-light`), `--on-accent` | the green, per theme, and text on it |
| `--radius` (6px) | the only corner radius: buttons, photos, inputs, ruled grids |
| `--page-max` (1360px), `--gutter` (16px, 32px from 768px) | page column width and side padding |
| `--chip-bg`, `--chip-ink` | the price chip on photos; the same in both themes because it sits on a photo |

Both themes (`data-theme="dark" | "light"` on `<html>`) define the same tokens, so components only ever use
tokens and never a raw colour.

## Type

Body family (Barlow) for everything. The condensed face is kept for the wordmark and figures only.

| Class | Use | Size |
|---|---|---|
| `.t-display` | the page's one headline | 32–48px, bold |
| `.t-title` | section heading | 22px, bold |
| `.t-card` | card title, fact title | 17px, bold |
| `.t-body` | facts, explanations | 15px, `--ink-2` |
| `.t-meta` | the grey line, captions, footers | 13px, `--ink-3` |
| `.t-figure` | prices and measured numbers | condensed, tabular digits; set the size where used |

## Layout and components

| Name | Where | What it does |
|---|---|---|
| `.page` | css | the page column: max width + gutters. Everything lines up with the header. |
| `.section` | css | a block of a page: hairline on top, fixed vertical padding |
| `.rule-grid`, `.rule-cell` | css | cells divided by hairlines instead of boxed cards (brands, measured facts) |
| `.btn-primary`, `.btn-ghost`, `.link` | css | the main action, a secondary action, a text link |
| `PhotoSlot` | `components/PhotoSlot.tsx` | a 3:2 photo frame; without a photo, a faint drawing of the body type |
| `CarCard` | `components/CarCard.tsx` | photo + price chip, title, facts line, grey line. The whole card is one link. |
| `SiteSearch` | `components/SiteSearch.tsx` | the header search (brands, models, versions) |
| `Topbar` | `components/Topbar.tsx` | wordmark, search, Listings, "Value a car", theme switch |

A listings page later should reuse `CarCard` as it is: `chipLabel="Asking"` or `"Fair price"`, facts from the
listing, the verdict in the grey line.

## Search

`SiteSearch` reads `/lookup/search.json` (84 KB, loaded the first time the field is focused): every brand, model
line and version name. It is written by `CARValML/scripts/build_search_index.py`, which
`build_eu_ui_lookup.py` now runs as its last step, so it stays in step with the form's lists.

- Typing a brand lists the brand, then its most listed models. Exact names come first ("m3" → BMW M3).
- Arrow keys move, Enter picks (the first result if none is marked), Escape clears and closes.
- Picking opens `/valuation?make=…&model=…` (plus `&variant=…` for a version).
- On phones the header shows a search button; the field opens in a row under the header.

## Links into the valuation form

`/valuation` reads these query parameters (`fromLink` in `app/valuation/page.tsx`):

`make`, `model`, `variant`, `tier`, `gen`, `year`, `km`, `engine`, `gearbox`, `drive`, `fuel`

Only `make` is needed. Anything the chosen version never had (a wrong version, year, generation or engine) is
dropped once the brand's lists have loaded, so a hand-edited link can't price a car that didn't exist.

## Featured cars

The list lives in `CARS` at the top of `CARValML/scripts/build_featured.py`. To add or change one:

1. Add an entry: `slug`, `title`, `make`, `line`, `variant`, `tier`, `year`, `km`, `hp`, `gearbox`, `drive`,
   optional `generation`, and `facts` (short true facts shown after the engine).
   Names must be the form's own (look in `public/lookup/<brand>.json`); the script stops with a clear message
   if the form can't offer that car.
2. With the API running: `python scripts\build_featured.py` (from `CARValML/`; any Python works).
   It asks the API for the price and writes `carvalfrontend/data/featured.json`.
3. `npm run build`, then restart `next start`.

Rerun step 2 whenever a new price model goes live. The engine and power on the card come from the catalog;
the price, the usual range (middle half of the market) and the number of similar listings come from the API.

## Photos for featured cars

Drop a photo at **`public/featured/<slug>.jpg`** (`.jpeg`, `.webp`, `.avif` and `.png` also work), then
`npm run build` and restart. No code or data to edit: a card without a file shows the drawing, a card with one
shows the photo. Landscape, 3:2, at least 1200 × 800 px; other shapes are cropped to 3:2 around the centre.

| Car | File name |
|---|---|
| 2021 Audi RS 6 Avant | `audi-rs6-avant-c8.jpg` |
| 2020 Porsche 911 Carrera S | `porsche-911-carrera-s-992.jpg` |
| 2022 BMW M3 Competition | `bmw-m3-competition-g80.jpg` |
| 2019 Mercedes-AMG C 63 S | `mercedes-amg-c63s-w205.jpg` |
| 2020 Aston Martin Vantage | `aston-martin-vantage-2020.jpg` |
| 2022 Volkswagen Golf R | `vw-golf-r-mk8.jpg` |
| 2021 Porsche 718 Cayman GTS 4.0 | `porsche-718-cayman-gts-40.jpg` |
| 2019 BMW M5 Competition | `bmw-m5-competition-f90.jpg` |

### Crediting a photo

Credits go in `public/featured/credits.json`, keyed by the slug. The card then shows "Photo: …" under the
grey line, linked to the source if a `url` is given:

```json
{
  "audi-rs6-avant-c8": {
    "credit": "Jane Doe, CC BY-SA 4.0",
    "url": "https://commons.wikimedia.org/wiki/File:Example.jpg"
  },
  "vw-golf-r-mk8": "own photo"
}
```

For Creative Commons photos, write the author and the licence, and link the source page. Only use photos you
took, or whose licence allows it; listing photos from sales sites are not ours to show.
