#!/usr/bin/env python3
"""WiHub App/Soft · cititor e-book: din biblioteca Calibre face catalogul aplicației și indexul Meilisearch.

  python3 unelte/construieste.py

1. citește biblioteca Calibre (biblioteca/) cu `calibredb list`;
2. copiază fiecare carte (EPUB sau PDF) și coperta în app/ui/carti/ + catalog.json;
3. scoate textul: EPUB pe capitole (după ordinea din cartea însăși), PDF pe pagini (pdftotext);
4. îl taie în pasaje mici și le pune în Meilisearch (local, 127.0.0.1, fără internet), indexul „pasaje”.

Totul local; nu se face nicio conexiune în afara calculatorului.
"""
import html.parser, json, os, posixpath, re, secrets, shutil, subprocess, sys, time, urllib.error, urllib.request, zipfile
import xml.etree.ElementTree as ET

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB = os.path.join(WS, "biblioteca")
UI_CARTI = os.path.join(WS, "app", "ui", "carti")
DATE = os.path.join(WS, "date")
MEILI_DB = os.path.join(DATE, "meili")
CHEIE = os.path.join(DATE, "meili.cheie")
MEILI_BIN = os.path.join(WS, "terti", "meilisearch", "meilisearch-linux-amd64")
CALIBREDB = os.path.join(WS, "terti", "calibre", "calibre-9.19.0", "calibredb")
PORT = int(os.environ.get("WIHUB_MEILI_PORT", "7781"))
ADR = f"http://127.0.0.1:{PORT}"
PASAJ = 700  # caractere pe pasaj, cam un paragraf mare


def mediu_calibre():
    e = dict(os.environ)
    e.setdefault("CALIBRE_CONFIG_DIRECTORY", os.path.join(WS, "stare", "calibre-config"))
    e.setdefault("CALIBRE_CACHE_DIRECTORY", os.path.join(WS, "stare", "calibre-cache"))
    e.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.makedirs(e["CALIBRE_CONFIG_DIRECTORY"], exist_ok=True)
    os.makedirs(e["CALIBRE_CACHE_DIRECTORY"], exist_ok=True)
    return e


# ---------- 1. biblioteca Calibre ----------
def carti_calibre():
    out = subprocess.run([CALIBREDB, "--with-library", BIB, "list", "--for-machine",
                          "-f", "title,authors,formats,languages,cover,pubdate"],
                         capture_output=True, text=True, env=mediu_calibre(), check=True).stdout
    return json.loads(out)


# ---------- 3. text ----------
class Text(html.parser.HTMLParser):
    BLOC = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "blockquote", "section", "article"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bucati, self.sari = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.sari += 1
        elif tag in self.BLOC:
            self.bucati.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.sari = max(0, self.sari - 1)
        elif tag in self.BLOC:
            self.bucati.append("\n")

    def handle_data(self, data):
        if not self.sari:
            self.bucati.append(data)

    def text(self):
        t = "".join(self.bucati)
        paragrafe = [re.sub(r"\s+", " ", p).strip() for p in t.split("\n")]
        return [p for p in paragrafe if p]


def sectiuni_epub(cale):
    """Lista de (index_în_spine, [paragrafe]) în ordinea cărții; indexul e același pe care îl folosește foliate-js."""
    z = zipfile.ZipFile(cale)
    cont = ET.fromstring(z.read("META-INF/container.xml"))
    opf_cale = cont.find(".//{*}rootfile").get("full-path")
    opf = ET.fromstring(z.read(opf_cale))
    baza = posixpath.dirname(opf_cale)
    manifest = {i.get("id"): i.get("href") for i in opf.find("{*}manifest")}
    rez = []
    for idx, ref in enumerate(opf.find("{*}spine").findall("{*}itemref")):
        href = manifest.get(ref.get("idref"))
        if not href:
            continue
        nume = posixpath.normpath(posixpath.join(baza, urllib.request.unquote(href.split("#")[0])))
        try:
            p = Text(); p.feed(z.read(nume).decode("utf-8", "replace"))
        except KeyError:
            continue
        rez.append((idx, p.text()))
    return rez


def pagini_pdf(cale):
    t = subprocess.run(["pdftotext", "-enc", "UTF-8", cale, "-"], capture_output=True, text=True, check=True).stdout
    rez = []
    for nr, pag in enumerate(t.split("\f"), start=1):
        paragrafe = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", pag)]
        paragrafe = [p for p in paragrafe if p]
        if paragrafe:
            rez.append((nr, paragrafe))
    return rez


def pasaje(paragrafe):
    buc = ""
    for p in paragrafe:
        if buc and len(buc) + len(p) > PASAJ:
            yield buc
            buc = ""
        buc = (buc + " " + p).strip()
        while len(buc) > PASAJ * 2:          # paragraf foarte lung: îl tai la un spațiu
            taie = buc.rfind(" ", 0, PASAJ)
            taie = taie if taie > 0 else PASAJ
            yield buc[:taie]
            buc = buc[taie:].strip()
    if buc:
        yield buc


