# Roadmap

<!--
Single file for the project's future and past, read by Projects Overview
(https://alessiomartini.github.io/projects-overview/). Protocol: templates/ROADMAP.md of projects-overview.
-->

## MVP
- [x] Site: grid, filters, sheet per book, light/dark theme, status editable from the site
- [x] Import from Amazon (orders and lists) and books added by hand; covers and details from Open Library
- [x] List of titles approved by Alessio; data and site online: https://alessiomartini.github.io/book-library/
- [ ] `site-notes` deploy with `book-library` in `SITES`, then try the Feedback button
- [x] Goodreads import (84 books, 2026-12-22); its status and rating win over the other sources
- [x] Instagram saved collection of books (10 posts, 4 about a specific book)
- [ ] Alessio corrects the "maybe read" statuses

## Ideas
- [ ] "Catalogues: Music · Films · Books" bar shared by the three sites
- [ ] Add a title from the site when the search finds nothing (same as film-salvati)
- [ ] Film adaptations, linked to film-salvati

## Decisions and things tried
Open Library instead of Google Books: no key, no daily quota (Google Books without a key answers 429).
A title without author is accepted only if identical: the first try matched unrelated books. Known limits: the year can be
that of an edition, and Open Library has no cover for about a third of the books: those are chosen by hand in
`data/covers.json` ({id: url}); `enrich.py` lists the books still without one.
Its subjects are free text, so the genres are a fixed list of keywords in `enrich.py`: approximate.
A bought book is "maybe read": some were gifts and an order does not say whether it was read.

## Log
- 2026-12-24: translated books show the original title first and the edition title below (`data/original-titles.json`, by hand)
- 2026-12-24: note widget 2.1: only the Feedback button stays on the page, the links to the personal site are inside its panel
- 2026-12-24: 67 missing covers added (`data/covers.json`)
- 2026-12-23: Instagram import: 3 books added (Weil, Camus, Sandel), 1 post linked to a book already there; titles inferred from the captions
- 2026-12-23: 189 books published, GitHub Pages on
- 2026-12-22: project started: import, enrichment and site
