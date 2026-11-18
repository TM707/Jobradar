const jid = location.pathname.split('/').filter(Boolean)[1];
const $ = id => document.getElementById(id);
let daten = null, reiter = 'anschreiben', timer = null, polling = null;

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'text') n.textContent = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v); }
  kids.forEach(k => n.append(k)); return n;
}
function meldung(text, art = '') { $('meldungen').append(el('div', { class: 'hinweis ' + art, text })); }

async function laden() {
  const r = await fetch('/api/mappe/' + jid); daten = await r.json();
  const s = daten.stelle || {}, u = daten.unterlagen || {}, sd = daten.stamm;
  document.title = 'Mappe · ' + (s.firma || jid);
  $('kopf').textContent = (s.firma || 'Unbekannte Firma') + ' · ' + (s.titel || '');
  $('unterkopf').innerHTML = '';
  if (s.url) $('unterkopf').append(el('a', { href: s.url, target: '_blank', text: 'Anzeige öffnen' }), ' · ');
  $('unterkopf').append([s.ort, s.arbeitsmodell, s.anrede ? s.anrede + '-Anrede' : ''].filter(Boolean).join(' · '));
  $('anzeige').textContent = s.anzeige_text || '(kein Anzeigentext gespeichert)';
  zeigeStatus();
  if (!daten.unterlagen) { formular({}); if (!(daten.status || {}).laeuft) meldung('Noch kein Entwurf. „Neu entwerfen lassen“ startet die KI (dauert 2–5 Minuten).'); return; }
  formular(u);
}

function formular(u) {
  const a = u.anschreiben || {}, ll = u.lebenslauf || {}, f = u.formular || {}, sd = daten.stamm;
  $('stand').value = u.stand || 'entwurf';
  $('begruendung').textContent = u.begruendung || '';
  $('notizen').value = u.notizen || '';
  for (const k of ['empfaenger', 'datum', 'betreff', 'anrede', 'gruss']) $(k).value = a[k] || '';
  if (!a.gruss) $('gruss').value = 'Viele Grüße';
  $('absaetze').innerHTML = ''; (a.absaetze || ['']).forEach(t => absatz(t));
  $('untertitel').value = ll.untertitel || ''; $('untertitel').placeholder = sd.person.untertitel;
  const over = Object.fromEntries((ll.eintraege || []).map(x => [x.id, x]));
  const aus = new Set(ll.ausblenden || []);
  $('eintraege').innerHTML = '';
  for (const grp of ['berufserfahrung', 'weiterbildungen', 'ehrenamt']) for (const x of sd[grp] || []) {
    const ta = el('textarea', { 'data-eintrag': x.id, rows: x.text ? 4 : 1, placeholder: x.text || '(kein Text)' }); ta.value = (over[x.id] || {}).text || '';
    const cb = el('input', { type: 'checkbox', 'data-aus': x.id }); cb.checked = aus.has(x.id);
    $('eintraege').append(el('label', {}, el('b', { text: x.titel }), ' · ' + x.zeit + '  ', el('span', {}, cb, ' ausblenden')), ta);
  }
  $('skills').innerHTML = '';
  for (let i = 0; i < 4; i++) {
    const s = (ll.skills || [])[i] || ['', ''], d = sd.skills[i] || ['', ''];
    const a1 = el('input', { type: 'text', 'data-skill': i, placeholder: d[0] }); a1.value = s[0];
    const a2 = el('input', { type: 'text', 'data-skilltext': i, placeholder: d[1] }); a2.value = s[1];
    $('skills').append(el('div', { class: 'zeile2' }, a1, a2));
  }
  $('anhaenge').innerHTML = '';
  for (const an of sd.anhaenge || []) {
    const cb = el('input', { type: 'checkbox', 'data-anhang': an.id }); cb.checked = (u.anhaenge || (an.standard ? [an.id] : [])).includes(an.id);
    $('anhaenge').append(el('label', {}, cb, ' ' + an.titel));
  }
  for (const k of ['gehalt', 'verfuegbar_ab', 'erfahrung', 'hinweise']) $('f_' + k).value = f[k] || '';
  woerter(); vorschau();
}

