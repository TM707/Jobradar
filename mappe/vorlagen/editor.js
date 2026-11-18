const jid = location.pathname.split('/').filter(Boolean)[1];
const $ = id => document.getElementById(id);
let daten = null, reiter = 'anschreiben', timer = null, polling = null, stand = 'entwurf', schmutzig = false;

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'text') n.textContent = v; else if (k === 'html') n.innerHTML = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v); }
  kids.forEach(k => n.append(k)); return n;
}
function meldung(text, art = '') { $('meldungen').append(el('div', { class: 'hinweis ' + art, html: icon(art === 'ok' ? 'haken' : art === 'info' ? 'info' : 'warn') + `<span>${esc(text)}</span>` })); }

uiKopf('mappen');
$('kopf_unten').innerHTML = `<div class="seitenkopf">
  <div class="titelblock"><a class="zurueck" href="/mappe">${icon('links')}Alle Mappen</a><h1 id="kopf_titel">…</h1><div class="klein leise" id="unterkopf"></div></div>
  <span id="sicher" aria-live="polite"></span>
  <a class="knopf" id="zum_gespraech" href="/mappe/${encodeURIComponent(jid)}/gespraech" title="Anzeige, Anschreiben und deine Notizen für das Gespräch auf einer Seite">${icon('gespraech')}<span>Gespräch vorbereiten</span></a>
  <div class="reiter" role="group" aria-label="Stand der Mappe" id="stand">${[['entwurf', 'Entwurf'], ['geprüft', 'Geprüft'], ['beworben', 'Beworben']].map(([v, n]) => `<button data-stand="${v}" aria-pressed="false">${n}</button>`).join('')}</div>
  <button class="knopf haupt" id="speichern" title="Strg/⌘ + S">${icon('haken')}<span>Speichern &amp; PDFs bauen</span></button></div>`;

function setzeStand(v) { stand = v; document.querySelectorAll('[data-stand]').forEach(b => b.setAttribute('aria-pressed', b.dataset.stand === v)); }
function setzeSchmutzig(b, gespeichert) {
  schmutzig = b;
  $('sicher').innerHTML = b ? `<span class="chip warn">${icon('info')}Ungespeichert</span>` : gespeichert ? `<span class="chip ok">${icon('haken')}Gespeichert</span>` : '';
}
window.addEventListener('beforeunload', e => { if (schmutzig) { e.preventDefault(); e.returnValue = ''; } });

async function laden() {
  try {
    const r = await fetch('/api/mappe/' + jid); daten = await r.json();
    if (!r.ok) throw new Error(daten.fehler || r.status);
  } catch (ex) { meldung('Diese Mappe lässt sich nicht laden: ' + ex.message, 'fehler'); return; }
  const s = daten.stelle || {}, u = daten.unterlagen || {};
  document.title = (s.firma || jid) + ' · Mappe';
  $('kopf_titel').textContent = [s.firma || 'Unbekannte Firma', s.titel].filter(Boolean).join(' · ');
  $('unterkopf').innerHTML = '';
  $('unterkopf').append([s.ort, s.arbeitsmodell, s.anrede ? s.anrede + '-Anrede' : ''].filter(Boolean).join(' · '));
  if (s.url) $('unterkopf').append($('unterkopf').textContent ? ' · ' : '', el('a', { href: s.url, target: '_blank', rel: 'noopener', html: 'Anzeige öffnen ' + icon('extern') }));
  zeigeStelle(s);
  zeigeStatus();
  formular(daten.unterlagen ? u : vorbelegt(s));
  setzeSchmutzig(false);
  if (!daten.unterlagen && !(daten.status || {}).laeuft) meldung('Noch kein Entwurf. Schreib die Texte selbst und speichere, oder nutze unten „Neu entwerfen lassen“.', 'info');
}

// Neue Mappe ohne Entwurf: Empfänger und Betreff aus der Stelle vorschlagen, damit niemand vor leeren Feldern sitzt.
function vorbelegt(s) {
  const zeilen = (s.adresse || s.firma || '').split(/,\s*/).filter(Boolean);
  if (zeilen.length && (s.kontakt || {}).name) zeilen.splice(1, 0, 'z. Hd. ' + s.kontakt.name);
  const titel = (s.titel || '').replace(/\s*\((?:[mwdfx]\/?)+\)/gi, '').trim();
  return { anschreiben: { empfaenger: zeilen.join('\n'), betreff: titel ? 'Bewerbung als ' + titel : '' } };
}

