// Cititorul EPUB (foliate-js). Parametri: ?id=<carte>[&loc=<capitol>&q=<cuvânt>]
// Cu loc + q: deschide capitolul găsit de Meilisearch și sare la primul loc unde apare cuvântul.
import './lib/foliate/view.js'
import { Cititor, butonVoce, limbaVoce } from './voce.js'

const $ = s => document.querySelector(s)
const p = new URLSearchParams(location.search)
const id = Number(p.get('id')), loc = p.get('loc'), q = p.get('q')
const stare = t => { $('#stare').textContent = t; document.body.dataset.stare = t }
window.wihub = { gata: false, eroare: null }

const CSS = `
  html { color-scheme: light; }
  p, li, blockquote, dd { line-height: 1.5; text-align: justify; hyphens: auto; }
  pre { white-space: pre-wrap !important; }`

async function main() {
  const carti = await (await fetch('carti/catalog.json')).json()
  const c = carti.find(x => x.id === id)
  if (!c) throw new Error('livre introuvable: ' + id)
  if (q) $('#inapoi').href = 'index.html?q=' + encodeURIComponent(p.get('cautare') || q)
  $('#titlu').textContent = `${c.titlu} — ${c.autor}`
  document.title = 'WiHub · ' + c.titlu

  const view = document.createElement('foliate-view')
  $('#zona').append(view)
  await view.open(c.fisier)
  view.renderer.setStyles?.(CSS)
  let laMutare = null
  view.addEventListener('relocate', e => {
    const f = e.detail.fraction ?? 0
    stare(`${Math.round(f * 100)} %`)
    window.wihub.loc = e.detail
    laMutare?.(); laMutare = null
  })

  // citire cu voce: pagina vizibilă, apoi pagina următoare
  const cititor = new Cititor(limbaVoce(c.limba), {
    textPagina: async () => window.wihub.loc?.range?.toString() || '',
    urmatoarea: async () => {
      const inainte = window.wihub.loc?.fraction
      const mutat = new Promise(r => { laMutare = r; setTimeout(r, 4000) })
      await view.next(); await mutat
      return window.wihub.loc?.fraction !== inainte
    },
  })
  butonVoce(cititor)
  window.wihub.cititor = cititor
  $('#stanga').onclick = () => view.goLeft()
  $('#dreapta').onclick = () => view.goRight()
  document.addEventListener('keydown', e => {
    if (e.key === 'ArrowLeft') view.goLeft()
    if (e.key === 'ArrowRight') view.goRight()
  })

  window.wihub.view = view
  window.wihub.capitole = view.book.sections.length
  if (loc != null) {
    await view.goTo(Number(loc))
    if (q) {
      let gasit = null
      for await (const r of view.search({ query: q, index: Number(loc), matchCase: false, matchDiacritics: false, matchWholeWords: false })) {
        if (r && r.cfi) { gasit = r; break }
      }
      if (gasit) { await view.goTo(gasit.cfi); window.wihub.gasit = gasit.excerpt }
      else window.wihub.gasit = null
    }
  } else {
    await view.renderer.next()
  }
  window.wihub.gata = true
}

main().catch(e => { console.error(e); window.wihub.eroare = String(e); stare('Erreur: ' + e) })