function absatz(t = '') {
  const ta = el('textarea', { class: 'abs' }); ta.value = t;
  const box = el('div', { class: 'absatz' }, ta, el('div', { class: 'mini' },
    el('button', { title: 'nach oben', text: '↑', onclick: () => box.previousElementSibling && box.parentNode.insertBefore(box, box.previousElementSibling) && geaendert() }),
    el('button', { title: 'nach unten', text: '↓', onclick: () => box.nextElementSibling && box.parentNode.insertBefore(box.nextElementSibling, box) && geaendert() }),
    el('button', { title: 'löschen', text: '✕', onclick: () => { box.remove(); geaendert(); } })));
  $('absaetze').append(box); return ta;
}

function sammeln() {
  const v = id => $(id).value.trim();
  const eintraege = [...document.querySelectorAll('[data-eintrag]')].filter(t => t.value.trim()).map(t => ({ id: t.dataset.eintrag, text: t.value.trim() }));
  const skills = [0, 1, 2, 3].map(i => [document.querySelector(`[data-skill="${i}"]`).value.trim(), document.querySelector(`[data-skilltext="${i}"]`).value.trim()]);
  const alt = daten.unterlagen || {};
  return { ...alt, stand: $('stand').value,
    anschreiben: { empfaenger: $('empfaenger').value.trim(), datum: v('datum'), betreff: v('betreff'), anrede: v('anrede'),
      absaetze: [...document.querySelectorAll('.abs')].map(t => t.value.trim()).filter(Boolean), gruss: v('gruss') },
    lebenslauf: { untertitel: v('untertitel'), eintraege, skills: skills.every(s => s[0] && s[1]) ? skills : [],
      ausblenden: [...document.querySelectorAll('[data-aus]')].filter(c => c.checked).map(c => c.dataset.aus) },
    anhaenge: [...document.querySelectorAll('[data-anhang]')].filter(c => c.checked).map(c => c.dataset.anhang),
    formular: { gehalt: v('f_gehalt'), verfuegbar_ab: v('f_verfuegbar_ab'), erfahrung: v('f_erfahrung'), hinweise: v('f_hinweise') },
    notizen: $('notizen').value.trim() };
}

function woerter() {
  const n = [...document.querySelectorAll('.abs')].reduce((s, t) => s + (t.value.trim() ? t.value.trim().split(/\s+/).length : 0), 0);
  $('woerter').textContent = `· ${n} Wörter (Ziel 260–330)`;
}
function geaendert() { woerter(); clearTimeout(timer); timer = setTimeout(vorschau, 500); }

async function vorschau() {
  const r = await fetch(`/api/mappe/${jid}/vorschau`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ art: reiter, unterlagen: sammeln() }) });
  if (r.ok) { const y = $('rahmen').contentWindow ? $('rahmen').contentWindow.scrollY : 0; $('rahmen').srcdoc = await r.text(); $('rahmen').onload = () => { einpassen(); $('rahmen').contentWindow.scrollTo(0, y); }; }
}
function einpassen() {
  const f = $('rahmen'), d = f.contentDocument; if (!d || !d.body) return;
  d.body.style.zoom = Math.min(1, (f.clientWidth - 24) / 820).toFixed(3);
}
window.addEventListener('resize', einpassen);

async function speichern() {
  $('speichern').disabled = true; $('speichern').textContent = 'Baue PDFs …'; $('meldungen').innerHTML = '';
  try {
    const r = await fetch(`/api/mappe/${jid}/speichern`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(sammeln()) });
    const d = await r.json();
    if (!r.ok) { meldung('Fehler: ' + (d.fehler || r.status), 'fehler'); return; }
    daten.unterlagen = sammeln();
    (d.pruefung || []).forEach(x => meldung(x)); (d.hinweise || []).forEach(x => meldung(x));
    if (!(d.pruefung || []).length && !(d.hinweise || []).length) meldung('Gespeichert, PDFs sind fertig.', 'ok');
    const r2 = await fetch('/api/mappe/' + jid); daten.status = (await r2.json()).status; zeigeStatus();
  } finally { $('speichern').disabled = false; $('speichern').textContent = 'Speichern & PDFs bauen'; }
}

