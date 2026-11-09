"""A local page for sorting DVM photos by hand, to teach a junk detector. Nothing is deleted.

python src/junk_review.py   writes data/raw/dvm/junk_review.html and data/processed/junk_review_sample.csv

Half the photos are the most suspicious of a random slice, so clicks land on more junk. The other half are plain
random, so the junk rate can still be measured from them without bias. The sample file records which is which.
"""
import csv
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_data import EMPTY, IMAGES, LABELS, ROOT, background_mask

PAGE = ROOT / "data" / "raw" / "dvm" / "junk_review.html"
SAMPLE = ROOT / "data" / "processed" / "junk_review_sample.csv"
SLICE, SUSPECTS, RANDOMS = 40_000, 1_000, 1_000
# training is usually running at the same time, and the user wants the CPU kept well away from full load
WORKERS = 3


def border_filled(path):
    """How much of the picture's outer edge is not background. Interiors and boots fill the frame; a whole car rarely does."""
    mask = background_mask(np.asarray(Image.open(IMAGES / path).convert("RGB")))
    edge = np.concatenate([mask[0], mask[-1], mask[:, 0], mask[:, -1]])
    return path, 1.0 - float(edge.mean())


TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Junk sorting</title>
<style>
body { margin: 0; background: #17181a; color: #ecebe7; font: 15px system-ui, sans-serif; }
header { position: sticky; top: 0; background: #17181a; padding: 10px 16px; border-bottom: 1px solid #333; z-index: 2; }
.rule { color: #aaa; font-size: 13px; margin-top: 4px; }
button { font: inherit; padding: 6px 14px; margin-right: 6px; background: #2c2d30; color: inherit; border: 1px solid #555; border-radius: 4px; cursor: pointer; }
button.go { background: #3dbb7c; color: #0b0c0e; border-color: #3dbb7c; font-weight: 600; }
#grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 4px; padding: 8px; }
.cell { position: relative; background: #fff; cursor: pointer; aspect-ratio: 1; }
.cell img { width: 100%; height: 100%; display: block; }
.cell.junk img { opacity: .35; }
.cell.junk { outline: 4px solid #e5383b; outline-offset: -4px; }
.cell.junk::after { content: "JUNK"; position: absolute; inset: 0; display: grid; place-items: center; color: #e5383b; font-weight: 800; font-size: 22px; }
#status { font-weight: 600; margin-left: 10px; }
</style></head><body>
<header>
  <button id="prev">&larr; Back</button><button id="next" class="go">Next page &rarr;</button><button id="save">Save my picks</button>
  <span id="status"></span>
  <div class="rule">Click the junk: dashboards, boot interiors, engine bays, scraps, badly cut-out cars. Keep whole cars, even with doors open, and close-ups of the outside. Click again to undo. Keys: &rarr; next, &larr; back.</div>
</header>
<div id="grid"></div>
<script>
const PHOTOS = __DATA__;
const PER_PAGE = 100, KEY = "carval-junk-review-v1";
const pages = Math.ceil(PHOTOS.length / PER_PAGE);
let state = { page: 0, picked: [], seen: [] };
try { state = Object.assign(state, JSON.parse(localStorage.getItem(KEY) || "{}")); } catch (e) {}
const picked = new Set(state.picked), seen = new Set(state.seen);
let page = Math.min(state.page, pages - 1);

function remember() {
  try { localStorage.setItem(KEY, JSON.stringify({ page, picked: [...picked], seen: [...seen] })); } catch (e) {}
}
function url(path) { return "images/" + path.split("/").map(encodeURIComponent).join("/"); }
function status() {
  document.getElementById("status").textContent = `Page ${page + 1} of ${pages}, ${picked.size} marked junk`;
  document.getElementById("next").textContent = page === pages - 1 ? "Finish and save" : "Next page \\u2192";
  document.getElementById("prev").disabled = page === 0;
}
function render() {
  const grid = document.getElementById("grid");
  grid.innerHTML = "";
  for (const path of PHOTOS.slice(page * PER_PAGE, (page + 1) * PER_PAGE)) {
    const cell = document.createElement("div");
    cell.className = "cell" + (picked.has(path) ? " junk" : "");
    const img = document.createElement("img");
    img.src = url(path);
    img.alt = "";
    cell.appendChild(img);
    cell.onclick = () => {
      if (picked.has(path)) picked.delete(path); else picked.add(path);
      cell.classList.toggle("junk");
      remember();
      status();
    };
    grid.appendChild(cell);
  }
  status();
  window.scrollTo(0, 0);
}
function markSeen() { for (const path of PHOTOS.slice(page * PER_PAGE, (page + 1) * PER_PAGE)) seen.add(path); }
function save() {
  const body = JSON.stringify({ picked: [...picked], seen: [...seen] });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([body], { type: "application/json" }));
  link.download = "junk_picks.json";
  link.click();
}
function next() {
  markSeen();
  if (page === pages - 1) { remember(); save(); status(); return; }
  page++;
  remember();
  render();
}
function back() { if (page > 0) { page--; remember(); render(); } }
document.getElementById("next").onclick = next;
document.getElementById("prev").onclick = back;
document.getElementById("save").onclick = save;
document.addEventListener("keydown", e => { if (e.key === "ArrowRight") next(); if (e.key === "ArrowLeft") back(); });
render();
</script></body></html>
"""


def main():
    empty = set(EMPTY.read_text(encoding="utf-8").split("\n"))
    with open(LABELS, encoding="utf-8", newline="") as f:
        paths = [r["path"] for r in csv.DictReader(f) if r["line"] and r["path"] not in empty]
    rng = random.Random(20261109)
    shuffled = rng.sample(paths, len(paths))
    with Pool(WORKERS) as pool:
        scored = pool.map(border_filled, shuffled[:SLICE], chunksize=200)
    scored.sort(key=lambda kv: -kv[1])
    suspects = [p for p, _ in scored[:SUSPECTS]]
    randoms = shuffled[SLICE:SLICE + RANDOMS]  # photos the suspicion score never looked at
    print(f"edge filled, most suspicious {SUSPECTS}: {scored[SUSPECTS - 1][1]:.2f} and up; median of the slice {scored[len(scored) // 2][1]:.2f}", flush=True)

    rows = [(p, "suspect") for p in suspects] + [(p, "random") for p in randoms]
    rng.shuffle(rows)
    with open(SAMPLE, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "source"])
        w.writerows(rows)
    PAGE.write_text(TEMPLATE.replace("__DATA__", json.dumps([p for p, _ in rows])), encoding="utf-8")
    print(f"{len(rows)} photos on {PAGE}", flush=True)


if __name__ == "__main__":
    main()
