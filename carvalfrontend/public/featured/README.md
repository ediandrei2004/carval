# Featured car photos

One photo per featured card, named after the car's slug in `data/featured.json` (3:2 landscape, about 2080x1386).

**The current photos are placeholders without a licence** (taken from Cars & Bids listings, 2026-11-15, for local
development only). Replace them before any screenshot goes into the thesis, the defense slides or anything public,
with free photos (Wikimedia Commons, Unsplash, Pexels) or your own, and credit each one in `credits.json`
(keyed by slug: `"audi-rs6-avant-c8": {"credit": "Name / Wikimedia Commons, CC BY-SA 4.0", "url": "https://..."}`).
After swapping a photo, run `npm run build` and restart `next start`.
