/* Einrichtung: Unterlagen hochladen, auswerten lassen, Stammdaten übernehmen, Suche festlegen. Server: einrichtung.py */
uiKopf('einrichtung');
const $ = id => document.getElementById(id);
let S = null, F = null, fBeruehrt = false, schritt = 1, zuschnitt = null, abfrage = null;  // fBeruehrt: Suche schon von Hand geändert
const SCHRITTE = [[1, 'Unterlagen'], [2, 'Auswerten'], [3, 'Über dich'], [4, 'Suche']];
const ARTEN = { lebenslauf: 'Lebenslauf', anschreiben: 'Anschreiben', zeugnis: 'Zeugnis', zertifikat: 'Zertifikat', foto: 'Foto', sonstiges: 'Sonstiges' };
const ART_SYM = { lebenslauf: 'person', anschreiben: 'senden', zeugnis: 'schild', zertifikat: 'schild', foto: 'bild', sonstiges: 'mappe' };
const HO = { egal: 'Egal', hybrid: 'Hybrid', ueberwiegend: 'Überwiegend remote', nur_remote: 'Nur remote' };
const STUFEN = { junior: 'Junior', mid: 'Mit Erfahrung', senior: 'Senior', lead: 'Lead / Leitung' };
const QUELLEN = { arbeitsagentur: 'Arbeitsagentur', indeed: 'Indeed', linkedin: 'LinkedIn', arbeitnow: 'Arbeitnow' };
const datum = iso => new Date(iso).toLocaleDateString('de-DE', { day: 'numeric', month: 'long' }) + ', ' + new Date(iso).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' });
const groesse = b => b > 1e6 ? (b / 1e6).toLocaleString('de-DE', { maximumFractionDigits: 1 }) + ' MB' : Math.max(1, Math.round(b / 1e3)) + ' KB';
const post = async (url, body, roh, kopf = {}) => {
  const r = await fetch(url, { method: 'POST', headers: roh ? kopf : { 'Content-Type': 'application/json' }, body: roh ? body : JSON.stringify(body || {}) });
  const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.fehler || 'Fehler ' + r.status); return d;
};

$('kopf_unten').innerHTML = `<div class="seitenkopf"><div class="titelblock"><h1>Einrichtung</h1><div class="klein leise">Aus deinen Unterlagen werden Stammdaten und Suche. Du prüfst jeden Schritt, übernommen wird nichts ohne dich.</div></div></div>
  <nav class="schritte-leiste" id="leiste" aria-label="Schritte der Einrichtung"></nav>`;

async function laden() {
  S = await (await fetch('/api/einrichtung')).json();
  if (!F || !fBeruehrt) F = JSON.parse(JSON.stringify(S.formular));  // neue Vorschläge der KI übernehmen, solange nichts geändert wurde
}
function fertig(n) {
  return n === 1 ? S.dateien.length > 0 : n === 2 ? !!S.vorschlag : n === 3 ? !!S.stand.stammdaten_uebernommen : n === 4 ? S.stand.suche_gespeichert : false;
}
function leiste() {
  $('leiste').innerHTML = SCHRITTE.map(([n, name]) => `<button data-akt="geh" data-n="${n}" class="${fertig(n) ? 'fertig' : ''}" ${schritt === n ? 'aria-current="step"' : ''}>
    <span class="nr">${fertig(n) && schritt !== n ? icon('haken') : n}</span>${name}</button>`).join('');
}
function zeige(n) {  // eigener Verlaufseintrag je Schritt, damit „Zurück“ im Browser funktioniert
  if (location.hash !== '#' + n) { location.hash = n; return; }
  schritt = n; zuschnitt = null; render(); window.scrollTo(0, 0);
}
window.addEventListener('hashchange', () => { const n = Number(location.hash.slice(1)); if (n >= 1 && n <= 5) { schritt = n; zuschnitt = null; render(); window.scrollTo(0, 0); } });
function render() {
  const fokus = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.chipEingabe : null;
  leiste();
  $('inhalt').innerHTML = [null, s1, s2, s3, s4, s5][schritt]();
  if (fokus) document.querySelector(`[data-chip-eingabe="${fokus}"]`)?.focus();
  if (zuschnitt) zMalen();
  beobachten();
}
function beobachten() {  // läuft etwas im Hintergrund? Dann alle 4 s nachsehen.
  const laeuft = S.status.laeuft || (S.status.lauf || {}).laeuft;
  if (laeuft && !abfrage) abfrage = setInterval(async () => {
    const vorher = S.status; await laden();
    if (!S.status.laeuft && vorher.laeuft) { toast(S.status.fehler ? 'Die Auswertung hat nicht geklappt.' : 'Fertig ausgewertet.', { art: S.status.fehler ? 'fehler' : '' }); kostenLaden(); }
    if ((vorher.lauf || {}).laeuft && !(S.status.lauf || {}).laeuft) { toast((S.status.lauf || {}).fehler ? 'Der Lauf hat nicht geklappt.' : 'Der erste Lauf ist fertig.'); kostenLaden(); }
    if (!(S.status.laeuft || (S.status.lauf || {}).laeuft)) { clearInterval(abfrage); abfrage = null; }
    if (!zuschnitt) render();
  }, 4000);
  const lz = $('laufzeit');
  if (lz && S.status.start) lz.textContent = `läuft seit ${Math.max(0, Math.round((Date.now() - new Date(S.status.start)) / 1000))} Sekunden`;
}

