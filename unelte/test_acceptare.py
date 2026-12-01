#!/usr/bin/env python3
"""Testul de acceptare al fișei (în Firefox fără ecran, prin Marionette):
  - 3 EPUB + 1 PDF se deschid și se afișează (text vizibil, capturi în teste/);
  - o căutare cu cuvântul corect și una cu cuvântul scris greșit găsesc pasajul și cititorul sare la el.
  python3 unelte/test_acceptare.py [http://127.0.0.1:8791/]
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marionette import FF

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8791/"
OUT = os.path.join(WS, "teste"); os.makedirs(OUT, exist_ok=True)
ff = FF(os.path.join(WS, "stare", "ff-profil-test"), 1280, 900)
rez = {}


def asteapta(cond, t=30):
    for _ in range(t * 4):
        try:
            if ff.js("return " + cond):
                return True
        except Exception:
            pass
        time.sleep(0.25)
    return False


def text_epub():
    return ff.js("return window.wihub.view.renderer.getContents().map(c => c.doc.body.textContent).join(' ')") or ""


def text_pdf():
    return ff.js("""const w = document.querySelector('iframe')?.contentWindow; const a = w && w.PDFViewerApplication;
      if (!a || !a.pdfDocument) return '';
      return [...w.document.querySelectorAll('.textLayer')].map(t => t.textContent).join(' ')""") or ""


def ok(nume, bun, detalii):
    rez[nume] = {"ok": bool(bun), **detalii}
    print(("OK   " if bun else "GREȘ ") + nume, json.dumps(detalii, ensure_ascii=False)[:300])


try:
    # 1. biblioteca
    ff.go(U + "index.html"); asteapta("document.querySelectorAll('#carti li').length >= 4")
    carti = ff.js("return [...document.querySelectorAll('#carti li')].map(l => l.innerText.replace(/\\n/g,' · '))")
    ok("biblioteca", len(carti) == 4, {"carti": carti}); ff.shot(os.path.join(OUT, "01-biblioteca.png"))

    # 2. cele 3 EPUB
    for cid in (1, 2, 3):
        ff.go(U + f"citeste-epub.html?id={cid}")
        asteapta("window.wihub && (window.wihub.gata || window.wihub.eroare)")
        time.sleep(1.5)
        ff.js("document.getElementById('dreapta').click()"); time.sleep(1.5)   # coperta e doar poză: trec la pagina următoare
        t = text_epub()
        ok(f"epub-{cid}", ff.js("return window.wihub.gata") and len(t.strip()) > 100,
           {"titlu": ff.js("return document.getElementById('titlu').textContent"), "capitole": ff.js("return window.wihub.capitole"),
            "eroare": ff.js("return window.wihub.eroare"), "caractere_vizibile": len(t), "inceput": " ".join(t.split())[:80]})
        ff.shot(os.path.join(OUT, f"02-epub-{cid}.png"))

    # 3. PDF
    ff.go(U + "citeste-pdf.html?id=4&loc=3")
    asteapta("(document.querySelector('iframe')?.contentWindow?.PDFViewerApplication?.pagesCount || 0) > 0")
    asteapta("document.querySelector('iframe').contentWindow.document.querySelector('.textLayer span') != null")
    time.sleep(1.5)
    t = text_pdf()
    ok("pdf-4", len(t.strip()) > 50, {"pagini": ff.js("return document.querySelector('iframe').contentWindow.PDFViewerApplication.pagesCount"),
                                      "canvas": ff.js("return document.querySelector('iframe').contentWindow.document.querySelectorAll('canvas').length"),
                                      "inceput": t.strip()[:80]})
    ff.shot(os.path.join(OUT, "03-pdf-4.png"))

    # 4. căutări: corect și greșit, în EPUB și în PDF
    for i, (q, asteptat_carte, cuvant) in enumerate([("Phileas", 1, "Phileas"), ("Phileaz", 1, "Phileas"),
                                                      ("Morlocks", 4, "Morlocks"), ("Morlok", 4, "Morlocks")]):
        ff.go(U + "index.html?q=" + q)
        asteapta("document.querySelectorAll('#rez-lista li').length > 0 || /Aucun|ne répond/.test(document.getElementById('rez-titlu').textContent)")
        titlu = ff.js("return document.getElementById('rez-titlu').textContent")
        prim = ff.js("const l = document.querySelector('#rez-lista li'); return l ? {carte: +l.dataset.carte, text: l.innerText.slice(0, 160), em: l.querySelector('em')?.textContent, href: l.querySelector('a').getAttribute('href')} : null")
        ff.shot(os.path.join(OUT, f"04-cauta-{i}-{q}.png"))
        bun = bool(prim) and prim["carte"] == asteptat_carte and (prim["em"] or "").lower().startswith(cuvant.lower()[:5])
        # deschid primul rezultat: cititorul trebuie să ajungă la cuvânt
        ajuns = None
        if prim:
            ff.js("document.querySelector('#rez-lista li a').click()")
            if asteptat_carte == 4:
                asteapta("(document.querySelector('iframe')?.contentWindow?.PDFViewerApplication?.pagesCount || 0) > 0")
                asteapta("document.querySelector('iframe').contentWindow.document.querySelector('.textLayer .highlight') != null", 20)
                time.sleep(1)
                ajuns = ff.js("const d = document.querySelector('iframe').contentWindow; return {pagina: d.PDFViewerApplication.page, evidentiat: d.document.querySelector('.textLayer .highlight')?.textContent || null}")
                bun = bun and bool(ajuns and ajuns["evidentiat"])
            else:
                asteapta("window.wihub && (window.wihub.gata || window.wihub.eroare)")
                time.sleep(1.5)
                ajuns = ff.js("return {gasit: window.wihub.gasit || null, fractie: window.wihub.loc?.fraction}")
                bun = bun and bool(ajuns and ajuns["gasit"])
            ff.shot(os.path.join(OUT, f"05-deschis-{i}-{q}.png"))
        ok(f"cauta-{q}", bun, {"rezultate": titlu, "primul": prim, "in_cititor": ajuns})
    # 5. citire cu voce (Piper): fără sunet în boxe și de 4 ori mai repede (wihub.test)
    for nume, url, gata in [("voce-epub", "citeste-epub.html?id=1&loc=2", "window.wihub && window.wihub.gata"),
                            ("voce-pdf", "citeste-pdf.html?id=4&loc=3",
                             "(document.querySelector('iframe')?.contentWindow?.PDFViewerApplication?.pagesCount || 0) > 0 && document.querySelector('iframe').contentWindow.document.querySelector('.textLayer span')")]:
        ff.go(U + url); asteapta(gata); time.sleep(1.5)
        ff.js("window.wihub.test = true; document.getElementById('voce').click()")
        asteapta("window.wihub.voce && (window.wihub.voce.bucati >= 2 || window.wihub.voce.eroare)", 90)
        v = ff.js("return {buton: document.getElementById('voce').dataset.stare, ...window.wihub.voce}")
        ff.shot(os.path.join(OUT, f"06-{nume}.png"))
        ff.js("document.getElementById('voce').click()"); time.sleep(0.5)
        oprit = ff.js("return document.getElementById('voce').dataset.stare")
        # pagina următoare (ce face cititorul singur la sfârșitul paginii)
        inainte = ff.js("return window.wihub.loc?.fraction ?? document.querySelector('iframe')?.contentWindow?.PDFViewerApplication?.page")
        ff.ajs("const gata = arguments[arguments.length - 1]; window.wihub.cititor.urmatoarea().then(gata)")
        time.sleep(1)
        dupa = ff.js("return window.wihub.loc?.fraction ?? document.querySelector('iframe')?.contentWindow?.PDFViewerApplication?.page")
        ok(nume, v["bucati"] >= 2 and not v["eroare"] and v["buton"] == "citesc" and oprit == "oprit" and dupa != inainte,
           {"propozitii_citite": v["bucati"], "ultima": v["ultima"][:70], "eroare": v["eroare"], "oprit": oprit,
            "pagina_inainte": inainte, "pagina_dupa": dupa})
finally:
    ff.gata()

with open(os.path.join(OUT, "rezultat.json"), "w") as f:
    json.dump(rez, f, ensure_ascii=False, indent=1)
toate = all(v["ok"] for v in rez.values())
print("\nTOTAL:", "TOATE TESTELE AU TRECUT" if toate else "UNELE TESTE AU PICAT", f"({sum(v['ok'] for v in rez.values())}/{len(rez)})")
sys.exit(0 if toate else 1)
