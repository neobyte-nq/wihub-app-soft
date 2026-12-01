// Citire cu voce (Piper, local). În Tauri: comanda Rust „voce”; în testul din browser: /api/voce (unelte/server_test.py).
// Cititorul ia textul paginii, îl taie în propoziții, le face sunet una câte una (următoarea se pregătește
// cât o citește pe cea de acum), iar la sfârșitul paginii trece singur la pagina următoare.

export function limbaVoce(l) {
  l = String(l || '').toLowerCase()
  if (['fr', 'fra', 'fre'].includes(l)) return 'fr'
  if (['ro', 'ron', 'rum'].includes(l)) return 'ro'
  return 'en'
}

export async function sunet(text, limba) {
  const T = window.__TAURI__
  let date
  if (T && T.core) date = await T.core.invoke('voce', { text, limba })
  else {
    const r = await fetch('/api/voce', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, limba }) })
    if (!r.ok) throw new Error('voce HTTP ' + r.status)
    date = await r.arrayBuffer()
  }
  return new Blob([date instanceof ArrayBuffer ? date : new Uint8Array(date)], { type: 'audio/wav' })
}

// propoziții de cel mult ~300 de caractere
export function bucati(text) {
  const t = String(text || '').replace(/\s+/g, ' ').trim()
  if (!t) return []
  const prop = t.match(/[^.!?…]+[.!?…]+["'’”»)]*\s*|[^.!?…]+$/g) || [t]
  const rez = []; let b = ''
  for (const p of prop) {
    if (b && (b + p).length > 300) { rez.push(b.trim()); b = '' }
    b += p
    while (b.length > 450) { const i = b.lastIndexOf(' ', 300); rez.push(b.slice(0, i > 0 ? i : 300).trim()); b = b.slice(i > 0 ? i : 300) }
  }
  if (b.trim()) rez.push(b.trim())
  return rez
}

// textPagina(): Promise<string> · urmatoarea(): Promise<bool> (false = sfârșitul cărții) · stare(t): pentru buton
export class Cititor {
  constructor(limba, { textPagina, urmatoarea, stare }) {
    Object.assign(this, { limba, textPagina, urmatoarea, stare })
    this.merge = false; this.audio = null
    this.jurnal = window.wihub.voce = { bucati: 0, eroare: null, ultima: '' }
  }
  async start() {
    if (this.merge) return
    this.merge = true; this.stare('citesc')
    try {
      while (this.merge) {
        const lista = bucati(await this.textPagina())
        let urm = lista.length ? sunet(lista[0], this.limba) : null
        for (let i = 0; i < lista.length && this.merge; i++) {
          const blob = await urm
          urm = i + 1 < lista.length ? sunet(lista[i + 1], this.limba) : null
          if (!this.merge) break
          await this.canta(blob)
          this.jurnal.bucati++; this.jurnal.ultima = lista[i]
        }
        if (!this.merge) break
        if (!(await this.urmatoarea())) break
      }
    } catch (e) { console.error(e); this.jurnal.eroare = String(e) }
    this.merge = false; this.stare('oprit')
  }
  canta(blob) {
    return new Promise(gata => {
      const url = URL.createObjectURL(blob)
      const a = this.audio = new Audio(url)
      if (window.wihub.test) { a.muted = true; a.playbackRate = 4 }   // doar la test: fără sunet în boxe, mai repede
      const sfarsit = () => { URL.revokeObjectURL(url); gata() }
      a.onended = sfarsit; a.onerror = () => { this.jurnal.eroare = 'audio: ' + (a.error?.message || a.error?.code); sfarsit() }
      a.play().catch(e => { this.jurnal.eroare = 'play: ' + e; sfarsit() })
      this.oprireSunet = sfarsit
    })
  }
  stop() {
    this.merge = false
    if (this.audio) { this.audio.pause(); this.oprireSunet?.() }
  }
  comuta() { this.merge ? this.stop() : this.start() }
}

// butonul din bara de sus
export function butonVoce(cititor) {
  const b = document.getElementById('voce')
  b.hidden = false
  const arata = t => { b.textContent = t === 'citesc' ? '⏹ Arrêter' : '🔊 Écouter'; b.dataset.stare = t }
  cititor.stare = arata; arata('oprit')
  b.onclick = () => cititor.comuta()
}