// ---------------------------------------------------------------- Schritt 1: Unterlagen
function s1() {
  const d = S.dateien;
  return `<section class="karte"><h2 class="gross">Deine Unterlagen</h2>
    <p class="unter">Lebenslauf, alte Anschreiben, Zeugnisse, Zertifikate: als PDF, Word, Text oder Foto. Je mehr, desto besser der Vorschlag.
    Text und Fotos werden sofort auf deinem Rechner ausgelesen. Nichts davon landet im Netz, bis du in Schritt 2 auswerten lässt.</p>
    <label class="ablage" id="ablage">${icon('hochladen')}<b>Dateien hierher ziehen</b><span>oder <u>auswählen</u>, gern mehrere auf einmal</span>
      <input type="file" id="datei_wahl" multiple accept=".pdf,.docx,.odt,.txt,.md,.jpg,.jpeg,.png,.webp" class="nur-vorleser"></label>
    <div class="dateien" id="dateien">${d.map(dateiZeile).join('')}</div></section>
    ${fotoKarte()}
    <div class="weiter-leiste">${d.length ? `<span class="zaehler">${d.length} Datei${d.length > 1 ? 'en' : ''} bereit</span>` : ''}
      <button class="knopf haupt" data-akt="geh" data-n="2" ${d.length ? '' : 'disabled'}>Weiter: Auswerten ${icon('pfeil')}</button></div>`;
}
function dateiZeile(e) {
  const meta = [e.seiten ? `${e.seiten} Seite${e.seiten > 1 ? 'n' : ''}` : '', e.zeichen ? `${e.zeichen.toLocaleString('de-DE')} Zeichen Text` : '',
    e.bilder.length && e.art !== 'foto' ? `${e.bilder.length} Bild${e.bilder.length > 1 ? 'er' : ''}` : '', groesse(e.groesse)].filter(Boolean).join(' · ');
  return `<div class="datei"><span class="sym ${e.art}">${icon(ART_SYM[e.art] || 'mappe')}</span>
    <div class="name"><b title="${esc(e.name)}">${esc(e.name)}</b><span>${meta}</span>${e.hinweis ? `<span class="hinweis-zeile">${esc(e.hinweis)}</span>` : ''}</div>
    <select data-art="${e.id}" aria-label="Art von ${esc(e.name)}">${Object.entries(ARTEN).map(([k, n]) => `<option value="${k}" ${k === e.art ? 'selected' : ''}>${n}</option>`).join('')}</select>
    <button class="knopf nur-icon still gefahr" data-akt="loeschen" data-id="${e.id}" aria-label="${esc(e.name)} entfernen" title="Entfernen">${icon('korb')}</button></div>`;
}
function fotoKarte() {
  const k = S.fotos, jetzt = S.foto_aktuell;
  let h;
  if (zuschnitt) h = `<div class="zuschnitt"><canvas id="leinwand" width="608" height="472" aria-label="Bildausschnitt. Ziehen verschiebt, der Regler vergrößert."></canvas><div>
      <p class="zaehler" style="margin:0 0 10px">So erscheint das Foto oben rechts im Lebenslauf. Ziehen verschiebt den Ausschnitt.</p>
      <label for="zoom" style="margin-top:0">Größe</label><input type="range" id="zoom" min="1" max="3" step="0.01" value="${zuschnitt.z}">
      <div class="feldzeile" style="margin-top:16px;flex-wrap:wrap"><button class="knopf haupt" data-akt="foto_ok">${icon('haken')}Foto übernehmen</button>
      <button class="knopf still" data-akt="foto_abbruch">Abbrechen</button></div></div></div>`;
  else if (!k.length && !jetzt) h = `<p class="zaehler" style="margin:0">In deinen Unterlagen war kein Foto. Lade eins mit hoch (JPG oder PNG) oder bewirb dich ohne. Beides ist üblich.</p>`;
  else h = (jetzt ? `<div class="foto-jetzt" style="margin-bottom:${k.length ? 14 : 0}px"><img src="${jetzt}" alt="Dein Bewerbungsfoto"><div><b>Dein Foto im Lebenslauf</b>
      <div class="zaehler">${k.length ? 'Ein anderes antippen, um es zu nehmen, oder' : 'Fertig zugeschnitten. Oder'} ohne Foto bewerben.</div>
      <button class="knopf still" data-akt="foto_weg" style="margin:4px 0 0 -10px">${icon('x')}Ohne Foto</button></div></div>` : '') +
    (k.length ? `<div class="fotos">${k.map((b, i) => `<button data-akt="foto_wahl" data-i="${i}" aria-label="Foto aus ${esc(b.quelle)} zuschneiden" title="Aus ${esc(b.quelle)}">
      <img src="${b.url}" alt="">${i === 0 && !jetzt ? '<span class="marke-foto">Vorschlag</span>' : ''}</button>`).join('')}</div>
      <p class="zaehler" style="margin:8px 0 0">${jetzt ? '' : 'Aus deinen Unterlagen ausgeschnitten. '}Antippen, um den Ausschnitt festzulegen.</p>` : '');
  return `<section class="karte"><h2>${icon('bild')}Bewerbungsfoto</h2>${h}</section>`;
}
async function hochladen(dateien) {
  for (const f of dateien) {
    const platz = document.createElement('div'); platz.className = 'datei laedt';
    platz.innerHTML = `<span class="sym">${icon('kreis', 'dreh')}</span><div class="name"><b>${esc(f.name)}</b><span>wird gelesen …</span></div>`;
    $('dateien')?.append(platz);
    try { await post('/api/einrichtung/datei', f, true, { 'X-Dateiname': encodeURIComponent(f.name) }); }
    catch (ex) { toast(`${f.name}: ${ex.message}`, { art: 'fehler', dauer: 7000 }); }
  }
  const fotosVorher = S.fotos.length;
  await laden(); render();
  const neu = S.fotos.length - fotosVorher;
  toast(`${dateien.length} Datei${dateien.length > 1 ? 'en' : ''} gelesen${neu > 0 ? `, ${neu} Foto${neu > 1 ? 's' : ''} gefunden` : ''}.`);
}