function zeigeStelle(s) {
  const chips = [];
  if (s.fit) chips.push(passung(s.fit, true));
  if (s.arbeitsmodell) chips.push(`<span class="chip">${icon('haus')}${esc(s.arbeitsmodell)}</span>`);
  if (s.ort) chips.push(`<span class="chip">${icon('ort')}${esc(s.ort)}</span>`);
  if (s.gehalt) chips.push(`<span class="chip">${icon('geld')}${esc(s.gehalt)}</span>`);
  if (s.frist) chips.push(`<span class="chip warn">${icon('uhr')}Frist ${esc(s.frist)}</span>`);
  const li = (xs, sym) => (xs || []).map(x => `<li>${icon(sym)}<span>${esc(x)}</span></li>`).join('');
  const k = s.kontakt || {}, zeilen = [];
  if (k.name || k.email) zeilen.push(['Kontakt', [k.name, k.rolle, k.email].filter(Boolean).join(' · ')]);
  if (s.adresse) zeilen.push(['Anschrift', s.adresse]);
  if (s.bewerbungsweg) zeilen.push(['Bewerbungsweg', s.bewerbungsweg]);
  if (s.naechster_schritt) zeilen.push(['Nächster Schritt', s.naechster_schritt]);
  $('stelle').innerHTML = `<div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">${chips.join('')}</div>
    ${(s.warum || []).length || (s.haken || []).length ? `<div class="gruende"><ul class="pro">${li(s.warum, 'haken')}</ul><ul class="contra">${li(s.haken, 'minus')}</ul></div>` : ''}
    ${zeilen.map(([a, b]) => `<div class="label">${a}</div><div>${esc(b)}</div>`).join('')}
    <div class="label">Anzeigentext</div><div class="begruendung">${esc(s.anzeige_text || 'Kein Anzeigentext gespeichert.')}</div>`;
}

function formular(u) {
  const a = u.anschreiben || {}, ll = u.lebenslauf || {}, f = u.formular || {}, sd = daten.stamm;
  setzeStand(u.stand || 'entwurf');
  $('begruendung').textContent = u.begruendung || ''; $('begruendung_box').hidden = !u.begruendung;
  $('notizen').value = u.notizen || '';
  for (const k of ['empfaenger', 'datum', 'betreff', 'anrede', 'gruss']) $(k).value = a[k] || '';
  if (!a.gruss) $('gruss').value = 'Viele Grüße';
  $('absaetze').innerHTML = ''; (a.absaetze && a.absaetze.length ? a.absaetze : ['']).forEach(t => absatz(t));
  $('untertitel').value = ll.untertitel || ''; $('untertitel').placeholder = (sd.person || {}).untertitel || '';
  const over = Object.fromEntries((ll.eintraege || []).map(x => [x.id, x]));
  const aus = new Set(ll.ausblenden || []);
  $('eintraege').innerHTML = '';
  for (const [grp, name] of [['berufserfahrung', 'Berufserfahrung'], ['ausbildung', 'Ausbildung'], ['weiterbildungen', 'Weiterbildungen'], ['ehrenamt', 'Ehrenamt']]) {
    if (!(sd[grp] || []).length) continue;
    $('eintraege').append(el('div', { class: 'gruppe-titel', text: name }));
    for (const x of sd[grp]) {
      const ta = el('textarea', { 'data-eintrag': x.id, rows: x.text ? 4 : 1, placeholder: x.text || '(kein Text)', 'aria-label': 'Text für ' + x.titel }); ta.value = (over[x.id] || {}).text || '';
      const box = el('div', { class: 'eintrag-feld' });
      const knopf = el('button', { class: 'knopf mini still', 'data-aus': x.id, title: 'Für diese Bewerbung ausblenden' });
      const male = an => { knopf.setAttribute('aria-pressed', an); knopf.setAttribute('aria-label', x.titel + (an ? ' wieder einblenden' : ' ausblenden')); knopf.innerHTML = icon(an ? 'auge_aus' : 'auge'); box.classList.toggle('aus', an); };
      knopf.onclick = () => { male(knopf.getAttribute('aria-pressed') !== 'true'); geaendert(); };
      male(aus.has(x.id));
      box.append(el('div', { class: 'eintrag-kopf' }, el('b', { text: x.titel }), el('span', { class: 'zaehler', text: x.zeit || '' }), el('span', { class: 'platz' }), knopf), ta);
      $('eintraege').append(box);
    }
  }
  $('skills').innerHTML = '';
  for (let i = 0; i < 4; i++) {
    const s = (ll.skills || [])[i] || ['', ''], d = (sd.skills || [])[i] || ['', ''];
    const a1 = el('input', { type: 'text', 'data-skill': i, placeholder: d[0], 'aria-label': `Skill ${i + 1}, Bezeichnung` }); a1.value = s[0];
    const a2 = el('input', { type: 'text', 'data-skilltext': i, placeholder: d[1], 'aria-label': `Skill ${i + 1}, Text` }); a2.value = s[1];
    $('skills').append(el('div', { class: 'zeile2' }, a1, a2));
  }
  $('anhaenge').innerHTML = '';
  for (const an of sd.anhaenge || []) {
    const cb = el('input', { type: 'checkbox', 'data-anhang': an.id }); cb.checked = (u.anhaenge || (an.standard ? [an.id] : [])).includes(an.id);
    $('anhaenge').append(el('label', { class: 'haken-zeile' }, cb, an.titel));
  }
  if (!(sd.anhaenge || []).length) $('anhaenge').innerHTML = '<span class="zaehler">Noch keine Anhänge hinterlegt. Zeugnisse trägst du in den <a href="/mappe/stammdaten#anhaenge">Stammdaten</a> ein.</span>';
  for (const k of ['gehalt', 'verfuegbar_ab', 'erfahrung', 'hinweise']) $('f_' + k).value = f[k] || '';
  woerter(); vorschau();
}

