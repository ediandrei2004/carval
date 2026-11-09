"""Real-world test photos from Wikimedia Commons, by file title, with author and licence kept.

python src/fetch_commons.py data/test_photos/commons <per class> [make|line ...]
python src/fetch_commons.py gens data/test_photos/commons <per generation> [make|line ...]   the most-listed lines, searched generation by generation
python src/fetch_commons.py backgrounds data/backgrounds <per term>   road and street scenes to paste the cut-outs on
python src/fetch_commons.py night data/backgrounds/night <per term>   the same at night, fetched slowly because Wikimedia rate-limits
"""
import collections, csv, json, os, random, re, sys, time, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "CarVal-thesis/0.1 (student project, private test set)"
SKIP = re.compile(r"interior|innenraum|cockpit|dashboard|armaturen|engine|motor|\bwheel|felge|rad\b|detail|badge|logo|emblem|seat|sitz|kofferraum|boot\b|taillight|heckleuchte|scheinwerfer|headlight|prototype|erlkönig|police|polizei|feuerwehr|rally|race|racing|dtm|gt3|tuning|wrack|crash|unfall|drawing|model car|modellauto|toy|\.tif|\.png|\.svg", re.I)
OK_LICENCE = re.compile(r"^(cc[ -]by|cc0|public domain|pd\b)", re.I)
# one photographer often has many shots of one car, which would inflate the score
MAX_PER_AUTHOR = 2
GENERATIONS = "../CARValML/data/reference/generations.csv"
# generations that started before this are mostly older than the catalog's cars; after it there's no price baseline
GEN_FROM, GEN_TO = 1988, 2025
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII"}
# market-only cars that are a different design, and show cars, which the title search would otherwise favour
SKIP_GENS = re.compile(r"china|lingyu|sagitar|magotan|\bnms\b|\blwb\b|concept|safety car|gauges|\bcup\b|int[ée]rieur", re.I)
# the lines with the most listings
TOP_LINES = [("BMW", "3 Series"), ("Volkswagen", "Golf"), ("Porsche", "911"), ("BMW", "5 Series"), ("Mercedes-Benz", "C-Class"),
             ("BMW", "1 Series"), ("Porsche", "Cayenne"), ("Audi", "A6"), ("Mercedes-Benz", "E-Class"), ("Audi", "A3"),
             ("Audi", "A4"), ("Porsche", "Macan"), ("Mercedes-Benz", "A-Class"), ("BMW", "2 Series"), ("Opel", "Astra"),
             ("Opel", "Corsa"), ("BMW", "X3"), ("BMW", "X5"), ("BMW", "X1"), ("BMW", "4 Series"), ("Audi", "Q5"), ("Audi", "A5"),
             ("Volkswagen", "Polo"), ("Mercedes-Benz", "GLC"), ("Volkswagen", "Passat"), ("Mercedes-Benz", "S-Class")]
BACKGROUND_TERMS = ["empty parking lot", "car park", "parking garage", "city street", "residential street", "country road", "motorway", "driveway",
                    "road in forest", "snowy road", "petrol station", "industrial area", "car dealership", "street at night", "cobblestone street", "gravel road"]
NIGHT_TERMS = ["street at night", "road at night", "car park at night", "parking lot at night", "city street night", "empty street night", "motorway at night",
               "underground car park", "illuminated street", "street lights night", "night in the city", "residential street night", "petrol station at night", "street at dusk"]
# a scene with a named car in it would teach the model that car's look as "background"
SKIP_BACKGROUNDS = re.compile(r"audi|bmw|mercedes|porsche|volkswagen|\bvw\b|opel|vauxhall|\.png|map|diagram|plan\b|sign\b|logo", re.I)
ALIASES = {
    ("Porsche", "718 Boxster/Cayman"): ["Porsche Boxster", "Porsche Cayman", "Porsche 718"],
    ("Opel", "*"): ["Opel {l}", "Vauxhall {l}"],
    ("Volkswagen", "*"): ["Volkswagen {l}", "VW {l}"],
    ("Mercedes-Benz", "*"): ["Mercedes-Benz {l}", "Mercedes-Benz {k}"],
    ("BMW", "*"): ["BMW {l}", "BMW {k}"],
}

