# Roadmap

<!--
Single file for the project's future and past, read by Projects Overview
(https://alessiomartini.github.io/projects-overview/). Protocol: templates/ROADMAP.md of projects-overview.
-->

## MVP
- [x] Site: grid, filters, sheet per book, light/dark theme, status editable from the site
- [x] Import from Amazon (orders and lists) and books added by hand; covers and details from Open Library
- [ ] Alessio reviews the list of titles, then the data and the site go online
- [ ] `site-notes` deploy with `book-library` in `SITES`, then try the Feedback button
- [ ] Goodreads import (parser ready, export missing)
- [ ] Instagram saved collection of books (parser ready, new export requested)
- [ ] Alessio corrects the "maybe read" statuses

## Ideas
- [ ] "Catalogues: Music · Films · Books" bar shared by the three sites
- [ ] Add a title from the site when the search finds nothing (same as film-salvati)
- [ ] Film adaptations, linked to film-salvati

## Decisions and things tried
Open Library instead of Google Books: no key, no daily quota (Google Books without a key answers 429).
Its subjects are free text, so the genres are a fixed list of keywords in `enrich.py`: approximate.
A bought book is "maybe read": some were gifts and an order does not say whether it was read.

## Log
- 2026-12-22: project started: import, enrichment and site
