/* Gesprächsvorbereitung je Bewerbung: /mappe/<id>/gespraech
   Rechts steht, was schon da ist (Anzeige, Bewertung, Anschreiben, Fakten), links die eigenen Notizen (gespraech.json).
   Unsichtbar daneben liegt das Druckblatt: ein Spickzettel, der auf eine A4-Seite eingepasst wird. */
const jid = location.pathname.split('/').filter(Boolean)[1];
const $ = id => document.getElementById(id);
let daten = null, schmutzig = false, timer = null, angelegt = false, blattZuLang = false;

function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'text') n.textContent = v; else if (k === 'html') n.innerHTML = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v); }
  kids.forEach(k => n.append(k)); return n;
}
function meldung(text, art = '') { $('meldungen').append(el('div', { class: 'hinweis ' + art, html: icon(art === 'ok' ? 'haken' : art === 'info' ? 'info' : 'warn') + `<span>${esc(text)}</span>` })); }

uiKopf('mappen');
$('kopf_unten').innerHTML = `<div class="seitenkopf">
  <div class="titelblock"><a class="zurueck" id="zurueck" href="/mappe/${encodeURIComponent(jid)}">${icon('links')}Zur Mappe</a><h1 id="kopf_titel">…</h1><div class="klein leise kopf-termin" id="unterkopf"></div></div>
  <span id="sicher" aria-live="polite"></span>
  <button class="knopf" id="drucken" title="Spickzettel auf einer A4-Seite drucken" aria-label="Spickzettel drucken">${icon('drucker')}<span>Drucken</span></button>
  <button class="knopf haupt" id="speichern" title="Strg/⌘ + S">${icon('haken')}<span>Speichern</span></button></div>`;

function setzeSchmutzig(b, gespeichert) {
  schmutzig = b;
  $('sicher').innerHTML = b ? `<span class="chip warn">${icon('info')}Ungespeichert</span>` : gespeichert ? `<span class="chip ok">${icon('haken')}Gespeichert</span>` : '';
}
window.addEventListener('beforeunload', e => { if (schmutzig) { e.preventDefault(); e.returnValue = ''; } });

