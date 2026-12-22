# Claude Code instructions

Public catalogue of Alessio's books. Static site, no build; same structure as `film-salvati`. Details in `README.md`.

- The repo is public: never commit file names, paths or where a book came from, and never write in a tracked file
  a title listed in `PRIVATE_TITLES` (`.env`). New titles that touch private life: ask Alessio before publishing.
- Instagram captions stay in `cache/` only. For new posts read `cache/ig-posts.json` and add the rows to `data/matches.json`.
- Book ids are slugs of the main title and are the keys of `data/overrides.json`: changing a title changes its id.
- `data/overrides.json` is written by the site: `git pull --rebase` before working.
- Scripts with `python -I`. Check: `node --check app.js`, preview `book-library` (port 8771), desktop and mobile.
