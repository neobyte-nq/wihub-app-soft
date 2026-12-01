// WiHub · Bibliothèque: raftul de cărți + căutarea în Meilisearch (local).
// În Tauri căutarea trece prin comanda Rust „cauta”; în testul din browser, prin /api/cauta (unelte/server_test.py).
'use strict'
const $ = s => document.querySelector(s)

async function cauta(q) {
  const T = window.__TAURI__
  if (T && T.core) return T.core.invoke('cauta', { q })
  const r = await fetch('/api/cauta?q=' + encodeURIComponent(q))
  if (!r.ok) throw new Error('HTTP ' + r.status)
  return r.json()
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
}
// Meilisearch marchează potrivirea cu <em>…</em>; restul textului îl curățăm.
function cuEvidentiere(s) {
  return esc(s).replace(/&lt;em&gt;/g, '<em>').replace(/&lt;\/em&gt;/g, '</em>')
}
// cuvântul întreg care s-a potrivit (pentru căutarea din cititor), ex. „Morloc” -> „Morlocks”
function cuvantGasit(formatat, q) {
  const m = /([\p{L}\p{N}'’-]*)<em>([^<]+)<\/em>([\p{L}\p{N}'’-]*)/u.exec(formatat || '')
  return m ? (m[1] + m[2] + m[3]).replace(/^['’-]+|['’-]+$/g, '') : q
}

function linkCarte(c, loc, termen, cautare) {
  const p = new URLSearchParams({ id: c.carte ?? c.id })
  if (loc != null) p.set('loc', loc)
  if (termen) p.set('q', termen)
  if (cautare) p.set('cautare', cautare)
  return (c.format === 'pdf' ? 'citeste-pdf.html?' : 'citeste-epub.html?') + p
}

async function raft() {
  const carti = await (await fetch('carti/catalog.json')).json()
  $('#carti').innerHTML = carti.map(c => `
    <li><a href="${linkCarte(c)}" data-id="${c.id}">
      ${c.coperta ? `<img src="${esc(c.coperta)}" alt="">` : '<span class="fara">📖</span>'}
      <b>${esc(c.titlu)}</b>
      <small>${esc(c.autor)}</small><span class="eticheta">${c.format.toUpperCase()}</span>
    </a></li>`).join('')
}

async function arataRezultate(q) {
  $('#rezultate').hidden = false
  $('#raft').hidden = true
  $('#rez-titlu').textContent = 'Recherche…'
  $('#rez-lista').innerHTML = ''
  try {
    const r = await cauta(q)
    const n = r.estimatedTotalHits ?? r.hits.length
    $('#rez-titlu').textContent = n ? `${n} passage(s) pour « ${q} »` : `Aucun résultat pour « ${q} »`
    $('#rez-lista').innerHTML = r.hits.map(h => {
      const f = h._formatted || h
      const termen = cuvantGasit(f.text, q)
      const unde = h.format === 'pdf' ? `page ${h.loc}` : `chapitre ${h.loc}`
      return `<li data-carte="${h.carte}"><a href="${linkCarte(h, h.loc, termen, q)}">${esc(h.titlu)}</a>
        <span class="info">· ${esc(h.autor)} · ${unde}</span><p>${cuEvidentiere(f.text)}</p></li>`
    }).join('')
  } catch (e) {
    $('#rez-titlu').textContent = 'La recherche ne répond pas (' + e + ')'
  }
}

$('#f-cauta').addEventListener('submit', e => {
  e.preventDefault()
  const q = $('#q').value.trim()
  if (q) { history.replaceState(null, '', '?q=' + encodeURIComponent(q)); arataRezultate(q) }
})
$('#rez-inchide').addEventListener('click', () => {
  $('#rezultate').hidden = true; $('#raft').hidden = false; $('#q').value = ''
  history.replaceState(null, '', location.pathname)
})

raft()
const q0 = new URLSearchParams(location.search).get('q')
if (q0) { $('#q').value = q0; arataRezultate(q0) }