function absatz(t = '') {
  const ta = el('textarea', { class: 'abs', 'aria-label': 'Absatz' }); ta.value = t;
  const knopf = (sym, name, fn) => el('button', { class: 'knopf mini still', title: name, 'aria-label': 'Absatz ' + name, html: icon(sym), onclick: fn });
  const box = el('div', { class: 'absatz' }, ta, el('div', { class: 'mini-spalte' },
    knopf('hoch', 'nach oben', () => { if (box.previousElementSibling) { box.parentNode.insertBefore(box, box.previousElementSibling); geaendert(); } }),
    knopf('runter', 'nach unten', () => { if (box.nextElementSibling) { box.parentNode.insertBefore(box.nextElementSibling, box); geaendert(); } }),
    knopf('korb', 'löschen', () => { if (!ta.value.trim() || confirm('Diesen Absatz löschen?')) { box.remove(); geaendert(); } })));
  $('absaetze').append(box); return ta;
}

function sammeln() {
  const v = id => $(id).value.trim();
  const eintraege = [...document.querySelectorAll('[data-eintrag]')].filter(t => t.value.trim()).map(t => ({ id: t.dataset.eintrag, text: t.value.trim() }));
  const skills = [0, 1, 2, 3].map(i => [document.querySelector(`[data-skill="${i}"]`).value.trim(), document.querySelector(`[data-skilltext="${i}"]`).value.trim()]);
  const alt = daten.unterlagen || {};
  return { ...alt, stand,
    anschreiben: { empfaenger: $('empfaenger').value.trim(), datum: v('datum'), betreff: v('betreff'), anrede: v('anrede'),
      absaetze: [...document.querySelectorAll('.abs')].map(t => t.value.trim()).filter(Boolean), gruss: v('gruss') },
    lebenslauf: { untertitel: v('untertitel'), eintraege, skills: skills.every(s => s[0] && s[1]) ? skills : [],
      ausblenden: [...document.querySelectorAll('[data-aus][aria-pressed="true"]')].map(c => c.dataset.aus) },
    anhaenge: [...document.querySelectorAll('[data-anhang]')].filter(c => c.checked).map(c => c.dataset.anhang),
    formular: { gehalt: v('f_gehalt'), verfuegbar_ab: v('f_verfuegbar_ab'), erfahrung: v('f_erfahrung'), hinweise: v('f_hinweise') },
    notizen: $('notizen').value.trim() };
}

