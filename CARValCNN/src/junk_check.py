"""A local page for spot-checking what the junk detector would skip. Nothing is deleted.

python src/junk_check.py   writes data/raw/dvm/junk_check.html and reference/junk_check_sample.csv

400 flagged photos: 200 the detector is sure about (score 0.5 and up) and 200 borderline ones (0.3 to 0.5), where its
mistakes would be. The user clicks the ones that are NOT junk, so the share of good photos it would wrongly skip can be
measured in each group. Photos the user already sorted by hand are left out.
"""
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from junk_review import TEMPLATE
from line_data import ROOT

SCORES = ROOT / "data" / "processed" / "dvm_junk_scores.csv"
PICKS = ROOT / "reference" / "junk_picks.json"
PAGE = ROOT / "data" / "raw" / "dvm" / "junk_check.html"
SAMPLE = ROOT / "reference" / "junk_check_sample.csv"
FLAG, SURE, PER_GROUP = 0.3, 0.5, 200

RULE = ("These are photos the junk detector would skip. Click the ones that are NOT junk, the ones worth keeping: whole cars, "
        "doors or boot open, close-ups showing a light, badge or a good chunk of outline. Leave real junk alone. "
        "Click again to undo. Keys: &rarr; next, &larr; back.")


def page_html(photos):
    swaps = [
        ("<title>Junk sorting</title>", "<title>Junk check</title>"),
        ('carval-junk-review-v1', 'carval-junk-check-v1'),
        ('link.download = "junk_picks.json"', 'link.download = "junk_check_keeps.json"'),
        ('content: "JUNK"', 'content: "KEEP"'),
        ("marked junk", "marked keep"),
    ]
    html = TEMPLATE
    for old, new in swaps:
        assert html.count(old) == 1, old
        html = html.replace(old, new)
    start = html.index('<div class="rule">') + len('<div class="rule">')
    html = html[:start] + RULE + html[html.index("</div>", start):]
    html = html.replace("#e5383b", "#3dbb7c")
    return html.replace("__DATA__", json.dumps(photos))


def main():
    sorted_by_user = set(json.loads(PICKS.read_text(encoding="utf-8"))["seen"])
    with open(SCORES, encoding="utf-8", newline="") as f:
        scored = [(r["path"], float(r["score"])) for r in csv.DictReader(f) if r["path"] not in sorted_by_user]
    sure = [p for p, s in scored if s >= SURE]
    borderline = [p for p, s in scored if FLAG <= s < SURE]
    rng = random.Random(20261110)
    rows = [(p, "sure") for p in rng.sample(sure, PER_GROUP)] + [(p, "borderline") for p in rng.sample(borderline, PER_GROUP)]
    rng.shuffle(rows)
    with open(SAMPLE, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "group"])
        w.writerows(rows)
    PAGE.write_text(page_html([p for p, _ in rows]), encoding="utf-8")
    print(f"flagged {len(sure) + len(borderline):,} (sure {len(sure):,}, borderline {len(borderline):,}); page: {PAGE}")


if __name__ == "__main__":
    main()