// Zuschnitt auf das Format im Lebenslauf (76 × 59 mm)
function zuschnittStarten(url) {
  const img = new Image();
  img.onload = () => { zuschnitt = { img, z: 1, x: null, y: 0 }; render(); };
  img.src = url;
}
function zMass(c) { return Math.max(c.width / zuschnitt.img.width, c.height / zuschnitt.img.height) * zuschnitt.z; }
function zMalen() {
  const c = $('leinwand'); if (!c) return;
  const s = zMass(c), w = zuschnitt.img.width * s, h = zuschnitt.img.height * s;
  if (zuschnitt.x === null) { zuschnitt.x = (c.width - w) / 2; zuschnitt.y = -(h - c.height) * 0.18; }  // Gesichter sitzen meist oben
  zuschnitt.x = Math.min(0, Math.max(c.width - w, zuschnitt.x)); zuschnitt.y = Math.min(0, Math.max(c.height - h, zuschnitt.y));
  const ctx = c.getContext('2d'); ctx.clearRect(0, 0, c.width, c.height); ctx.drawImage(zuschnitt.img, zuschnitt.x, zuschnitt.y, w, h);
}
let ziehen = null;
document.addEventListener('pointerdown', e => { if (e.target.id === 'leinwand') { ziehen = { x: e.clientX, y: e.clientY }; e.target.setPointerCapture(e.pointerId); } });
document.addEventListener('pointermove', e => {
  if (!ziehen || !zuschnitt) return;
  const c = $('leinwand'), f = c.width / c.clientWidth;
  zuschnitt.x += (e.clientX - ziehen.x) * f; zuschnitt.y += (e.clientY - ziehen.y) * f; ziehen = { x: e.clientX, y: e.clientY }; zMalen();
});
document.addEventListener('pointerup', () => { ziehen = null; });

// ---------------------------------------------------------------- Schritt 2: Auswerten
function s2() {
  const st = S.status, v = S.vorschlag, n = S.dateien.length;
  if (!n) return leerKarte('hochladen', 'Noch keine Unterlagen', 'Lade zuerst wenigstens deinen Lebenslauf hoch.', `<button class="knopf" data-akt="geh" data-n="1">Zu Schritt 1</button>`);
  if (st.laeuft) return `<section class="karte"><h2 class="gross">Claude liest deine Unterlagen …</h2>
    <p class="unter">Das dauert meist ein bis drei Minuten. Du kannst die Seite offen lassen oder später wiederkommen.</p>
    <div class="fortschritt"><i></i></div><div class="zaehler" id="laufzeit"></div></section>`;
  let h = st.fehler ? `<div class="hinweis fehler">${icon('warn')}<span>${esc(st.fehler)}</span></div>` : '';
  if (v) {
    const sd = v.stammdaten;
    h += `<section class="karte"><h2 class="gross">Das hat Claude gefunden</h2>${v.zusammenfassung ? `<p class="unter">${esc(v.zusammenfassung)}</p>` : ''}
      <div class="kacheln"><div><b>${sd.berufserfahrung.length}</b><span>Stationen</span></div><div><b>${sd.fakten.length}</b><span>belegte Fakten</span></div>
      <div><b>${v.suche.rollen.length}</b><span>Rollen vorgeschlagen</span></div><div><b>${v.fragen.length}</b><span>offene Fragen</span></div></div>
      <div class="weiter-leiste">${st.usd != null ? `<span class="zaehler">${icon('muenze')} Dieser Durchlauf: ${dollar(st.usd)}${st.sek ? ` · ${st.sek} s` : ''}</span><span class="platz"></span>` : ''}
      <button class="knopf haupt" data-akt="geh" data-n="3">Weiter: Über dich ${icon('pfeil')}</button></div></section>`;
  }
  return h + `<section class="karte"><h2 class="gross">${v ? 'Noch einmal auswerten' : 'Unterlagen auswerten lassen'}</h2>
    <p class="unter">Claude liest ${n} Datei${n > 1 ? 'en' : ''} und macht daraus einen Vorschlag. Übernommen wird erst, wenn du in Schritt 3 zustimmst.</p>
    <ul class="liste-was">
      <li><span class="punkt">${icon('person')}</span><span><b>Stammdaten</b><br><span class="leise">Kontakt, Stationen, Ausbildung, Skills, Sprachen</span></span></li>
      <li><span class="punkt">${icon('schild')}</span><span><b>Belegte Erfolge</b><br><span class="leise">nur, was in deinen Unterlagen steht, möglichst mit Zahlen</span></span></li>
      <li><span class="punkt">${icon('ziel')}</span><span><b>Vorschlag für die Suche</b><br><span class="leise">passende Rollen, Stichworte, Ort, Stufe, was nicht passt</span></span></li>
      <li><span class="punkt">${icon('senden')}</span><span><b>Dein Ton</b><br><span class="leise">aus alten Anschreiben, als Regeln für künftige Entwürfe</span></span></li></ul>
    <div class="hinweis info">${icon('muenze')}<span>${zugangText(S.ki)} Ein Durchlauf ist auf ${dollar(S.ki.max_usd, 0)} begrenzt.
      Was er tatsächlich gekostet hat, steht danach oben im Zähler.${S.ki.attrappe ? ' <b>Testbetrieb:</b> Es antwortet eine Attrappe, es entstehen keine Kosten.' : ''}</span></div>
    ${S.ki.zugang === 'aus' && !S.ki.attrappe ? `<div class="hinweis">${icon('info')}<span>Die KI ist ausgeschaltet (<code>[ki] zugang = "aus"</code>). Trag deine Daten unter Stammdaten selbst ein, der Jobradar sortiert dann ohne KI vor.</span></div>`
      : S.ki.claude ? '' : `<div class="hinweis fehler">${icon('warn')}<span>Claude Code wurde nicht gefunden (siehe docs/HANDBUCH.md, „Claude verbinden“). Du kannst ohne KI weitermachen und alles selbst eintragen.</span></div>`}
    <div class="weiter-leiste"><button class="knopf still" data-akt="geh" data-n="${v ? 3 : 4}">${v ? 'Vorschlag ansehen' : 'Ohne KI weiter'}</button>
      <button class="knopf ${v ? '' : 'haupt'}" data-akt="auswerten" ${S.ki.claude && (S.ki.zugang !== 'aus' || S.ki.attrappe) ? '' : 'disabled'}>${icon('zauber')}${v ? 'Neu auswerten' : 'Jetzt auswerten'}</button></div></section>`;
}
function zugangText(k) {
  if (k.zugang === 'api') return 'Läuft über deinen Anthropic-API-Schlüssel und kostet pro Aufruf echtes Geld.';
  if (k.zugang === 'aus') return 'Die KI ist ausgeschaltet.';
  return `Läuft über die Anmeldung von Claude Code, also dein Claude-Abo, mit ${k.modell === 'sonnet' ? 'Sonnet' : k.modell === 'opus' ? 'Opus' : k.modell}${k.umfang === 'sparsam' ? ' im Sparmodus' : ''}. Der Betrag ist der API-Gegenwert, also das verbrauchte Kontingent.`;
}
function leerKarte(sym, titel, text, knoepfe) {
  return `<section class="karte"><div class="leer">${icon(sym)}<b>${titel}</b><p>${text}</p><div class="feldzeile" style="justify-content:center;margin-top:14px;flex-wrap:wrap">${knoepfe}</div></div></section>`;
}