def clean_author(artist):
    lines = [x.strip() for x in re.sub(r"<[^>]+>", "\n", artist).splitlines() if x.strip()]
    return lines[0][:120] if lines else ""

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

def candidates(q, search=None):
    search = search or f'intitle:"{q}"'
    pages = []
    for offset in range(0, 200, 50):
        d = get({"action": "query", "generator": "search", "gsrsearch": f"{search} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 50, "gsroffset": offset,
                 "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1024})
        got = list((d.get("query") or {}).get("pages", {}).values())
        pages += got
        if len(got) < 50:
            break
        time.sleep(0.5)
    random.Random(q).shuffle(pages)
    return pages

def gen_searches(make, line, gen):
    """(search, title must match) pairs for one generation. Titles name a chassis code or a Roman numeral, rarely the catalog's own spelling."""
    pairs = []
    for code in gen.split("/"):
        tokens = [code]
        if m := re.fullmatch(r"Mk(\d+)", code):
            tokens = [code, ROMAN[int(m.group(1))]]
            pairs.append((f'intitle:"{line} {m.group(1)}"', rf"\b(VW|Volkswagen)\W+{line}\W*{m.group(1)}\b(?!\W*door)"))
        elif re.fullmatch(r"W\d{3}", code):
            tokens = [code, "S" + code[1:]]
        for t in tokens:
            if make in ("BMW", "Mercedes-Benz", "Porsche") and len(t) > 2:
                pairs.append((f'intitle:"{make.split("-")[0]}" intitle:"{t}"', rf"\b{t}\b"))
            else:
                for brand in {"Volkswagen": ["Volkswagen", "VW"], "Opel": ["Opel", "Vauxhall"]}.get(make, [make]):
                    pairs.append((f'intitle:"{brand} {line}" intitle:"{t}"', rf"\b{t}\b"))
    return pairs

def top_up(out, per_gen, wanted):
    table = collections.defaultdict(list)
    with open(GENERATIONS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if GEN_FROM <= int(r["gen_start"]) <= GEN_TO:
                table[(r["make"], r["model_line"])].append(r)
    manifest = os.path.join(out, "manifest_gens.csv")
    seen, per_gen_have = set(), collections.Counter()
    if os.path.exists(os.path.join(out, "manifest.csv")):
        seen = {r["title"] for r in csv.DictReader(open(os.path.join(out, "manifest.csv"), encoding="utf-8", newline=""))}
    new = not os.path.exists(manifest)
    if not new:
        for r in csv.DictReader(open(manifest, encoding="utf-8", newline="")):
            seen.add(r["title"])
            per_gen_have[(r["make"], r["line"], r["generation"])] += 1
    with open(manifest, "a", encoding="utf-8", newline="") as mf:
        w = csv.writer(mf)
        if new:
            w.writerow(["file", "make", "line", "generation", "title", "author", "license", "source"])
        for make, line in wanted:
            folder = re.sub(r"[^A-Za-z0-9.-]+", "_", f"{make}_{line}")
            os.makedirs(os.path.join(out, folder), exist_ok=True)
            report = []
            for g in sorted(table[(make, line)], key=lambda r: int(r["gen_start"])):
                gen, per_author = g["generation"], collections.Counter()
                key = (make, line, gen)
                for search, must in gen_searches(make, line, gen):
                    if per_gen_have[key] >= per_gen:
                        break
                    for p in candidates(search, search):
                        t = p["title"]
                        ii = (p.get("imageinfo") or [{}])[0]
                        meta = ii.get("extmetadata") or {}
                        lic = (meta.get("LicenseShortName") or {}).get("value", "")
                        author = clean_author((meta.get("Artist") or {}).get("value", ""))
                        if (per_gen_have[key] >= per_gen or t in seen or SKIP.search(t) or SKIP_GENS.search(t) or not re.search(must, t, re.I)
                                or ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 1000 or not OK_LICENCE.match(lic) or per_author[author] >= MAX_PER_AUTHOR):
                            continue
                        name = f"{len(os.listdir(os.path.join(out, folder))):03d}.jpg"
                        try:
                            with urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers={"User-Agent": UA}), timeout=60) as r:
                                data = r.read()
                        except Exception as e:
                            if getattr(e, "code", None) == 429:
                                sys.exit("Wikimedia asked us to slow down (429). Stopped; rerun later to resume.")
                            print("  failed", t, e, flush=True)
                            time.sleep(3)
                            continue
                        with open(os.path.join(out, folder, name), "wb") as f:
                            f.write(data)
                        w.writerow([f"{folder}/{name}", make, line, gen, t, author, lic, ii.get("descriptionurl", "")])
                        mf.flush()
                        seen.add(t)
                        per_author[author] += 1
                        per_gen_have[key] += 1
                        time.sleep(0.5)
                    time.sleep(0.5)
                report.append(f"{gen}={per_gen_have[key]}")
            print(f"{make} {line}: " + " ".join(report), flush=True)

def fetch_backgrounds(out, per_term, terms=BACKGROUND_TERMS, pause=0.5):
    os.makedirs(out, exist_ok=True)
    manifest = os.path.join(out, "manifest.csv")
    seen = set()
    if os.path.exists(manifest):
        seen = {r["title"] for r in csv.DictReader(open(manifest, encoding="utf-8", newline=""))}
    new = not seen
    with open(manifest, "a", encoding="utf-8", newline="") as mf:
        w = csv.writer(mf)
        if new:
            w.writerow(["file", "term", "title", "author", "license", "source"])
        for term in terms:
            have, per_author = 0, collections.Counter()
            for p in candidates(term, f'"{term}"'):
                t = p["title"]
                ii = (p.get("imageinfo") or [{}])[0]
                meta = ii.get("extmetadata") or {}
                lic = (meta.get("LicenseShortName") or {}).get("value", "")
                author = clean_author((meta.get("Artist") or {}).get("value", ""))
                if (have >= per_term or t in seen or SKIP_BACKGROUNDS.search(t) or ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 1000
                        or ii.get("width", 0) < ii.get("height", 1) or not OK_LICENCE.match(lic) or per_author[author] >= 3):
                    continue
                name = f"{len(os.listdir(out)):04d}.jpg"
                try:
                    with urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers={"User-Agent": UA}), timeout=60) as r:
                        data = r.read()
                except Exception as e:
                    if getattr(e, "code", None) == 429:
                        sys.exit("Wikimedia asked us to slow down (429). Stopped; rerun later to resume.")
                    print("  failed", t, e, flush=True)
                    time.sleep(3)
                    continue
                with open(os.path.join(out, name), "wb") as f:
                    f.write(data)
                w.writerow([name, term, t, author, lic, ii.get("descriptionurl", "")])
                mf.flush()
                seen.add(t)
                per_author[author] += 1
                have += 1
                time.sleep(pause)
            print(f"{term}: {have}", flush=True)

def main():
    if sys.argv[1] == "backgrounds":
        fetch_backgrounds(sys.argv[2], int(sys.argv[3]))
        return
    if sys.argv[1] == "night":
        fetch_backgrounds(sys.argv[2], int(sys.argv[3]), NIGHT_TERMS, pause=2.0)
        return
    if sys.argv[1] == "gens":
        wanted = [tuple(x.split("|")) for x in sys.argv[4:]] or TOP_LINES
        top_up(sys.argv[2], int(sys.argv[3]), wanted)
        return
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
                    author = clean_author((meta.get("Artist") or {}).get("value", ""))
                    if per_author[author] >= MAX_PER_AUTHOR:
                        continue
                    per_author[author] += 1
                    name = f"{have:03d}.jpg"
                    try:
                        with urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers={"User-Agent": UA}), timeout=60) as r:
                            data = r.read()
                    except Exception as e:
                        if getattr(e, "code", None) == 429:
                            sys.exit("Wikimedia asked us to slow down (429). Stopped; rerun later to resume.")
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

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
