"""Personal exports (never in git) -> data/my-list.json (public: title, author, status, ISBN).

Sources: Goodreads CSV, Amazon (book orders and the "Libri" wish lists), Instagram saved
collections (names in .env), and data/manual.json for everything else.
data/matches.json fixes single entries: key = ISBN/ASIN or Instagram URL, value =
{"title", "author", ...}, a list of them, null (not a book) or "?" (title not recognisable).
Titles in PRIVATE_TITLES (.env) are never written.

Usage: python -I scripts/import_sources.py
"""
import csv
import glob
import io
import json
import os
import re
import unicodedata
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATI = r"E:\Alessio\Dati-personali"
RANK = {"to read": 0, "maybe read": 1, "reading": 2, "read": 3}
SHELF = {"read": "read", "currently-reading": "reading"}  # other Goodreads shelves = to read


def env():
    out = {}
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            k, _, v = line.strip().partition("=")
            if k and not k.startswith("#"):
                out[k] = [x for x in v.split("|") if x]
    return out


def slug(title):
    """Stable id: main title without subtitle, accents and punctuation."""
    main = re.split(r"[:(]| - ", title)[0]
    plain = unicodedata.normalize("NFKD", main.replace("’", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def clean(title):
    """Product name -> title without subtitle, series and edition."""
    return re.split(r"\s*\(|: |, \d\w+ Edition|\. (?:Con Connect|Ediz)", title)[0].strip()


def latest(*parts):
    return (sorted(glob.glob(os.path.join(DATI, *parts))) or [None])[-1]


def unmojibake(s):  # Meta writes UTF-8 as latin-1
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def goodreads(text):
    for r in csv.DictReader(io.StringIO(text)):
        rating = int(float(r["My Rating"] or 0)) or None
        yield {"title": clean(r["Title"]), "author": " ".join(r["Author"].split()),
               "isbn": re.sub(r"\D", "", r.get("ISBN13") or "") or None,
               "year": int(r["Original Publication Year"]) if (r.get("Original Publication Year") or "").isdigit() else None,
               "status": "read" if rating else SHELF.get(r["Exclusive Shelf"], "to read"), "my_rating": rating, "sure": True}


def amazon(path):
    """Orders whose ASIN is an ISBN-10 (bought = maybe read) and wish lists named "Libri...": (key, entry)."""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith("Your Amazon Orders/Order History.csv"))
        for r in csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))):
            if re.fullmatch(r"\d{9}[\dX]", r["ASIN"]) and r["Order Status"] != "Cancelled":
                yield r["ASIN"], {"title": clean(r["Product Name"]), "isbn": r["ASIN"], "status": "maybe read"}
        for n in z.namelist():
            if not n.endswith("Amazon.Lists.Wishlist.json"):
                continue
            for entry in json.loads(z.read(n)):
                (label, values), = entry.items()
                asin = next((v["ASIN"] for v in values if isinstance(v.get("ASIN"), dict)), None)
                if label.startswith("Libri") and asin:
                    code = asin["ASIN"]
                    isbn = code if re.fullmatch(r"\d{9}[\dX]", code) else None
                    yield code, {"title": clean(asin["Product Name"]), "isbn": isbn, "status": "to read", "unsure": not isbn}


def instagram(path, collections):
    with zipfile.ZipFile(path) as z:
        data = json.loads(z.read("your_instagram_activity/saved/saved_collections.json"))
    for c in data:
        name = next((unmojibake(x.get("value", "")) for x in c["label_values"] if x.get("label") == "Name"), "")
        if name not in collections:
            continue
        for group in (x for x in c["label_values"] if "dict" in x):
            for post in (p["dict"] for p in group["dict"] if "dict" in p):
                f = {x["label"]: unmojibake(x.get("value", "")) for x in post if "label" in x}
                yield f.get("URL"), f.get("Caption", "")


def main():
    conf = env()
    private = {slug(t) for t in conf.get("PRIVATE_TITLES", [])}
    load = lambda f: json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))
    matches, books, todo = load("matches.json"), {}, []

    def add(b):
        key = slug(b["title"])
        if key in private:
            return
        old = books.setdefault(key, {"title": b["title"], "status": b["status"]})
        if b.get("sure"):  # Goodreads: set by Alessio, wins over the guesses of the other sources
            old.update(status=b["status"], sure=True)
        elif not old.get("sure") and RANK[b["status"]] > RANK[old["status"]]:
            old["status"] = b["status"]
        for k in ("author", "isbn", "year", "my_rating", "manual", "instagram"):
            if b.get(k) and not old.get(k):
                old[k] = b[k]

    def fixed(key, base):
        m = matches[key]
        for one in m if isinstance(m, list) else [m]:
            if isinstance(one, dict):
                add({**base, **one})

    for b in load("manual.json"):
        add(b)
    path = latest("goodreads", "*.csv")
    if path:
        for b in goodreads(open(path, encoding="utf-8-sig").read()):
            add(b)
    for key, b in amazon(latest("amazon", "*_all-data-categories.zip")):
        if key in matches:
            fixed(key, b)
        elif b.pop("unsure", False):
            todo.append(f"amazon {key}: {b['title'][:90]}")
        else:
            add(b)
    captions = {}
    for url, caption in instagram(latest("meta", "*instagram*.zip"), set(conf.get("IG_COLLECTIONS", []))):
        captions[url] = caption
        if url in matches:
            fixed(url, {"status": "to read", "instagram": url})
        else:
            todo.append(f"instagram {url}: {caption[:90]!r}")
    os.makedirs(os.path.join(ROOT, "cache"), exist_ok=True)
    json.dump(captions, open(os.path.join(ROOT, "cache", "ig-posts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    out = sorted(({"id": k, **b} for k, b in books.items()), key=lambda b: b["id"])
    json.dump(out, open(os.path.join(ROOT, "data", "my-list.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(out)} books; Goodreads: {'yes' if path else 'no export yet'}; Instagram posts: {len(captions)}")
    print(f"{len(todo)} entries not in matches.json (add the ones that are books):")
    for t in todo:
        print("  " + t)


if __name__ == "__main__":
    # self-check of the parsers that have no real export yet
    row = next(goodreads('Title,Author,ISBN13,My Rating,Exclusive Shelf,Original Publication Year\n"Dune (Dune, #1)",Frank Herbert,"=""9780441013593""",5.0,read,1965\n'))
    assert row == {"title": "Dune", "author": "Frank Herbert", "isbn": "9780441013593", "year": 1965, "status": "read", "my_rating": 5, "sure": True}, row
    assert clean("Robin Hood (Wordsworth Classics)") == "Robin Hood"
    assert slug("Che cos'è la vita? La cellula") == "che-cos-e-la-vita-la-cellula"
    main()