// ---------------------------------------------------------------- Schritt 3: Über dich
function s3() {
  const v = S.vorschlag;
  if (!v) return leerKarte('person', 'Noch kein Vorschlag', 'Lass deine Unterlagen in Schritt 2 auswerten oder trag alles direkt in die Stammdaten ein.',
    `<button class="knopf" data-akt="geh" data-n="2">Zu Schritt 2</button><a class="knopf" href="/mappe/stammdaten">Stammdaten öffnen</a>`);
  const sd = v.stammdaten, p = sd.person, regeln = [...(sd.schreibregeln || []), ...(v.ton || [])];
  const zeugnisse = S.dateien.filter(d => ['zeugnis', 'zertifikat'].includes(d.art) && d.datei.endsWith('.pdf')).length;
  const zeilen = xs => xs.map(x => `<div class="lauf-zeile"><span class="zeit">${esc(x.zeit)}</span><span><b>${esc(x.titel)}</b>${x.firma ? ` <span class="firma">· ${esc(x.firma)}</span>` : ''}</span></div>`).join('');
  return `${S.stand.stammdaten_uebernommen ? `<div class="hinweis ok">${icon('haken')}<span>Übernommen am ${datum(S.stand.stammdaten_uebernommen)}. Nachbessern kannst du jederzeit in den <a href="/mappe/stammdaten">Stammdaten</a>.</span></div>` : ''}
  <div class="zweispaltig"><div>
    <section class="karte"><h2>${icon('person')}Person</h2><div class="foto-jetzt">${S.foto_aktuell ? `<img src="${S.foto_aktuell}" alt="">` : ''}<div>
      <b style="font-size:17px">${esc(p.name)}</b><div class="leise">${esc(p.untertitel || '')}</div>
      <div class="zaehler">${[p.adresse, p.email, p.telefon].filter(Boolean).map(esc).join(' · ')}</div></div></div></section>
    <section class="karte"><h2>${icon('mappe')}Werdegang</h2>${zeilen(sd.berufserfahrung)}
      ${sd.ausbildung.length ? `<div class="gruppe-titel">Ausbildung</div>${zeilen(sd.ausbildung)}` : ''}
      ${sd.weiterbildungen.length ? `<div class="gruppe-titel">Weiterbildungen</div>${zeilen(sd.weiterbildungen)}` : ''}</section>
    <section class="karte"><h2>${icon('schild')}Fakten &amp; Erfolge</h2><p class="zaehler" style="margin:-4px 0 10px">Nur, was angehakt bleibt, darf später in einem Anschreiben über dich stehen.</p>
      <div class="haken-liste">${sd.fakten.map((f, i) => `<label><input type="checkbox" checked data-fakt="${i}">${esc(typeof f === 'string' ? f : f.text)}</label>`).join('')}</div></section>
    ${regeln.length ? `<section class="karte"><h2>${icon('senden')}Dein Ton</h2><p class="zaehler" style="margin:-4px 0 10px">Gilt für alle künftigen Entwürfe.</p>
      <div class="haken-liste">${regeln.map((r, i) => `<label><input type="checkbox" checked data-regel="${i}">${esc(r)}</label>`).join('')}</div></section>` : ''}
  </div><aside>
    <section class="karte"><h2>${icon('liste')}Skills</h2>${sd.skills.map(([a, b]) => `<div style="margin-bottom:8px"><b style="font-size:14px">${esc(a)}</b><div class="zaehler">${esc(b)}</div></div>`).join('')}
      ${sd.sprachen ? `<div class="gruppe-titel">Sprachen</div><div class="zaehler" style="white-space:pre-line">${esc(sd.sprachen)}</div>` : ''}</section>
    <section class="karte">${S.stand.stammdaten_eigen ? `<div class="hinweis">${icon('info')}<span>Deine bisherigen Stammdaten werden ersetzt. Die Sicherung liegt danach in <code>mappe/stammdaten.vorher.json</code>.</span></div>` : ''}
      ${zeugnisse ? `<p class="zaehler" style="margin:0 0 10px">${zeugnisse} Zeugnis${zeugnisse > 1 ? 'se' : ''} und Zertifikat${zeugnisse > 1 ? 'e' : ''} werden Anhänge im Gesamt-PDF.</p>` : ''}
      <button class="knopf haupt" data-akt="uebernehmen" style="width:100%">${icon('haken')}Übernehmen und weiter</button>
      <a class="knopf still" href="/mappe/stammdaten" style="width:100%;margin-top:6px">In den Stammdaten verfeinern</a></section>
  </aside></div>`;
}

