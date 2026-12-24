"""data/my-list.json -> data/library.json, enriched with Open Library (no key needed).

Raw answers stay in cache/ol/ (gitignored): running it again only costs the new titles.
Usage: python -I scripts/enrich.py [--refresh]
"""
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "ol")
RANK = {"to read": 0, "maybe read": 1, "reading": 2, "read": 3}  # as in import_sources.py
FIELDS = "key,title,author_name,first_publish_year,cover_i,subject,number_of_pages_median,ratings_average,ratings_count,editions,editions.title,editions.cover_i"
# Open Library subjects are free text: the site shows only these genres.
GENRES = [("Physics", r"physic|quantum|relativity|thermodynam"), ("Mathematics", r"mathemat|algebra|calculus|geometry|probabilit|statistic|functional analysis|group theory"),
          ("Biology", r"biolog|evolution|genetic"), ("Economics & finance", r"econom|financ|money|securities|investment|market"),
          ("Politics", r"politic|anarch|fascis|government|propaganda"), ("History", r"\bhistory\b|histori|world war"),
          ("Philosophy", r"philosoph|ethic|stoic"), ("Psychology", r"psycholog|psychoanaly|mental|loneliness"),
          ("Biography", r"biograph|autobiograph|memoir"), ("Mystery & crime", r"detective|mystery|crime|thriller|mafia"),
          ("Science", r"\bscience\b|scientist|chemistry|atomic"), ("Fiction", r"fiction|novel|romanzo|short stories|stories")]


def get(path, refresh=False, **params):
    url = "https://openlibrary.org" + path + ("?" + urllib.parse.urlencode(params) if params else "")
    file = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(file) and not refresh:
        return json.load(open(file, encoding="utf-8"))
    req = urllib.request.Request(url, headers={"User-Agent": "book-catalogue/0.1 (personal catalogue)"})
    for wait in (3, 10, 0):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = json.load(r)
            break
        except (urllib.error.URLError, TimeoutError):
            if not wait:
                raise
            time.sleep(wait)
    time.sleep(1)  # Open Library: 1 request/s without contact details
    os.makedirs(CACHE, exist_ok=True)
    json.dump(data, open(file, "w", encoding="utf-8"), ensure_ascii=False)
    return data


def plain(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def find(b, refresh):
    """(work, sure): by ISBN, then title + author; without an author, title alone if identical (not sure)."""
    if b.get("manual"):  # known to match the wrong work
        return None, False
    title = re.split(r"[:(]|\. ", b["title"])[0].strip()
    tries = [({"isbn": b["isbn"]}, True)] if b.get("isbn") else []
    if b.get("author"):
        author = b["author"].split(";")[0].split(",")[0]
        # full title first: two books by one author can share the main title
        tries += [({"title": t, "author": author}, True) for t in dict.fromkeys([b["title"].replace(":", ""), title])]
    else:
        tries.append(({"title": title}, False))
    for params, sure in tries:
        docs = get("/search.json", refresh, **params, limit=1, fields=FIELDS)["docs"]
        if docs and (sure or plain(docs[0]["title"]) in (plain(title), plain(b["title"]))):
            return docs[0], sure
    return None, False


def enrich(b, refresh):
    w, sure = find(b, refresh)
    out = {**b, "genres": [], "authors": [a.strip() for a in b["author"].split(";")] if b.get("author") else []}
    if not w:
        return out, None
    edition = (w.get("editions", {}).get("docs") or [{}])[0] if b.get("isbn") else {}
    cover = edition.get("cover_i") or w.get("cover_i")
    text = get(w["key"] + ".json", refresh).get("description") or ""
    text = text["value"] if isinstance(text, dict) else text
    subjects = " | ".join(w.get("subject", [])).lower()
    out.update(
        authors=out["authors"] or list(dict.fromkeys(w.get("author_name", [])))[:3],
        year=b.get("year") or w.get("first_publish_year"),
        pages=w.get("number_of_pages_median"),
        cover=f"https://covers.openlibrary.org/b/id/{cover}-M.jpg" if cover and cover > 0 else None,
        genres=[g for g, rx in GENRES if re.search(rx, subjects)][:4],
        rating=round(w["ratings_average"], 1) if w.get("ratings_count", 0) >= 5 else None,
        overview=re.split(r"\n-{3,}|\(\[source\]|\[Source", text)[0].strip()[:1500],
        links={"openlibrary": "https://openlibrary.org" + w["key"]})
    if not sure:
        out["check"] = True  # matched by title only: to be confirmed
    return out, w["key"]


def main():
    refresh = "--refresh" in sys.argv
    mine = json.load(open(os.path.join(ROOT, "data", "my-list.json"), encoding="utf-8"))
    covers = json.load(open(os.path.join(ROOT, "data", "covers.json"), encoding="utf-8"))  # {id: url}, chosen by hand
    # {id: title}, only for translated books: the title Open Library gives is often that of another translation
    originals = json.load(open(os.path.join(ROOT, "data", "original-titles.json"), encoding="utf-8"))
    lib, by_work, missing = [], {}, []
    for i, b in enumerate(mine, 1):
        book, key = enrich(b, refresh)
        if b["id"] in originals:
            book["original_title"] = originals[b["id"]]
        book["cover"] = covers.get(b["id"]) or book.get("cover")
        if i % 20 == 0:
            print(f"{i}/{len(mine)}", flush=True)
        if not key:
            missing.append(b["title"])
        elif key in by_work:  # same work from two sources (e.g. Italian and English edition)
            old = by_work[key]
            if bool(old.get("sure")) == bool(book.get("sure")):
                old["status"] = max(old["status"], book["status"], key=RANK.get)
            elif book.get("sure"):
                old.update(status=book["status"], sure=True)
            old["my_rating"] = old.get("my_rating") or book.get("my_rating")
            print("  merged:", b["title"], "->", old["title"])
            continue
        else:
            by_work[key] = book
        lib.append(book)
    json.dump(lib, open(os.path.join(ROOT, "data", "library.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"library.json: {len(lib)} books, {sum(1 for b in lib if b.get('cover'))} covers, {sum(1 for b in lib if b.get('check'))} to check")
    print("no cover (add it to data/covers.json):", [b["id"] for b in lib if not b.get("cover")])
    print("not found:", missing)


if __name__ == "__main__":
    main()