function zeigeStatus() {
  const st = daten.status || {}, n = daten.dateien;
  $('dl').innerHTML = '';
  if (st.pdf_stand) {
    for (const [k, name] of [['anschreiben', 'Anschreiben'], ['lebenslauf', 'Lebenslauf'], ['komplett', 'Alles in einem PDF']]) {
      const url = `/mappe/${jid}/pdf/${encodeURIComponent(n[k])}`;
      $('dl').append(el('div', { class: 'feldzeile', style: 'margin:4px 0' }, el('a', { class: 'knopf haupt', href: url, text: '⬇ ' + name }), el('a', { href: url + '?ansehen', target: '_blank', text: 'ansehen' }), el('span', { class: 'zaehler', text: n[k] })));
    }
    const s = st.seiten || {};
    $('dl').append(el('div', { class: 'zaehler', text: `Stand ${st.pdf_stand} · Anschreiben ${s.anschreiben || '?'} Seite(n), Lebenslauf ${s.lebenslauf || '?'}` }));
    (st.hinweise || []).forEach(h => $('dl').append(el('div', { class: 'hinweis', text: h })));
  }
  if (st.fehler) $('ki_status').textContent = 'Fehler: ' + st.fehler;
  if (st.laeuft) { $('ki_status').textContent = 'KI schreibt seit ' + st.start + ' …'; $('neu_entwurf').disabled = true; if (!polling) polling = setInterval(pruefen, 5000); }
  else { $('neu_entwurf').disabled = false; if (!st.fehler) $('ki_status').textContent = (st.pruefung || []).join(' · '); }
}
async function pruefen() {
  const d = await (await fetch('/api/mappe/' + jid)).json();
  if (!d.status.laeuft) { clearInterval(polling); polling = null; $('meldungen').innerHTML = ''; daten = d; await laden(); meldung(d.status.fehler ? 'KI-Entwurf fehlgeschlagen: ' + d.status.fehler : 'Neuer KI-Entwurf ist da.', d.status.fehler ? 'fehler' : 'ok'); }
}
async function neuEntwerfen() {
  if (daten.unterlagen && !confirm('Die KI überarbeitet den Entwurf (deine Wünsche oben werden berücksichtigt, deine Änderungen bleiben die Grundlage). Vorher speichern?')) return;
  if (daten.unterlagen) await speichern();
  const r = await fetch(`/api/mappe/${jid}/entwurf`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ notizen: $('notizen').value }) });
  const d = await r.json(); if (!r.ok) { meldung(d.fehler || 'Fehler', 'fehler'); return; }
  daten.status = { laeuft: true, start: new Date().toTimeString().slice(0, 8) }; zeigeStatus();
}

$('speichern').onclick = speichern;
$('neu_entwurf').onclick = neuEntwerfen;
$('absatz_neu').onclick = () => { absatz('').focus(); geaendert(); };
$('r_a').onclick = () => { reiter = 'anschreiben'; $('r_a').classList.add('an'); $('r_l').classList.remove('an'); vorschau(); };
$('r_l').onclick = () => { reiter = 'lebenslauf'; $('r_l').classList.add('an'); $('r_a').classList.remove('an'); vorschau(); };
document.addEventListener('input', geaendert);
document.addEventListener('change', geaendert);
document.querySelectorAll('[data-kopie]').forEach(b => b.onclick = () => { navigator.clipboard.writeText($(b.dataset.kopie).value); b.textContent = '✓'; setTimeout(() => b.textContent = '⧉', 1200); });
document.addEventListener('keydown', e => { if ((e.metaKey || e.ctrlKey) && e.key === 's') { e.preventDefault(); speichern(); } });
laden();