function woerter() {
  const n = [...document.querySelectorAll('.abs')].reduce((s, t) => s + (t.value.trim() ? t.value.trim().split(/\s+/).length : 0), 0);
  const art = n > 380 ? 'fehler' : (n >= 260 && n <= 330) ? '' : 'warn';
  $('latte').className = 'messlatte ' + art;
  $('latte').querySelector('.ist').style.width = Math.min(100, n / 420 * 100) + '%';
  $('woerter').textContent = `${n} Wörter · Ziel 260–330` + (n > 380 ? ' · zu lang für eine Seite' : n > 330 ? ' · etwas lang' : n && n < 260 ? ' · noch Platz' : '');
}
function geaendert() { setzeSchmutzig(true); woerter(); clearTimeout(timer); timer = setTimeout(vorschau, 500); }

async function vorschau() {
  if (!daten) return;
  $('vorschau_info').innerHTML = icon('kreis', 'dreh') + ' aktualisiere …';
  try {
    const r = await fetch(`/api/mappe/${jid}/vorschau`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ art: reiter, unterlagen: sammeln() }) });
    if (!r.ok) throw new Error(r.status);
    const y = $('rahmen').contentWindow ? $('rahmen').contentWindow.scrollY : 0;
    $('rahmen').onload = () => { einpassen(); $('rahmen').contentWindow.scrollTo(0, y); };
    $('rahmen').srcdoc = await r.text();
    $('vorschau_info').textContent = schmutzig ? 'Vorschau zeigt deine ungespeicherten Änderungen' : 'Die Vorschau folgt beim Tippen';
  } catch (ex) { $('vorschau_info').textContent = 'Vorschau nicht erreichbar'; }
}
function einpassen() {
  const f = $('rahmen'), d = f.contentDocument; if (!d || !d.body) return;
  d.body.style.background = getComputedStyle(document.documentElement).getPropertyValue('--vorschau');
  d.body.style.zoom = Math.min(1, (f.clientWidth - 24) / 820).toFixed(3);
}
window.addEventListener('resize', einpassen);

async function speichern() {
  if (!daten || $('speichern').disabled) return;
  const knopf = $('speichern'); knopf.disabled = true; knopf.innerHTML = icon('kreis', 'dreh') + '<span>Baue PDFs …</span>'; $('meldungen').innerHTML = '';
  try {
    const u = sammeln();
    const r = await fetch(`/api/mappe/${jid}/speichern`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(u) });
    const d = await r.json();
    if (!r.ok) { meldung('Nicht gespeichert: ' + (d.fehler || r.status), 'fehler'); toast('Speichern hat nicht geklappt.', { art: 'fehler' }); return false; }
    daten.unterlagen = u; setzeSchmutzig(false, true);
    const offen = [...(d.pruefung || []), ...(d.hinweise || [])];
    offen.forEach(x => meldung(x));
    toast(offen.length ? `Gespeichert. ${offen.length} Hinweis${offen.length > 1 ? 'e' : ''} oben prüfen.` : 'Gespeichert, die PDFs sind fertig.', { symbol: offen.length ? 'info' : 'haken' });
    const r2 = await fetch('/api/mappe/' + jid); daten.status = (await r2.json()).status; zeigeStatus();
    $('vorschau_info').textContent = 'Die Vorschau folgt beim Tippen';
    return true;
  } catch (ex) { meldung('Der Server antwortet nicht. Deine Eingaben stehen noch hier, bitte gleich noch einmal speichern.', 'fehler'); return false; }
  finally { knopf.disabled = false; knopf.innerHTML = icon('haken') + '<span>Speichern &amp; PDFs bauen</span>'; }
}

