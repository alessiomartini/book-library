// Book Library: grid + filters + sheet (#/b/<id>). Data: data/library.json (scripts/enrich.py).
// Same structure as film-salvati.
'use strict';

const $ = (s) => document.querySelector(s);
const form = $('#filters');
const grid = $('#grid');
const sheet = $('#sheet');
let all = [];

// Status editable by Alessio: data/overrides.json ({id: status}) in the repo, written with the GitHub API
// and a fine-grained token (Contents of this repo only) kept in his browser. No backend.
const REPO_API = 'https://api.github.com/repos/alessiomartini/book-library/contents/data/overrides.json';
const STATUSES = [['to read', 'To read'], ['maybe read', 'Maybe'], ['reading', 'Reading'], ['read', 'Read']];
const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* storage off */ } },
};
let token = store.get('book-library.token');
let pending = JSON.parse(store.get('book-library.pending') || '{}');
let saveTimer;

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const by = (b) => b.authors.join(', ');
// Title in the original language; for translated books the title of Alessio's edition goes below it.
const name = (b) => b.original_title || b.title;
const edition = (b) => (b.original_title ? b.title : '');

async function load() {
  const json = (f) => fetch(f, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const [books, saved] = await Promise.all([json('data/library.json'), json('data/overrides.json')]);
  const ov = { ...saved, ...pending };
  return (books || []).map((b) => ({ genres: [], authors: [], links: {}, ...b, status: ov[b.id] || b.status }));
}

function filtered() {
  const f = Object.fromEntries(new FormData(form));
  const statuses = new FormData(form).getAll('status'); // combinable; none = all
  const q = f.q.trim().toLowerCase();
  const surname = (b) => (b.authors[0] || '~').split(' ').pop();
  const order = {
    title: () => 0,
    author: (a, b) => surname(a).localeCompare(surname(b)),
    year: (a, b) => (b.year || 0) - (a.year || 0),
    old: (a, b) => (a.year || 9999) - (b.year || 9999),
    rating: (a, b) => (b.rating || 0) - (a.rating || 0),
    mine: (a, b) => (b.my_rating || 0) - (a.my_rating || 0),
  }[f.sort];
  return all.filter((b) =>
    (!q || [b.title, b.original_title, ...b.authors].join(' ').toLowerCase().includes(q)) &&
    (!statuses.length || statuses.includes(b.status)) &&
    (!f.genre || b.genres.includes(f.genre)) &&
    (!f.pages || (b.pages && b.pages <= +f.pages)))
    .sort((a, b) => order(a, b) || name(a).localeCompare(name(b)));
}

function setStatus(id, status) {
  const t = all.find((x) => x.id === id);
  if (!t || t.status === status) return;
  t.status = status;
  pending[id] = status;
  store.set('book-library.pending', JSON.stringify(pending));
  saveInfo(`${Object.keys(pending).length} unsaved…`);
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flush, 2500); // one commit for a burst of clicks
  render();
  if (sheet.open) openSheet(t);
}

function saveInfo(text) { $('#save-info').textContent = text; }

const b64 = (s) => btoa(String.fromCharCode(...new TextEncoder().encode(s)));
const unb64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\n/g, '')), (c) => c.charCodeAt(0)));

