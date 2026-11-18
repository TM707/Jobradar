/* Gemeinsame Bausteine für Jobradar und Bewerbungsmappe: Linien-Symbole, Kopfzeile, Meldungen, Passung, Stand.
   Wird als /mappe/ui.js geladen und von `jobradar.py render` in web/index.html eingebettet. Kein Build-Schritt. */
const SYMBOLE = {
  radar: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12l6.4-6.4"/><circle cx="12" cy="12" r="1"/>',
  liste: '<path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/>',
  mappe: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
  person: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
  extern: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  merken: '<path d="M6 4h12v17l-6-4-6 4z"/>',
  senden: '<path d="M21 3L10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  haken: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  ort: '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  firma: '<path d="M4 21V5a1 1 0 0 1 1-1h9a1 1 0 0 1 1 1v16M15 10h4a1 1 0 0 1 1 1v10M3 21h18M8 8h3M8 12h3M8 16h3"/>',
  haus: '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10M10 20v-6h4v6"/>',
  geld: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5a4.5 4.5 0 1 0 0 7M7.5 11h6M7.5 13.5h5"/>',
  uhr: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  kalender: '<rect x="4" y="5" width="16" height="16" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>',
  schild: '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
  warn: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17.2v.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
  pfeil: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  links: '<path d="M15 6l-6 6 6 6"/>',
  rechts: '<path d="M9 6l6 6-6 6"/>',
  hoch: '<path d="M6 15l6-6 6 6"/>',
  runter: '<path d="M6 9l6 6 6-6"/>',
  laden: '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
  drucker: '<path d="M7 9V4h10v5"/><rect x="4" y="9" width="16" height="8" rx="2"/><path d="M7 14h10v6H7z"/>',
  auge: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.5"/>',
  auge_aus: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.5"/><path d="M4 4l16 16"/>',
  kopie: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h8"/>',
  korb: '<path d="M4 7h16M10 4h4M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
  funke: '<path d="M11 3l1.9 5.6L18.5 10.5l-5.6 1.9L11 18l-1.9-5.6L3.5 10.5l5.6-1.9z"/><path d="M19 15v5M16.5 17.5h5"/>',
  gespraech: '<path d="M20 12a8 8 0 0 1-11.8 7L4 20l1-4.2A8 8 0 1 1 20 12z"/>',
  glocke: '<path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
  archiv: '<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9M10 13h4"/>',
  kreis: '<circle cx="12" cy="12" r="9" stroke-dasharray="42 15"/>',
};
const icon = (name, extra = '') => `<svg class="i ${extra}" viewBox="0 0 24 24" aria-hidden="true">${SYMBOLE[name] || ''}</svg>`;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* Kopfzeile mit den drei Bereichen. basis = '' (über den Server) oder 'http://localhost:PORT' (als Datei geöffnet). */
function uiKopf(aktiv, basis = '') {
  const nav = [['stellen', '/', 'liste', 'Stellen'], ['mappen', '/mappe', 'mappe', 'Mappen'], ['stammdaten', '/mappe/stammdaten', 'person', 'Stammdaten']];
  document.getElementById('kopf').innerHTML = `<div class="kopf-innen"><div class="kopf-zeile">
    <a class="marke" href="${basis}/">${icon('radar')}Jobradar</a>
    <nav class="hauptnav" aria-label="Bereiche">${nav.map(([k, href, i, name]) =>
      `<a href="${basis}${href}"${k === aktiv ? ' aria-current="page"' : ''}>${icon(i)}<span>${name}</span></a>`).join('')}</nav>
    <div class="kopf-rechts" id="kopf_rechts"></div></div><div id="kopf_unten"></div></div>`;
}

/* Kurze Meldung unten, optional mit einer Aktion (z. B. „Rückgängig“). */
function toast(text, o = {}) {
  let box = document.querySelector('.toasts');
  if (!box) { box = document.createElement('div'); box.className = 'toasts'; box.setAttribute('role', 'status'); box.setAttribute('aria-live', 'polite'); document.body.append(box); }
  const t = document.createElement('div'); t.className = 'toast ' + (o.art || '');
  t.innerHTML = icon(o.art === 'fehler' ? 'warn' : (o.symbol || 'haken')) + `<span>${esc(text)}</span>`;
  const weg = () => t.remove();
  if (o.aktion) { const b = document.createElement('button'); b.textContent = o.aktion; b.onclick = () => { weg(); o.fn(); }; t.append(b); }
  while (box.children.length > 1) box.firstChild.remove();
  box.append(t); setTimeout(weg, o.dauer || (o.aktion ? 7000 : 3500));
}

/* Passung 1–5 als Zahl mit fünf Balken. */
function passung(fit, klein) {
  const n = Math.max(0, Math.min(5, Number(fit) || 0));
  return `<div class="pass p${n}${klein ? ' klein' : ''}" title="Passung ${n} von 5"><b>${n || '–'}</b><span class="balken">${[1, 2, 3, 4, 5].map(i => `<i class="${i <= n ? 'an' : ''}"></i>`).join('')}</span><span class="nur-vorleser">Passung ${n} von 5</span></div>`;
}

/* Stand einer Mappe als farbige Pille. */
const STAND = { 'entwurf': ['entwurf', 'Entwurf'], 'geprüft': ['geprueft', 'Geprüft'], 'beworben': ['beworben', 'Beworben'], 'läuft': ['laeuft', 'KI schreibt'],
  'fehler': ['fehler', 'Fehler'], 'vorbereitet': ['', 'Noch kein Entwurf'] };
const standPille = s => { const [k, name] = STAND[s] || ['', s || '–']; return `<span class="pille ${k}">${esc(name)}</span>`; };

/* Symbole in statischem HTML: <i data-i="name"></i> */
function uiSymbole(wurzel = document) { wurzel.querySelectorAll('i[data-i]').forEach(n => { n.outerHTML = icon(n.dataset.i); }); }
document.addEventListener('DOMContentLoaded', () => uiSymbole());
