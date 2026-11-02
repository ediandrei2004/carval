"""Real-world test photos from Wikimedia Commons, by file title, with author and licence kept.

python src/fetch_commons.py data/test_photos/commons <per class> [make|line ...]
"""
import collections, csv, json, os, random, re, sys, time, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "CarVal-thesis/0.1 (student project, private test set)"
SKIP = re.compile(r"interior|innenraum|cockpit|dashboard|armaturen|engine|motor|\bwheel|felge|rad\b|detail|badge|logo|emblem|seat|sitz|kofferraum|boot\b|taillight|heckleuchte|scheinwerfer|headlight|prototype|erlkönig|police|polizei|feuerwehr|rally|race|racing|dtm|gt3|tuning|wrack|crash|unfall|drawing|model car|modellauto|toy|\.tif|\.png|\.svg", re.I)
OK_LICENCE = re.compile(r"^(cc[ -]by|cc0|public domain|pd\b)", re.I)
# one photographer often has many shots of one car, which would inflate the score
MAX_PER_AUTHOR = 2
ALIASES = {
    ("Porsche", "718 Boxster/Cayman"): ["Porsche Boxster", "Porsche Cayman", "Porsche 718"],
    ("Opel", "*"): ["Opel {l}", "Vauxhall {l}"],
    ("Volkswagen", "*"): ["Volkswagen {l}", "VW {l}"],
    ("Mercedes-Benz", "*"): ["Mercedes-Benz {l}", "Mercedes-Benz {k}"],
    ("BMW", "*"): ["BMW {l}", "BMW {k}"],
}

def get(params):
    params = dict(params, format="json", maxlag="5")
    url = API + "?" + urllib.parse.urlencode(params)
    for wait in (5, 20, 60):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                d = json.load(r)
            if "error" not in d:
                return d
        except Exception:
            pass
        time.sleep(wait)
    return {}

def queries(make, line):
    k = re.sub(r"^(\d) Series$", r"\1er", line).replace("-Class", "-Klasse")
    al = ALIASES.get((make, line)) or ALIASES.get((make, "*")) or [f"{make} {line}"]
    return list(dict.fromkeys(a.format(l=line, k=k) for a in al))

def candidates(q):
    pages = []
    for offset in range(0, 200, 50):
        d = get({"action": "query", "generator": "search", "gsrsearch": f'intitle:"{q}" filetype:bitmap', "gsrnamespace": 6, "gsrlimit": 50, "gsroffset": offset,
                 "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1024})
        got = list((d.get("query") or {}).get("pages", {}).values())
        pages += got
        if len(got) < 50:
            break
        time.sleep(0.5)
    random.Random(q).shuffle(pages)
    return pages

def main():
    out, per = sys.argv[1], int(sys.argv[2])
    wanted = [tuple(x.split("|")) for x in sys.argv[3:]] or [(c["make"], c["line"]) for c in json.load(open("data/processed/dvm_classes.json", encoding="utf-8"))]
    manifest = os.path.join(out, "manifest.csv")
    seen = set()
    if os.path.exists(manifest):
        seen = {r["title"] for r in csv.DictReader(open(manifest, encoding="utf-8", newline=""))}
    new = not os.path.exists(manifest)
    with open(manifest, "a", encoding="utf-8", newline="") as mf:
        w = csv.writer(mf)
        if new:
            w.writerow(["file", "make", "line", "title", "author", "license", "source"])
        for make, line in wanted:
            folder = re.sub(r"[^A-Za-z0-9.-]+", "_", f"{make}_{line}")
            os.makedirs(os.path.join(out, folder), exist_ok=True)
            have = len(os.listdir(os.path.join(out, folder)))
            found = 0
            per_author = collections.Counter()
            for q in queries(make, line):
                if have >= per:
                    break
                pages = candidates(q)
                found += len(pages)
                for p in pages:
                    t = p["title"]
                    ii = (p.get("imageinfo") or [{}])[0]
                    meta = ii.get("extmetadata") or {}
                    lic = (meta.get("LicenseShortName") or {}).get("value", "")
                    if have >= per or t in seen or SKIP.search(t) or ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 1000 or not OK_LICENCE.match(lic):
                        continue
                    author = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value", "")).strip()
                    if per_author[author] >= MAX_PER_AUTHOR:
                        continue
                    per_author[author] += 1
                    name = f"{have:03d}.jpg"
                    try:
                        with urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers={"User-Agent": UA}), timeout=60) as r:
                            data = r.read()
                    except Exception as e:
                        print("  failed", t, e, flush=True)
                        time.sleep(3)
                        continue
                    with open(os.path.join(out, folder, name), "wb") as f:
                        f.write(data)
                    w.writerow([f"{folder}/{name}", make, line, t, author, lic, ii.get("descriptionurl", "")])
                    mf.flush()
                    seen.add(t)
                    have += 1
                    time.sleep(0.5)
                time.sleep(0.5)
            print(f"{make} {line}: {have} photos ({found} found)", flush=True)

main()