async function flush() {
  const batch = { ...pending };
  const n = Object.keys(batch).length;
  if (!n || !token) return;
  const headers = { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json' };
  saveInfo('Saving…');
  try {
    const cur = await fetch(REPO_API + '?ref=main', { headers, cache: 'no-store' });
    if (!cur.ok) throw new Error(`GitHub ${cur.status}`);
    const file = await cur.json();
    const data = { ...JSON.parse(unb64(file.content)), ...batch };
    const sorted = Object.fromEntries(Object.keys(data).sort().map((k) => [k, data[k]]));
    const put = await fetch(REPO_API, {
      method: 'PUT', headers,
      body: JSON.stringify({ message: `Status of ${n} books from the site`, content: b64(JSON.stringify(sorted, null, 1) + '\n'), sha: file.sha, branch: 'main' }),
    });
    if (!put.ok) throw new Error(`GitHub ${put.status}`);
    for (const k in batch) if (pending[k] === batch[k]) delete pending[k];
    store.set('book-library.pending', JSON.stringify(pending));
    const left = Object.keys(pending).length;
    saveInfo(left ? `${left} unsaved…` : 'Saved');
    if (left) saveTimer = setTimeout(flush, 2500);
  } catch (err) {
    // never lose a click: kept in the browser, retried at the next change or reload
    saveInfo(`Not saved (${err.message}), kept in this browser`);
  }
}

function statusButtons(b) {
  return `<div class="status-row">${STATUSES.map(([s, label]) =>
    `<button type="button" data-set="${s}" data-id="${esc(b.id)}" class="${b.status === s ? 'on' : ''}">${label}</button>`).join('')}</div>`;
}

const BADGE = {
  read: '<span class="status s-done">✓ Read</span>',
  reading: '<span class="status s-now">Reading</span>',
  'maybe read': '<span class="status s-maybe">Maybe read</span>',
};
const cover = (b) => (b.cover ? `<img src="${esc(b.cover)}" alt="" loading="lazy">` : `<span dir="auto">${esc(name(b))}</span>`);

function render() {
  const list = filtered();
  $('#count').textContent = `${list.length} of ${all.length} books`;
  grid.innerHTML = list.map((b) => `
    <div class="cell">
    <button class="card" type="button" data-id="${esc(b.id)}">
      <div class="poster">
        ${BADGE[b.status] || ''}
        ${b.check ? '<span class="badge check" title="Matched by title only, to be confirmed">?</span>' : ''}
        ${cover(b)}
      </div>
      <div class="name" dir="auto">${esc(name(b))}</div>
      ${edition(b) ? `<div class="en"><i>${esc(edition(b))}</i></div>` : ''}
      <div class="en">${esc(by(b))}</div>
      <div class="meta">${[b.year, b.pages && `${b.pages} p.`, b.rating && `★ ${b.rating}`, b.my_rating && `me ${b.my_rating}/5`].filter(Boolean).join(' · ')}</div>
    </button>
    ${token ? statusButtons(b) : ''}
    </div>`).join('');
}

function openSheet(b) {
  const q = encodeURIComponent(`${b.title} ${b.authors[0] || ''}`);
  const links = [['Open Library', b.links.openlibrary], ['Goodreads', `https://www.goodreads.com/search?q=${b.isbn || q}`],
    ['Instagram post', b.instagram]].filter(([, u]) => u).map(([n, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${n}</a>`).join(' · ');
  $('#sheet-body').innerHTML = `
    <button class="close" type="button" aria-label="Close">×</button>
    <div class="sheet-head">
      <div class="poster">${cover(b)}</div>
      <div>
        <h2 dir="auto">${esc(name(b))}</h2>
        ${edition(b) ? `<p class="orig">${esc(edition(b))}</p>` : ''}
        <p><strong>${esc(by(b))}</strong></p>
        <p class="muted">${[b.year, b.pages && `${b.pages} pages`].filter(Boolean).join(' · ')}</p>
        ${b.genres.length ? `<ul class="chips">${b.genres.map((g) => `<li>${esc(g)}</li>`).join('')}</ul>` : ''}
        ${b.rating ? `<p><strong>Open Library readers:</strong> ${b.rating}/5</p>` : ''}
        ${b.my_rating ? `<p><strong>Me:</strong> ${b.my_rating}/5</p>` : ''}
        <p><strong>Status:</strong> ${esc(b.status[0].toUpperCase() + b.status.slice(1))}</p>
        ${token ? statusButtons(b) : ''}
        ${b.check ? '<p class="muted">Matched by title only: details to be confirmed.</p>' : ''}
      </div>
    </div>
    ${b.overview ? `<section><h3>About</h3><p>${esc(b.overview)}</p></section>` : ''}
    <section><h3>Pages</h3><p>${links}</p></section>`;
  $('#sheet-body .close').onclick = () => sheet.close();
  if (!sheet.open) sheet.showModal();
  sheet.scrollTop = 0;
}

const current = () => all.find((b) => b.id === decodeURIComponent(location.hash.match(/^#\/b\/(.+)/)?.[1] || ''));
function route() {
  const b = current();
  if (b) openSheet(b);
  else if (sheet.open) sheet.close();
}

// Attached to the Feedback notes (js/notes-widget.js).
window.SiteNotes.setContext(() => {
  const f = Object.fromEntries([...new FormData(form)].filter(([, v]) => v));
  f.status = new FormData(form).getAll('status').join(', ');
  return { filters: f, title: current()?.title };
});

document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-set]');
  if (b) setStatus(b.dataset.id, b.dataset.set);
});

// Theme: follows the system until one is chosen (applied in index.html before the CSS).
const root = document.documentElement;
const sysDark = matchMedia('(prefers-color-scheme: dark)');
const isDark = () => (root.dataset.theme ? root.dataset.theme === 'dark' : sysDark.matches);
function themeLabel() {
  $('#theme').textContent = isDark() ? '☀ Light' : '☾ Dark';
  $('#theme').setAttribute('aria-label', isDark() ? 'Switch to light mode' : 'Switch to dark mode');
}
$('#theme').addEventListener('click', () => {
  root.dataset.theme = isDark() ? 'light' : 'dark';
  store.set('book-library.theme', root.dataset.theme);
  themeLabel();
});
sysDark.addEventListener('change', themeLabel);
themeLabel();

$('#edit').addEventListener('click', () => {
  if (token) {
    if (!confirm('Stop editing on this browser? The GitHub token will be removed from it.')) return;
    token = null;
  } else {
    token = (prompt('GitHub token (fine-grained, Contents read/write on book-library only):') || '').trim() || null;
  }
  store.set('book-library.token', token);
  $('#edit').textContent = token ? 'Stop editing' : 'Edit';
  render();
  if (token) flush();
});

grid.addEventListener('click', (e) => {
  const card = e.target.closest('.card');
  if (card) location.hash = `#/b/${encodeURIComponent(card.dataset.id)}`;
});
sheet.addEventListener('close', () => { if (location.hash) history.pushState('', '', location.pathname + location.search); });
sheet.addEventListener('click', (e) => { if (e.target === sheet) sheet.close(); });
form.addEventListener('input', render);
window.addEventListener('hashchange', route);

load().then((data) => {
  all = data;
  for (const g of [...new Set(all.flatMap((b) => b.genres))].sort()) form.elements.genre.add(new Option(g, g));
  $('#edit').textContent = token ? 'Stop editing' : 'Edit';
  if (Object.keys(pending).length) saveInfo(`${Object.keys(pending).length} unsaved…`);
  render();
  route();
  flush();
});