// ---------------------------------------------------------------- Schritt 4: Suche
function chipsFeld(k, platz) {
  return `<div class="chips-feld">${F[k].map((x, i) => `<span class="wahl-chip">${esc(x)}<button data-akt="chip_weg" data-k="${k}" data-i="${i}" aria-label="${esc(x)} entfernen" title="Entfernen">${icon('x')}</button></span>`).join('')}
    <input type="text" data-chip-eingabe="${k}" placeholder="${platz}" aria-label="${platz}"></div>`;
}
function vorschlagChips(k) {
  const vs = (S.vorschlaege[k] || []).map(x => typeof x === 'string' ? { begriff: x } : x).filter(x => !F[k].some(y => y.toLowerCase() === x.begriff.toLowerCase()));
  return vs.length ? `<div class="vorschlag-chips" aria-label="Weitere Vorschläge">${vs.map(x => `<button data-akt="chip_dazu" data-k="${k}" data-wert="${esc(x.begriff)}" title="${esc(x.grund || 'Vorschlag aus deinen Unterlagen')}">${icon('plus')}${esc(x.begriff)}</button>`).join('')}</div>` : '';
}
const umschalter = (gruppe, werte, aktiv) => `<div class="umschalter" role="group">${Object.entries(werte).map(([k, n]) => `<button data-akt="um" data-gruppe="${gruppe}" data-wert="${k}" aria-pressed="${aktiv(k)}">${icon('haken')}${n}</button>`).join('')}</div>`;
function s4() {
  const fragen = (S.vorschlag || {}).fragen || [];
  return `<div class="zweispaltig"><div>
    ${fragen.length ? `<div class="hinweis info fragen">${icon('info')}<span><b>Das konnten deine Unterlagen nicht beantworten:</b><br>${fragen.map(esc).join('<br>')}</span></div>` : ''}
    ${S.vorschlag && !S.stand.stammdaten_uebernommen ? `<div class="hinweis">${icon('info')}<span>Der Vorschlag für deine Stammdaten ist noch nicht übernommen. <a href="#3" data-akt="geh" data-n="3">Zu Schritt 3</a></span></div>` : ''}
    <section class="karte">
      <div class="feldgruppe"><h3>${icon('ziel')}Welche Stellen?</h3><p>Suchbegriffe, wie sie in Stellentiteln stehen. Jeder läuft über jede Quelle.</p>
        ${chipsFeld('rollen', 'Rolle hinzufügen, Enter')}${vorschlagChips('rollen')}</div>
      <div class="feldgruppe"><h3>${icon('liste')}Stichworte für die Vorsortierung</h3><p>Anzeigen, in denen diese Begriffe vorkommen, rücken nach oben.</p>
        ${chipsFeld('stichworte', 'Stichwort hinzufügen, Enter')}${vorschlagChips('stichworte')}</div>
      <div class="feldgruppe"><h3>${icon('ort')}Wo?</h3>
        <div class="raster2"><div><label for="f_ort" style="margin-top:0">Wohnort</label><input type="text" id="f_ort" data-feld="ort" value="${esc(F.ort)}" placeholder="z. B. Leipzig"></div>
        <div><label for="f_umkreis" style="margin-top:0">Umkreis</label><div class="regler"><input type="range" id="f_umkreis" data-feld="umkreis_km" min="0" max="150" step="5" value="${F.umkreis_km}"><output id="o_umkreis">${F.umkreis_km} km</output></div></div></div>
        <label class="haken-zeile" style="margin-top:12px"><input type="checkbox" data-feld="remote_bundesweit" ${F.remote_bundesweit ? 'checked' : ''}>Remote-Stellen in ganz Deutschland mitsuchen</label>
        <div class="label">Weitere Orte, die auch in Frage kommen</div>${chipsFeld('wunschorte', 'Ort hinzufügen, Enter')}</div>
      <div class="feldgruppe"><h3>${icon('haus')}Wie viel Homeoffice?</h3>
        <div class="segment" role="group" aria-label="Homeoffice">${Object.entries(HO).map(([k, n]) => `<button data-akt="ho" data-wert="${k}" aria-pressed="${F.homeoffice === k}">${n}</button>`).join('')}</div>
        <div id="buero" ${['hybrid', 'ueberwiegend'].includes(F.homeoffice) ? '' : 'hidden'}><label for="f_buero">Höchstens so viele Bürotage pro Woche</label>
          <div class="regler"><input type="range" id="f_buero" data-feld="buerotage_max" min="0" max="5" step="1" value="${F.buerotage_max}"><output id="o_buero">${F.buerotage_max} Tag${F.buerotage_max === 1 ? '' : 'e'}</output></div></div></div>
      <div class="feldgruppe"><h3>${icon('geld')}Gehalt</h3><p>In Tausend Euro brutto pro Jahr. Leer lassen, wenn es keine Rolle spielt.</p>
        <div class="raster2"><div><label for="f_gw" style="margin-top:0">Wunsch</label><input type="number" id="f_gw" data-feld="gehalt_wunsch" min="0" max="500" value="${F.gehalt_wunsch ?? ''}" placeholder="z. B. 75"></div>
        <div><label for="f_gm" style="margin-top:0">Minimum</label><input type="number" id="f_gm" data-feld="gehalt_min" min="0" max="500" value="${F.gehalt_min ?? ''}" placeholder="z. B. 65"></div></div></div>
      <div class="feldgruppe"><h3>${icon('person')}Stufe und Rahmen</h3>
        <div class="label" style="margin-top:4px">Stufe</div>${umschalter('stufen', STUFEN, k => F.stufen.includes(k))}
        <div class="label">Sprache der Stelle</div>${umschalter('sprachen', { deutsch: 'Deutsch', englisch: 'Englisch' }, k => F.sprachen.includes(k))}
        <div class="label">Anstellung</div>${umschalter('rahmen', { vollzeit: 'Vollzeit', teilzeit: 'Teilzeit', festanstellung: 'Nur Festanstellung' }, k => !!F[k])}</div>
      <div class="feldgruppe"><h3>${icon('x')}Was nie passt</h3><p>Stellen mit diesen Begriffen im Titel fliegen sofort raus.</p>${chipsFeld('ausschluesse', 'Begriff hinzufügen, Enter')}</div>
      <div class="feldgruppe"><h3>${icon('radar')}Quellen</h3>${umschalter('quellen', QUELLEN, k => F.quellen[k])}</div>
    </section>
    <div class="weiter-leiste"><span class="zaehler">Schreibt <code>config.toml</code> und <code>profil.md</code>, die vorige Fassung wird gesichert.</span>
      <button class="knopf haupt" data-akt="speichern">${icon('haken')}Suche speichern</button></div>
  </div><aside><section class="karte" id="zusammenfassung">${zusammenfassung()}</section></aside></div>`;
}
function zusammenfassung() {
  const nurRemote = F.homeoffice === 'nur_remote', remote = F.remote_bundesweit || ['ueberwiegend', 'nur_remote'].includes(F.homeoffice);
  const r = nurRemote ? 0 : 10 + Math.min(150, F.umkreis_km) * 0.42;
  const q = F.quellen, n = F.rollen.length;
  const anfragen = n * ((q.arbeitsagentur ? (nurRemote ? 0 : 1) + (remote ? 1 : 0) : 0) + (q.indeed ? (nurRemote ? 0 : 1) + (remote ? 1 : 0) : 0) + (q.linkedin ? (nurRemote ? 0 : 1) + (remote ? 1 : 0) : 0)) + (q.arbeitnow ? 1 : 0);
  const gehalt = F.gehalt_wunsch || F.gehalt_min ? [F.gehalt_wunsch ? `Wunsch ${F.gehalt_wunsch} k` : '', F.gehalt_min ? `ab ${F.gehalt_min} k` : ''].filter(Boolean).join(', ') : 'kein Rahmen';
  const ho = { egal: 'Präsenz egal', hybrid: `hybrid, bis ${F.buerotage_max} Bürotag${F.buerotage_max === 1 ? '' : 'e'}`, ueberwiegend: `überwiegend remote, bis ${F.buerotage_max} Bürotag${F.buerotage_max === 1 ? '' : 'e'}`, nur_remote: 'nur remote' }[F.homeoffice];
  return `<h2>So wird gesucht</h2>
    <svg class="radar-bild" viewBox="0 0 200 206" width="200" height="206" aria-hidden="true">
      <circle cx="100" cy="110" r="86" fill="none" stroke="${remote ? 'var(--akzent)' : 'var(--linie-stark)'}" stroke-dasharray="3 5" stroke-width="1.4"/>
      ${remote ? `<text x="100" y="12" text-anchor="middle" font-size="10.5" fill="var(--akzent)" font-weight="600">remote · ganz Deutschland</text>` : ''}
      ${r ? `<circle cx="100" cy="110" r="${r}" fill="var(--akzent-weich)" stroke="var(--akzent)" stroke-width="1.4"/>
      <text x="100" y="${Math.min(203, 110 + r + 13)}" text-anchor="middle" font-size="11" fill="var(--leise)">${F.umkreis_km} km</text>` : ''}
      <circle cx="100" cy="110" r="4" fill="var(--akzent)"/>
      ${F.ort && !nurRemote ? `<text x="100" y="${110 - r - 7}" text-anchor="middle" font-size="12" font-weight="600" fill="var(--text)">${esc(F.ort)}</text>` : ''}
    </svg>
    <ul class="uebersicht-liste">
      <li>${icon('ziel')}<span><b>${n} Rolle${n === 1 ? '' : 'n'}</b>${n ? `: ${esc(F.rollen.slice(0, 4).join(', '))}${n > 4 ? ' …' : ''}` : ''}</span></li>
      <li>${icon('haus')}<span>${ho}${F.wunschorte.length ? `; auch ${esc(F.wunschorte.join(', '))}` : ''}</span></li>
      <li>${icon('geld')}<span>${gehalt}</span></li>
      <li>${icon('person')}<span>${F.stufen.map(s => STUFEN[s]).join(', ') || 'jede Stufe'} · ${F.sprachen.map(s => s === 'deutsch' ? 'Deutsch' : 'Englisch').join(' oder ') || 'jede Sprache'}</span></li>
      <li>${icon('radar')}<span>etwa <b>${anfragen}</b> Suchanfragen pro Lauf über ${Object.values(q).filter(Boolean).length} Quellen</span></li>
    </ul>`;
}