// ---------------------------------------------------------------- Datum
const HEUTE = new Date(); HEUTE.setHours(0, 0, 0, 0);
const tagDatum = iso => new Date(iso + 'T00:00');
const tageBis = iso => Math.round((tagDatum(iso) - HEUTE) / 864e5);
const datumLang = iso => tagDatum(iso).toLocaleDateString('de-DE', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
const datumKurz = iso => iso ? tagDatum(iso.slice(0, 10)).toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '';
function wannText(n) { return n === 0 ? 'heute' : n === 1 ? 'morgen' : n > 1 ? `in ${n} Tagen` : n === -1 ? 'war gestern' : `war vor ${-n} Tagen`; }
function zeigeTermin() {
  const d = $('t_datum').value, z = $('t_uhrzeit').value, titel = (daten.stelle || {}).titel;
  let h = titel ? `<span>${esc(titel)}</span>` : '';
  if (!d || isNaN(tagDatum(d))) h += `<span class="chip">${icon('kalender')}Noch kein Termin</span>`;
  else { const n = tageBis(d); h += `<span class="chip ${n < 0 ? '' : n <= 1 ? 'warn' : 'ok'}">${icon('kalender')}Gespräch ${wannText(n)}</span><span>${esc(datumLang(d))}${z ? ', ' + esc(z) + ' Uhr' : ''}</span>`; }
  $('unterkopf').innerHTML = h;
}

// ---------------------------------------------------------------- Notizen: Zeilen und Felder
const loeschKnopf = (name, box) => el('button', { class: 'knopf mini still', title: 'Entfernen', 'aria-label': name + ' entfernen', html: icon('korb'),
  onclick: () => { const voll = [...box.querySelectorAll('input, textarea')].some(f => f.value.trim()); if (!voll || confirm('Diesen Eintrag entfernen?')) { box.remove(); leerHinweise(); geaendert(); } } });
function feld(tag, attrs, wert) { const f = el(tag, attrs); f.value = wert || ''; return f; }
// Textfelder wachsen mit dem Inhalt, damit keine Antwort hinter einem Rollbalken verschwindet.
function hoehe(ta) { ta.style.height = 'auto'; ta.style.height = Math.max(64, ta.scrollHeight + 2) + 'px'; }
const alleHoehen = () => document.querySelectorAll('main textarea').forEach(hoehe);

function partnerZeile(x = {}) {
  const box = el('div');
  box.append(feld('input', { type: 'text', 'data-f': 'name', placeholder: 'Name', 'aria-label': 'Name' }, x.name),
    feld('input', { type: 'text', 'data-f': 'rolle', placeholder: 'Rolle', 'aria-label': 'Rolle' }, x.rolle), loeschKnopf('Person', box),
    feld('input', { type: 'text', class: 'breit', 'data-f': 'notiz', placeholder: 'Was weißt du über die Person? (optional)', 'aria-label': 'Notiz zur Person' }, x.notiz));
  $('partner').append(box); return box;
}
function eigeneZeile(text = '') {
  const box = el('div', { class: 'eins' });
  box.append(feld('input', { type: 'text', placeholder: 'z. B. Woran merkt ihr nach drei Monaten, dass es passt?', 'aria-label': 'Frage an die Firma' }, text), loeschKnopf('Frage', box));
  $('eigene').append(box); return box;
}
function hakenFeld(x = {}) {
  const fest = x.quelle === 'bewertung', box = el('div', { class: 'punkt-feld', 'data-quelle': fest ? 'bewertung' : 'eigen' });
  const kopf = el('div', { class: 'punkt-kopf', html: icon('minus') });
  if (fest) kopf.append(el('b', { 'data-f': 'haken', text: x.haken }), el('span', { class: 'chip', text: 'aus der Bewertung' }));
  else kopf.append(feld('input', { type: 'text', 'data-f': 'haken', placeholder: 'z. B. Gehaltswunsch am oberen Rand der Spanne', 'aria-label': 'Heikler Punkt' }, x.haken), loeschKnopf('Punkt', box));
  box.append(kopf, feld('textarea', { 'data-f': 'antwort', placeholder: 'Was sagst du dazu? Ehrlich, kurz, mit einem Beleg.', 'aria-label': 'Deine Antwort' + (x.haken ? ' zu: ' + x.haken : '') }, x.antwort));
  $('haken').append(box); return box;
}
function frageFeld(x = {}) {
  const ki = x.quelle === 'ki', box = el('div', { class: 'punkt-feld', 'data-quelle': ki ? 'ki' : 'eigen', 'data-bezug': x.bezug || '' });
  const kopf = el('div', { class: 'punkt-kopf frage', html: icon('gespraech') });
  if (ki) kopf.append(el('b', { 'data-f': 'frage', text: x.frage }), el('span', { class: 'chip info', html: icon('funke') + 'Vorschlag' }));
  else kopf.append(feld('input', { type: 'text', 'data-f': 'frage', placeholder: 'z. B. Warum möchtest du wechseln?', 'aria-label': 'Erwartete Frage' }, x.frage));
  kopf.append(loeschKnopf('Frage', box));
  box.append(kopf);
  if (ki && x.bezug) box.append(el('div', { class: 'bezug', text: x.bezug }));
  box.append(feld('textarea', { 'data-f': 'notiz', placeholder: 'Deine Antwort in Stichworten', 'aria-label': 'Deine Antwort' + (x.frage ? ' auf: ' + x.frage : '') }, x.notiz));
  $('fragen').append(box); return box;
}
function leerHinweise() {
  $('haken_leer').hidden = $('haken').children.length > 0;
  $('fragen_leer').hidden = $('fragen').children.length > 0;
}
const UEBLICH = [['Erzähl kurz etwas über dich.', 'Erzählen Sie kurz etwas über sich.'], ['Warum möchtest du wechseln?', 'Warum möchten Sie wechseln?'],
  ['Was reizt dich an dieser Stelle und an uns?', 'Was reizt Sie an dieser Stelle und an uns?'],
  ['Was ist deine Gehaltsvorstellung, und ab wann kannst du anfangen?', 'Was ist Ihre Gehaltsvorstellung, und ab wann können Sie anfangen?'],
  ['Wo möchtest du in ein paar Jahren stehen?', 'Wo möchten Sie in ein paar Jahren stehen?']];

function wert(box, f) { const n = box.querySelector(`[data-f="${f}"]`); return n ? ('value' in n ? n.value : n.textContent).trim() : ''; }
function sammeln() {
  return {
    termin: { datum: $('t_datum').value, uhrzeit: $('t_uhrzeit').value, ort: $('t_ort').value.trim() },
    partner: [...$('partner').children].map(b => ({ name: wert(b, 'name'), rolle: wert(b, 'rolle'), notiz: wert(b, 'notiz') })).filter(x => x.name),
    haken: [...$('haken').children].map(b => ({ haken: wert(b, 'haken'), antwort: wert(b, 'antwort'), quelle: b.dataset.quelle })).filter(x => x.haken),
    wahrscheinliche_fragen: [...$('fragen').children].map(b => ({ frage: wert(b, 'frage'), notiz: wert(b, 'notiz'), quelle: b.dataset.quelle, bezug: b.dataset.bezug || '' })).filter(x => x.frage),
    fragen_an_firma: [...$('eigene').querySelectorAll('input')].map(i => i.value.trim()).filter(Boolean),
    nachher: $('nachher').value.trim(),
  };
}

function zeigeNotizen() {
  const n = daten.notizen || {}, v = daten.vorschlag || {}, s = daten.stelle || {}, t = n.termin || {};
  $('t_datum').value = t.datum || v.termin || ''; $('t_uhrzeit').value = t.uhrzeit || ''; $('t_ort').value = t.ort || '';
  const uebernommen = !t.datum && v.termin;
  $('t_hinweis').hidden = !uebernommen;
  if (uebernommen) $('t_hinweis').textContent = `Datum aus dem Stand der Bewerbung übernommen („${(daten.bewerbung || {}).stand}“). Uhrzeit und Ort trägst du selbst ein.`;
  $('partner').innerHTML = ''; (Array.isArray(n.partner) ? n.partner : v.partner || []).forEach(partnerZeile);
  if (!$('partner').children.length) partnerZeile();
  $('haken').innerHTML = '';
  const gespeichert = n.haken || [], aus = (s.haken || []).map(String);
  aus.forEach(h => hakenFeld({ haken: h, quelle: 'bewertung', antwort: (gespeichert.find(x => x.haken === h) || {}).antwort }));
  gespeichert.filter(x => !aus.includes(x.haken)).forEach(x => hakenFeld({ ...x, quelle: 'eigen' }));
  zeigeFragen(n.wahrscheinliche_fragen || []);
  $('eigene').innerHTML = ''; (n.fragen_an_firma || []).forEach(eigeneZeile);
  while ($('eigene').children.length < 2) eigeneZeile();
  $('nachher').value = n.nachher || '';
  leerHinweise(); alleHoehen();
}
function zeigeFragen(liste) { $('fragen').innerHTML = ''; liste.forEach(frageFeld); leerHinweise(); alleHoehen(); }

// ---------------------------------------------------------------- Was schon da ist
function zeigeMaterial() {
  const s = daten.stelle || {}, b = daten.bewerbung || {}, f = daten.formular || {}, a = daten.anschreiben || {}, anz = daten.anzeige || {};
  const chips = [];
  if (s.fit) chips.push(passung(s.fit, true));
  if (s.arbeitsmodell) chips.push(`<span class="chip">${icon('haus')}${esc(s.arbeitsmodell)}</span>`);
  if (s.ort) chips.push(`<span class="chip">${icon('ort')}${esc(s.ort)}</span>`);
  if (b.datum) chips.push(`<span class="chip">${icon('senden')}Beworben am ${esc(datumKurz(b.datum))}</span>`);
  if (b.stand) chips.push(`<span class="chip ok">${icon('gespraech')}${esc(b.stand)}</span>`);
  const li = (xs, sym) => (xs || []).map(x => `<li>${icon(sym)}<span>${esc(x)}</span></li>`).join('');
  const k = s.kontakt || {}, kontakt = [k.name, k.rolle, k.email].filter(Boolean).join(' · ');
  $('blick').innerHTML = `<div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">${chips.join('') || '<span class="zaehler">Zu dieser Bewerbung gibt es keine Bewertung aus dem Jobradar.</span>'}</div>
    ${(s.warum || []).length || (s.haken || []).length ? `<div class="gruende"><ul class="pro" aria-label="Spricht dafür">${li(s.warum, 'haken')}</ul><ul class="contra" aria-label="Haken">${li(s.haken, 'minus')}</ul></div>` : ''}
    ${kontakt ? `<div class="label">Kontakt laut Anzeige</div><div>${esc(kontakt)}</div>` : ''}`;

  const fakten = daten.fakten || [], passend = fakten.filter(x => x.treffer.length), rest = fakten.filter(x => !x.treffer.length);
  const fakt = x => `<li>${icon('haken')}<div>${esc(x.text)}${x.treffer.length ? `<div class="treffer" aria-label="Begriffe, die auch in der Anzeige stehen">${x.treffer.map(t => `<span class="chip ok">${esc(t)}</span>`).join('')}</div>` : ''}</div></li>`;
  if (!fakten.length) $('belege').innerHTML = `<span class="zaehler">Noch keine Fakten hinterlegt. Trag deine Erfolge in den <a href="/mappe/stammdaten#fakten">Stammdaten</a> ein, dann stehen sie hier bereit.</span>`;
  else $('belege').innerHTML = (passend.length ? `<ul class="fakten">${passend.map(fakt).join('')}</ul>` : '')
    + (rest.length ? (passend.length ? `<details style="margin-top:10px"><summary class="zaehler" style="cursor:pointer">Weitere Fakten (${rest.length})</summary><ul class="fakten rest" style="margin-top:8px">${rest.map(fakt).join('')}</ul></details>` : `<ul class="fakten rest">${rest.map(fakt).join('')}</ul>`) : '')
    + `<p class="zaehler" style="margin-top:10px">Aus deinen <a href="/mappe/stammdaten#fakten">Fakten &amp; Erfolgen</a>${passend.length ? ', sortiert nach Begriffen, die auch in der Anzeige stehen' : ''}. Nur das solltest du im Gespräch behaupten.</p>`;

  const werte = [['Dein Wunsch', f.gehalt], ['Laut Anzeige', s.gehalt], ['Verfügbar ab', f.verfuegbar_ab], ['Berufserfahrung', f.erfahrung]].filter(x => x[1]);
  $('gehalt').innerHTML = werte.length ? `<dl class="werte">${werte.map(([n, w]) => `<dt>${n}</dt><dd>${esc(w)}</dd>`).join('')}</dl>`
    : `<span class="zaehler">Noch nichts eingetragen.${daten.mappe ? ` Gehaltswunsch und Verfügbarkeit stehen in der <a href="/mappe/${encodeURIComponent(jid)}#s_formular">Mappe</a> unter „Für das Bewerbungsformular“.` : ''}</span>`;

  const abs = (a.absaetze || []).filter(x => String(x).trim());
  $('anschreiben_titel').textContent = !abs.length ? 'Dein Anschreiben' : daten.stand === 'beworben' ? 'Dein abgeschicktes Anschreiben' : 'Dein Anschreiben (noch nicht abgeschickt)';
  $('anschreiben').innerHTML = abs.length ? `<div class="quelle">${daten.anschreiben_pdf ? `<span>${icon('mappe')}<a href="${esc(daten.anschreiben_pdf)}?ansehen" target="_blank">Als PDF ansehen</a></span>` : ''}<span>${abs.join(' ').trim().split(/\s+/).length} Wörter</span></div>
    <div class="brieftext">${a.betreff ? `<p><b>${esc(a.betreff)}</b></p>` : ''}${a.anrede ? `<p>${esc(a.anrede)}</p>` : ''}${abs.map(x => `<p>${esc(x)}</p>`).join('')}${a.gruss ? `<p>${esc(a.gruss)}<br>${esc(daten.person)}</p>` : ''}</div>`
    : `<span class="zaehler">Zu dieser Bewerbung liegt kein Anschreiben in der Mappe.</span>`;

  const q = [], dt = anz.dateien || {};
  if (anz.gesichert || dt.pdf || dt.text) q.push(`<span>${icon('archiv')}Gesichert${anz.gesichert ? ' am ' + esc(datumKurz(anz.gesichert)) : ''}${[['pdf', 'PDF'], ['text', 'Text']].filter(([k]) => dt[k]).map(([k, n], i) => `${i ? ' ·' : ':'} <a href="${esc(dt[k])}" target="_blank">${n}</a>`).join('')}</span>`);
  else if (anz.text) q.push(`<span>${icon('radar')}Aus der Bewertung des Jobradars</span>`);
  if (s.url) q.push(`<span><a href="${esc(s.url)}" target="_blank" rel="noopener">Anzeige online öffnen ${icon('extern')}</a></span>`);
  $('anzeige').innerHTML = `<div class="quelle">${q.join('')}</div>` + (anz.text ? `<div class="begruendung">${esc(anz.text)}</div>`
    : `<div class="hinweis" style="margin:0">${icon('warn')}<span>Kein Anzeigentext gespeichert. Öffne die Anzeige online und sichere sie, solange es sie noch gibt.</span></div>`);
}

// ---------------------------------------------------------------- Druckblatt (A4, eine Seite)
const MM = 96 / 25.4, BLATT_MAX = 266 * MM;  // 297 mm minus Ränder, mit etwas Luft
function baueBlatt() {
  if (!daten) return;
  const s = daten.stelle || {}, f = daten.formular || {}, g = sammeln(), b = $('blatt'), t = g.termin;
  const sek = (titel, inhalt) => inhalt ? `<section><h2>${titel}</h2>${inhalt}</section>` : '';
  const liste = (xs, cls = '') => xs.length ? `<ul class="${cls}">${xs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
  const punkt = (titel, text) => `<div class="b-punkt"><b>${esc(titel)}</b>${text ? `<p>${esc(text)}</p>` : '<div class="b-leer"></div>'}</div>`;
  const fakten = daten.fakten || [], passend = fakten.filter(x => x.treffer.length);
  const belege = (passend.length ? passend : fakten).slice(0, 4).map(x => x.text);
  const werte = [['Mein Wunsch', f.gehalt], ['Laut Anzeige', s.gehalt], ['Verfügbar ab', f.verfuegbar_ab], ['Berufserfahrung', f.erfahrung]].filter(x => x[1]);
  const termin = t.datum && !isNaN(tagDatum(t.datum)) ? `<b>${esc(datumLang(t.datum))}${t.uhrzeit ? ' · ' + esc(t.uhrzeit) + ' Uhr' : ''}</b>` : '<b>Termin noch offen</b>';
  const links = sek('Das spricht für mich', liste((s.warum || []).map(String))) + sek('Das kann ich belegen', liste(belege))
    + sek('Gehalt und Start', werte.length ? `<dl>${werte.map(([n, w]) => `<dt>${n}</dt><dd>${esc(w)}</dd>`).join('')}</dl>` : '');
  const rechts = sek('Heikle Punkte', g.haken.map(x => punkt(x.haken, x.antwort)).join(''))
    + sek('Damit rechne ich', g.wahrscheinliche_fragen.map(x => punkt(x.frage, x.notiz)).join(''))
    + sek('Meine Fragen', liste(g.fragen_an_firma, 'kasten'));
  b.innerHTML = `<div class="b-kopf"><div><div class="b-klein">Gespräch · ${esc(s.titel || '')}</div><h1>${esc(s.firma || jid)}</h1></div>
      <div class="b-termin">${termin}${t.ort ? `<span>${esc(t.ort)}</span>` : ''}</div></div>
    ${g.partner.length ? `<div class="b-partner"><b>Im Gespräch:</b> ${g.partner.map(p => esc(p.name) + (p.rolle ? ` (${esc(p.rolle)})` : '') + (p.notiz ? ` – ${esc(p.notiz)}` : '')).join(' · ')}</div>` : ''}
    <div class="b-spalten">${links}${rechts}</div>
    <section class="b-notizen"><h2>Notizen</h2>${g.nachher ? `<p>${esc(g.nachher)}</p>` : ''}<div id="b_linien"></div></section>
    <div class="b-fuss">Jobradar · Vorbereitung${daten.person ? ' von ' + esc(daten.person) : ''} · Stand ${esc(new Date().toLocaleDateString('de-DE'))}</div>`;
  // Schrift schrittweise verkleinern, bis alles auf eine Seite passt; freien Platz mit Schreiblinien füllen.
  let pt = 10.5; b.style.fontSize = pt + 'pt';
  while (b.offsetHeight > BLATT_MAX && pt > 7.5) { pt -= 0.25; b.style.fontSize = pt + 'pt'; }
  blattZuLang = b.offsetHeight > BLATT_MAX;
  const frei = Math.floor((BLATT_MAX - b.offsetHeight) / (8 * MM));
  $('b_linien').innerHTML = '<div class="b-linie"></div>'.repeat(Math.max(0, Math.min(frei, 18)));
}
function drucken() {
  baueBlatt();
  if (blattZuLang) toast('Der Spickzettel braucht mehr als eine Seite. Kürzere Stichworte bringen ihn wieder auf eine.', { symbol: 'info', dauer: 8000 });
  setTimeout(() => window.print(), 60);
}
window.addEventListener('beforeprint', baueBlatt);

// ---------------------------------------------------------------- Laden, Speichern
function geaendert() { setzeSchmutzig(true); zeigeTermin(); clearTimeout(timer); timer = setTimeout(baueBlatt, 400); }
function knopfText() { $('speichern').innerHTML = icon('haken') + `<span>${angelegt ? 'Speichern' : 'Notizen anlegen'}</span>`; }

async function laden() {
  try {
    const r = await fetch(`/api/mappe/${jid}/gespraech`); daten = await r.json();
    if (!r.ok) throw new Error(daten.fehler || r.status);
  } catch (ex) { daten = null; $('kopf_titel').textContent = 'Gespräch vorbereiten'; meldung('Die Vorbereitung lässt sich nicht laden: ' + ex.message, 'fehler'); return; }
  const s = daten.stelle || {};
  angelegt = !!daten.stempel;
  document.title = 'Gespräch · ' + (s.firma || jid);
  $('kopf_titel').textContent = 'Gespräch bei ' + (s.firma || jid);
  if (!daten.mappe) { $('zurueck').href = '/#bew'; $('zurueck').innerHTML = icon('links') + 'Bewerbungen'; }
  zeigeNotizen(); zeigeMaterial(); zeigeTermin(); knopfText(); setzeSchmutzig(false); baueBlatt();
  if (!angelegt) meldung('Links sammelst du deine Notizen, rechts steht alles, was schon da ist. Mit „Notizen anlegen“ wird gespeichert.', 'info');
}

async function speichern() {
  if (!daten || $('speichern').disabled) return false;
  const knopf = $('speichern'); knopf.disabled = true; knopf.innerHTML = icon('kreis', 'dreh') + '<span>Speichere …</span>';
  try {
    const r = await fetch(`/api/mappe/${jid}/gespraech`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...sammeln(), stempel: daten.stempel }) });
    const d = await r.json();
    if (!r.ok) { toast('Nicht gespeichert: ' + (d.fehler || r.status), { art: 'fehler' }); return false; }
    const neu = !angelegt;
    daten.notizen = d.notizen; daten.stempel = d.stempel; angelegt = true;
    $('meldungen').innerHTML = ''; $('t_hinweis').hidden = true;
    if (d.ergaenzt) zeigeFragen(d.notizen.wahrscheinliche_fragen || []);
    setzeSchmutzig(false, true); baueBlatt();
    toast(d.ergaenzt ? `Gespeichert. Der tägliche Lauf hat inzwischen ${d.ergaenzt === 1 ? 'eine Frage' : d.ergaenzt + ' Fragen'} vorgeschlagen, sie stehen jetzt dabei.` : neu ? 'Notizen angelegt.' : 'Gespeichert.', d.ergaenzt ? { symbol: 'funke', dauer: 7000 } : {});
    return true;
  } catch (ex) { toast('Der Server antwortet nicht. Deine Eingaben stehen noch hier, bitte gleich noch einmal speichern.', { art: 'fehler', dauer: 7000 }); return false; }
  finally { knopf.disabled = false; knopfText(); }
}

$('speichern').onclick = speichern;
$('drucken').onclick = drucken;
$('partner_neu').onclick = () => { partnerZeile().querySelector('input').focus(); };
$('eigene_neu').onclick = () => { eigeneZeile().querySelector('input').focus(); };
$('haken_neu').onclick = () => { hakenFeld().querySelector('input').focus(); leerHinweise(); };
$('frage_neu').onclick = () => { frageFeld().querySelector('input').focus(); leerHinweise(); };
$('fragen_ueblich').onclick = () => {
  const sie = /^sie$/i.test(((daten || {}).stelle || {}).anrede || ''), da = new Set(sammeln().wahrscheinliche_fragen.map(x => x.frage));
  const neu = UEBLICH.map(x => x[sie ? 1 : 0]).filter(x => !da.has(x));
  [...$('fragen').children].filter(b => !wert(b, 'frage') && !wert(b, 'notiz')).forEach(b => b.remove());
  neu.forEach(frage => frageFeld({ frage }));
  leerHinweise();
  if (neu.length) { geaendert(); toast(`${neu.length} übliche Fragen eingefügt. Streich, was nicht passt.`); } else toast('Die üblichen Fragen stehen schon da.', { symbol: 'info' });
};
document.querySelector('main').addEventListener('input', e => { if (e.target.tagName === 'TEXTAREA') hoehe(e.target); geaendert(); });
window.addEventListener('resize', alleHoehen);
document.addEventListener('keydown', e => { if ((e.metaKey || e.ctrlKey) && e.key === 's') { e.preventDefault(); speichern(); } });
laden();