function zeigeStatus() {
  const st = daten.status || {}, n = daten.dateien, s = st.seiten || {};
  $('dl').innerHTML = '';
  if (st.pdf_stand) {
    const box = el('div', { class: 'pdfs' });
    const seiten = (k, max) => !s[k] ? '' : `<span class="chip ${s[k] > max ? 'fehler' : 'ok'}">${s[k]} Seite${s[k] > 1 ? 'n' : ''}</span>`;
    for (const [k, name, chip] of [['anschreiben', 'Anschreiben', seiten('anschreiben', 1)], ['lebenslauf', 'Lebenslauf', seiten('lebenslauf', 2)], ['komplett', 'Alles in einem PDF', '']]) {
      const url = `/mappe/${jid}/pdf/${encodeURIComponent(n[k])}`;
      box.append(el('div', { class: 'pdf', html: `${icon('mappe')}<div class="name"><b>${name}</b><span>${esc(n[k])}</span></div>${chip}
        <a class="knopf nur-icon still" href="${url}?ansehen" target="_blank" title="${name} ansehen" aria-label="${name} ansehen">${icon('auge')}</a>
        <a class="knopf nur-icon" href="${url}" title="${name} herunterladen" aria-label="${name} herunterladen">${icon('laden')}</a>` }));
    }
    $('dl').append(box, el('div', { class: 'zaehler', style: 'margin-top:8px', text: `Gebaut am ${st.pdf_stand.slice(8, 10)}.${st.pdf_stand.slice(5, 7)}. um ${st.pdf_stand.slice(11)} Uhr` }));
    (st.hinweise || []).forEach(h => $('dl').append(el('div', { class: 'hinweis', style: 'margin:8px 0 0', html: icon('warn') + `<span>${esc(h)}</span>` })));
  } else $('dl').append(el('span', { class: 'zaehler', text: 'Noch keine PDFs. „Speichern & PDFs bauen“ erzeugt sie.' }));
  if (st.laeuft) { $('ki_status').innerHTML = icon('kreis', 'dreh') + ` Claude schreibt seit ${esc(st.start || '')} …`; $('neu_entwurf').disabled = true; if (!polling) polling = setInterval(pruefen, 5000); }
  else { $('neu_entwurf').disabled = false; $('ki_status').textContent = st.fehler ? 'Fehler: ' + st.fehler : (st.pruefung || []).join(' · '); }
}
async function pruefen() {
  let d; try { d = await (await fetch('/api/mappe/' + jid)).json(); } catch (ex) { return; }
  if (!d.status.laeuft) { clearInterval(polling); polling = null; $('meldungen').innerHTML = ''; await laden(); meldung(d.status.fehler ? 'Der Entwurf ist fehlgeschlagen: ' + d.status.fehler : 'Der neue Entwurf ist da. Lies ihn in Ruhe durch.', d.status.fehler ? 'fehler' : 'ok'); }
}
async function neuEntwerfen() {
  if (daten.unterlagen && !confirm('Claude überarbeitet den Entwurf. Deine Wünsche werden berücksichtigt, deine Fassung bleibt die Grundlage. Vorher wird gespeichert. Fortfahren?')) return;
  if (daten.unterlagen && !(await speichern())) return;
  const r = await fetch(`/api/mappe/${jid}/entwurf`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ notizen: $('notizen').value }) });
  const d = await r.json(); if (!r.ok) { meldung(d.fehler || 'Fehler', 'fehler'); return; }
  daten.status = { laeuft: true, start: new Date().toTimeString().slice(0, 8) }; zeigeStatus();
}

$('speichern').onclick = speichern;
$('neu_entwurf').onclick = neuEntwerfen;
$('absatz_neu').onclick = () => { absatz('').focus(); geaendert(); };
$('stand').onclick = e => { const b = e.target.closest('[data-stand]'); if (b && b.dataset.stand !== stand) { setzeStand(b.dataset.stand); setzeSchmutzig(true); } };
function zeigeReiter(r) { reiter = r; $('r_a').setAttribute('aria-pressed', r === 'anschreiben'); $('r_l').setAttribute('aria-pressed', r === 'lebenslauf'); vorschau(); }
$('r_a').onclick = () => zeigeReiter('anschreiben');
$('r_l').onclick = () => zeigeReiter('lebenslauf');
document.querySelector('main').addEventListener('input', geaendert);
document.querySelector('main').addEventListener('change', geaendert);
document.querySelectorAll('[data-kopie]').forEach(b => b.onclick = async () => {
  try { await navigator.clipboard.writeText($(b.dataset.kopie).value); b.innerHTML = icon('haken'); toast('Kopiert.'); } catch (ex) { toast('Kopieren hat nicht geklappt.', { art: 'fehler' }); }
  setTimeout(() => b.innerHTML = icon('kopie'), 1200);
});
document.addEventListener('keydown', e => { if ((e.metaKey || e.ctrlKey) && e.key === 's') { e.preventDefault(); speichern(); } });
laden();