// ---------------------------------------------------------------- Schritt 5: Fertig
function s5() {
  const lauf = S.status.lauf || {};
  const geschrieben = [['ziel', 'Suche', '<code>config.toml</code>: Rollen, Orte, Quellen, Vorsortierung', S.stand.suche_gespeichert],
    ['schild', 'Bewertungskriterien', '<code>profil.md</code>: danach bewertet Claude jede Stelle', S.stand.profil_vorhanden && S.stand.suche_gespeichert],
    ['person', 'Stammdaten', '<code>mappe/stammdaten.json</code>: Lebenslauf und Fakten', !!S.stand.stammdaten_uebernommen],
    ['bild', 'Foto', 'oben rechts im Lebenslauf', !!S.foto_aktuell]];
  return `<section class="karte"><h2 class="gross">Fertig eingerichtet</h2><p class="unter">Das steht jetzt bereit. Alles lässt sich jederzeit hier oder in den Stammdaten ändern.</p>
    <ul class="liste-was">${geschrieben.map(([sym, t, text, ok]) => `<li><span class="punkt" style="${ok ? '' : 'background:var(--chip);color:var(--leise)'}">${icon(ok ? sym : 'minus')}</span><span><b>${t}</b>${ok ? '' : ' <span class="leise">(übersprungen)</span>'}<br><span class="leise">${text}</span></span></li>`).join('')}</ul></section>
  <section class="karte"><h2 class="gross">Den ersten Lauf starten</h2>
    <p class="unter">${S.ki.zugang === 'aus'
      ? 'Ohne KI sammelt der Jobradar passende Stellen und sortiert sie nach deinen Suchbegriffen vor. Prüfen und bewerten tust du selbst. Dauert ein paar Minuten.'
      : `Claude sammelt passende Stellen, prüft sie an der Quelle, bewertet sie gegen dein Profil und schreibt für starke Treffer schon Entwürfe.
    Dauert zehn bis dreißig Minuten. ${zugangText(S.ki)}`} Wie du ihn danach täglich laufen lässt, steht in der README.</p>
    ${lauf.laeuft ? `<div class="fortschritt"><i></i></div><div class="zaehler">Der erste Lauf läuft seit ${datum(lauf.start)}. Du kannst die Seite schließen.</div>` : ''}
    ${lauf.fehler ? `<div class="hinweis fehler">${icon('warn')}<span>${esc(lauf.fehler)}</span></div>` : ''}
    ${lauf.ende && !lauf.fehler && !lauf.laeuft ? `<div class="hinweis ok">${icon('haken')}<span>Der erste Lauf ist durch. <a href="/">Zur Übersicht</a></span></div>` : ''}
    <div class="weiter-leiste"><a class="knopf still" href="/">Zur Übersicht</a>
      <button class="knopf haupt" data-akt="lauf" ${lauf.laeuft || !(S.ki.claude || S.ki.zugang === 'aus') ? 'disabled' : ''}>${icon('start')}Ersten Lauf starten</button></div></section>`;
}