# ---------- 4. Meilisearch ----------
def cere(metoda, cale, cheie, corp=None):
    date = json.dumps(corp).encode() if corp is not None else None
    r = urllib.request.Request(ADR + cale, data=date, method=metoda,
                               headers={"Authorization": f"Bearer {cheie}", "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as raspuns:
        return json.loads(raspuns.read() or b"{}")


def asteapta(cheie, task):
    uid = task["taskUid"]
    for _ in range(600):
        t = cere("GET", f"/tasks/{uid}", cheie)
        if t["status"] in ("succeeded", "failed", "canceled"):
            if t["status"] != "succeeded":
                sys.exit(f"STOP: Meilisearch, sarcina {uid}: {t.get('error')}")
            return t
        time.sleep(0.2)
    sys.exit(f"STOP: Meilisearch, sarcina {uid} nu s-a terminat")


def porneste_meili(cheie):
    os.makedirs(DATE, exist_ok=True)
    jurnal = open(os.path.join(DATE, "meili-construieste.log"), "a")
    p = subprocess.Popen([MEILI_BIN, "--db-path", MEILI_DB, "--http-addr", f"127.0.0.1:{PORT}",
                          "--master-key", cheie, "--no-analytics", "--env", "production"],
                         stdout=jurnal, stderr=jurnal, cwd=DATE)
    for _ in range(150):
        try:
            with urllib.request.urlopen(ADR + "/health", timeout=1):
                return p
        except Exception:
            if p.poll() is not None:
                sys.exit("STOP: Meilisearch nu a pornit (vezi date/meili-construieste.log)")
            time.sleep(0.2)
    p.terminate(); sys.exit("STOP: Meilisearch nu răspunde")


def main():
    for f in (MEILI_BIN, CALIBREDB):
        if not os.path.exists(f):
            sys.exit(f"STOP: lipsește {f}")
    os.makedirs(DATE, exist_ok=True)
    if not os.path.exists(CHEIE):
        with open(CHEIE, "w") as f:
            f.write(secrets.token_urlsafe(32))
        os.chmod(CHEIE, 0o600)
    cheie = open(CHEIE).read().strip()

    print("== 1. Biblioteca Calibre")
    carti = carti_calibre()
    os.makedirs(UI_CARTI, exist_ok=True)
    catalog, documente = [], []
    for c in sorted(carti, key=lambda c: c["id"]):
        formate = {f.rsplit(".", 1)[-1].lower(): f for f in c.get("formats", [])}
        fmt = "epub" if "epub" in formate else ("pdf" if "pdf" in formate else None)
        if not fmt:
            print(f"   sar peste #{c['id']} {c['title']}: nici EPUB, nici PDF"); continue
        fisier = f"{c['id']}.{fmt}"
        shutil.copyfile(formate[fmt], os.path.join(UI_CARTI, fisier))
        coperta = None
        if c.get("cover") and os.path.exists(c["cover"]):
            coperta = f"{c['id']}.jpg"; shutil.copyfile(c["cover"], os.path.join(UI_CARTI, coperta))
        autor = " & ".join(c["authors"]) if isinstance(c["authors"], list) else c["authors"]
        carte = {"id": c["id"], "titlu": c["title"], "autor": autor, "format": fmt, "fisier": "carti/" + fisier,
                 "coperta": "carti/" + coperta if coperta else None, "limba": (c.get("languages") or [""])[0]}
        catalog.append(carte)

        # ---------- 3. text pe pasaje ----------
        bucati = sectiuni_epub(formate[fmt]) if fmt == "epub" else pagini_pdf(formate[fmt])
        n = 0
        for loc, paragrafe in bucati:
            for k, text in enumerate(pasaje(paragrafe)):
                documente.append({"id": f"c{c['id']}-{loc}-{k}", "carte": c["id"], "titlu": c["title"],
                                  "autor": autor, "format": fmt, "loc": loc, "text": text})
                n += 1
        print(f"   #{c['id']} {fmt.upper()} {c['title']} — {autor}: {len(bucati)} {'capitole' if fmt == 'epub' else 'pagini'}, {n} pasaje")
    with open(os.path.join(UI_CARTI, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=1)
    print(f"   catalog: {len(catalog)} cărți -> app/ui/carti/catalog.json")

    print("== 4. Meilisearch")
    p = porneste_meili(cheie)
    try:
        try:
            cere("GET", "/indexes/pasaje", cheie)
            asteapta(cheie, cere("DELETE", "/indexes/pasaje", cheie))   # indexul se reface de la zero
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        asteapta(cheie, cere("POST", "/indexes", cheie, {"uid": "pasaje", "primaryKey": "id"}))
        asteapta(cheie, cere("PATCH", "/indexes/pasaje/settings", cheie, {
            "searchableAttributes": ["text", "titlu", "autor"],
            "displayedAttributes": ["id", "carte", "titlu", "autor", "format", "loc", "text"],
            "filterableAttributes": ["carte", "format"],
            "typoTolerance": {"enabled": True, "minWordSizeForTypos": {"oneTypo": 4, "twoTypos": 8}},
        }))
        for i in range(0, len(documente), 1000):
            asteapta(cheie, cere("POST", "/indexes/pasaje/documents", cheie, documente[i:i + 1000]))
        st = cere("GET", "/indexes/pasaje/stats", cheie)
        print(f"   [OK] {st['numberOfDocuments']} pasaje în indexul „pasaje” (date/meili)")
    finally:
        p.terminate(); p.wait(10)


if __name__ == "__main__":
    main()
