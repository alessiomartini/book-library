# Book Library

My books: read, reading, to read, with cover, author, year, length, genre and description.
A personal catalogue without the social part of Goodreads. Sister sites: [film-salvati](https://github.com/alessiomartini/film-salvati), [music-library](https://github.com/alessiomartini/music-library).

Static site with no build step (`index.html`, `app.js`, `style.css`) + two Python scripts (stdlib only).

## Updating

```bash
python -I scripts/import_sources.py   # personal exports -> data/my-list.json
python -I scripts/enrich.py           # Open Library -> data/library.json
```

- `import_sources.py` reads the latest exports in `E:\Alessio\Dati-personali`: Goodreads (`goodreads/*.csv`),
  Amazon (book orders and the "Libri" lists), Instagram saved collections (names in `.env`). It prints the entries
  it cannot recognise: the books among them go in `data/matches.json`.
- Anything else goes in `data/manual.json`: `{title, author, status}`.
- `enrich.py` keeps the answers in `cache/` (gitignored); `--refresh` downloads them again.

Statuses: `to read`, `maybe read` (bought or owned, not known whether read), `reading`, `read`.

## Changing a status

On the site: **Edit**, then the GitHub token (fine-grained, this repo only, Contents read and write).
The choices go in `data/overrides.json`, which wins over the scripts.

## Local preview

```bash
python -m http.server 8771
```

## Privacy

The raw exports never enter the repo. Titles in `PRIVATE_TITLES` (`.env`, gitignored) are never written to `data/`.
Feedback: `js/notes-widget.js`, stored in the shared `site-notes` backend.