// ---------------------------------------------------------------- Ereignisse
function chipDazu(k, wert) {
  fBeruehrt = true;
  const w = String(wert || '').trim().replace(/,$/, ''); if (!w) return;
  if (!F[k].some(x => x.toLowerCase() === w.toLowerCase())) F[k].push(w);
  render();
}
document.addEventListener('click', async ev => {
  const b = ev.target.closest('[data-akt]'); if (!b || b.disabled) return;
  const a = b.dataset.akt;
  try {
    if (a === 'geh') { ev.preventDefault(); zeige(Number(b.dataset.n)); }
    else if (a === 'loeschen') { await post(`/api/einrichtung/datei/${b.dataset.id}/loeschen`); await laden(); render(); }
    else if (a === 'foto_wahl') zuschnittStarten(S.fotos[Number(b.dataset.i)].url);
    else if (a === 'foto_abbruch') { zuschnitt = null; render(); }
    else if (a === 'foto_ok') {
      const blob = await new Promise(r => $('leinwand').toBlob(r, 'image/jpeg', 0.92));
      await post('/api/einrichtung/foto', blob, true); zuschnitt = null; await laden(); render(); toast('Foto übernommen.');
    }
    else if (a === 'foto_weg') { await post('/api/einrichtung/foto', new Blob([]), true); await laden(); render(); toast('Lebenslauf ohne Foto.'); }
    else if (a === 'auswerten') { b.disabled = true; await post('/api/einrichtung/auswerten'); await laden(); render(); }
    else if (a === 'uebernehmen') {
      const fakten = [...document.querySelectorAll('[data-fakt]')].filter(c => c.checked).map(c => S.vorschlag.stammdaten.fakten[Number(c.dataset.fakt)]);
      const alle = [...(S.vorschlag.stammdaten.schreibregeln || []), ...(S.vorschlag.ton || [])];
      const schreibregeln = [...document.querySelectorAll('[data-regel]')].filter(c => c.checked).map(c => alle[Number(c.dataset.regel)]);
      const d = await post('/api/einrichtung/stammdaten', { fakten, schreibregeln });
      await laden(); toast(`Stammdaten für ${d.name} übernommen.`); zeige(4);
    }
    else if (a === 'chip_weg') { fBeruehrt = true; F[b.dataset.k].splice(Number(b.dataset.i), 1); render(); }
    else if (a === 'chip_dazu') chipDazu(b.dataset.k, b.dataset.wert);
    else if (a === 'ho') { fBeruehrt = true; F.homeoffice = b.dataset.wert; render(); }
    else if (a === 'um') {
      fBeruehrt = true;
      const g = b.dataset.gruppe, w = b.dataset.wert;
      if (g === 'quellen') F.quellen[w] = !F.quellen[w];
      else if (g === 'rahmen') F[w] = !F[w];
      else F[g] = F[g].includes(w) ? F[g].filter(x => x !== w) : [...F[g], w];
      render();
    }
    else if (a === 'speichern') {
      document.querySelectorAll('[data-chip-eingabe]').forEach(i => { if (i.value.trim()) F[i.dataset.chipEingabe].push(i.value.trim()); });
      const d = await post('/api/einrichtung/suche', F); F = d.formular; fBeruehrt = false; await laden(); kostenLaden(); toast('Suche gespeichert.'); zeige(5);
    }
    else if (a === 'lauf') { b.disabled = true; await post('/api/einrichtung/lauf'); await laden(); render(); toast('Der erste Lauf ist gestartet.'); }
  } catch (ex) { toast(ex.message, { art: 'fehler', dauer: 7000 }); b.disabled = false; }
});
document.addEventListener('change', async ev => {
  const t = ev.target;
  if (t.id === 'datei_wahl' && t.files.length) hochladen([...t.files]);
  else if (t.dataset.art) { try { await post(`/api/einrichtung/datei/${t.dataset.art}/art`, { art: t.value }); await laden(); render(); } catch (ex) { toast(ex.message, { art: 'fehler' }); } }
  else if (t.dataset.feld === 'remote_bundesweit') { fBeruehrt = true; F.remote_bundesweit = t.checked; $('zusammenfassung').innerHTML = zusammenfassung(); }
});
document.addEventListener('input', ev => {
  const t = ev.target, k = t.dataset.feld;
  if (t.id === 'zoom' && zuschnitt) {
    const c = $('leinwand'), alt = zMass(c), mx = (c.width / 2 - zuschnitt.x) / alt, my = (c.height / 2 - zuschnitt.y) / alt;
    zuschnitt.z = Number(t.value); const neu = zMass(c); zuschnitt.x = c.width / 2 - mx * neu; zuschnitt.y = c.height / 2 - my * neu; zMalen(); return;
  }
  if (!k || k === 'remote_bundesweit') return;
  fBeruehrt = true;
  F[k] = t.type === 'range' ? Number(t.value) : t.type === 'number' ? (t.value === '' ? null : Number(t.value)) : t.value;
  if (k === 'umkreis_km') $('o_umkreis').textContent = `${F.umkreis_km} km`;
  if (k === 'buerotage_max') $('o_buero').textContent = `${F.buerotage_max} Tag${F.buerotage_max === 1 ? '' : 'e'}`;
  $('zusammenfassung').innerHTML = zusammenfassung();
});
document.addEventListener('keydown', ev => {
  const k = ev.target.dataset && ev.target.dataset.chipEingabe; if (!k) return;
  if (ev.key === 'Enter' || ev.key === ',') { ev.preventDefault(); chipDazu(k, ev.target.value); }
  else if (ev.key === 'Backspace' && !ev.target.value && F[k].length) { F[k].pop(); render(); }
});
['dragenter', 'dragover'].forEach(n => document.addEventListener(n, ev => { if (schritt === 1 && ev.dataTransfer?.types?.includes('Files')) { ev.preventDefault(); $('ablage')?.classList.add('drueber'); } }));
['dragleave', 'drop'].forEach(n => document.addEventListener(n, ev => { if (n === 'dragleave' && ev.relatedTarget) return; $('ablage')?.classList.remove('drueber'); }));
document.addEventListener('drop', ev => { if (schritt === 1 && ev.dataTransfer?.files?.length) { ev.preventDefault(); hochladen([...ev.dataTransfer.files]); } });

(async () => {
  await laden();
  const h = Number(location.hash.slice(1));
  schritt = h >= 1 && h <= 5 ? h : [1, 2, 3, 4].find(n => !fertig(n)) || 5;
  render();
})();
