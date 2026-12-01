# Raport · WiHub App/Soft, punctul 5: Cititor e-book (01.12.2026)

**Stare: gata pe Linux.** Aplicația Tauri e construită (`app/src-tauri/target/release/wihub-biblioteca`, 20 MB)
și a trecut testul de acceptare **9/9 de două ori**: o dată în Firefox fără ecran, o dată în fereastra aplicației Tauri.

## Ce s-a instalat (toate în WIHUB-APP-SOFT/, câte un `SURSA.md` cu sursa, licența și sha256)
| Ce | Versiune | Licență | Unde |
|---|---|---|---|
| foliate-js (afișare EPUB) | commit 78914ae (01.05.2026, proiectul nu are versiuni numerotate) | MIT | `terti/foliate-js`, copiat în `app/ui/lib/foliate` |
| pdf.js (afișare PDF) | 6.5.438 | Apache-2.0 | `terti/pdfjs`, copiat în `app/ui/lib/pdfjs` |
| Meilisearch (căutare) | 1.59.0, ediția comunitară | MIT | `terti/meilisearch` |
| Calibre (organizează biblioteca) | 9.19.0 | GPL-3.0 | `terti/calibre`; biblioteca în `biblioteca/` |
| Rust | 1.100.1 | MIT/Apache | `terti/rust` (nu în `~`) |
| Tauri | 2.13.0 (tauri-build 2.8.0, wry 0.58.2, CLI 2.13.0), ureq 3.5.2, serde_json 1.0.154 | MIT/Apache | `app/` (toate versiunile în `Cargo.lock`) |
| Pachete de sistem (instalate de Aurel cu `sudo-aurel/pachete-tauri.sh`) | WebKitGTK 2.54.3 (dev), pkg-config etc. | — | Debian 13 |

Cărțile (domeniul public, descărcate o dată, `carti-descarcate/SURSA.md`): Gutenberg era în mentenanță (503),
așa că toate vin de la **Standard Ebooks**:
- EPUB: *Around the World in Eighty Days* (Verne), *Pride and Prejudice* (Austen), *The Adventures of Sherlock Holmes* (Doyle);
- PDF: *The Time Machine* (Wells), făcut cu Calibre din EPUB-ul Standard Ebooks (A5, 102 pagini).

## Cum e făcută
- `biblioteca/` = biblioteca Calibre (4 cărți, cu titlu, autor și copertă).
- `unelte/construieste.py` citește biblioteca Calibre și face:
  - catalogul aplicației (`app/ui/carti/`);
  - textul cărților, tăiat în pasaje (EPUB pe capitole, PDF pe pagini);
  - indexul Meilisearch (`date/meili`, 2937 de pasaje), cu toleranță la greșeli de scriere.
- Aplicația (`app/ui/`):
  - raftul cu coperți;
  - căutarea, care arată pasajele cu cuvântul colorat;
  - un clic pe un rezultat deschide cartea **exact la locul găsit**: EPUB prin foliate-js, PDF prin vizualizatorul pdf.js (pagina + cuvântul colorat).
- Tauri (`app/src-tauri/`) pornește Meilisearch doar pe `127.0.0.1:7781`, cu `--no-analytics`, și îl oprește la închidere.
  Căutarea trece prin comanda Rust `cauta`.
- **Nicio conexiune în afară în timpul folosirii:** paginile, bibliotecile JS, cărțile și indexul sunt locale. Internetul s-a folosit doar la descărcarea unică.
- Interfața e în franceză, ca în kioskul WiHub.

## Teste
Același test, de două ori:
- `unelte/test_acceptare.py`: Firefox fără ecran, capturi în `teste/`;
- `testeaza-app.sh`: fereastra Tauri, rezultat în `teste/rezultat-tauri.json`.

Amândouă: **9/9**.

| Test | Rezultat |
|---|---|
| Biblioteca: 4 cărți cu copertă | OK |
| EPUB Verne / Austen / Doyle se deschid și arată textul | OK (41 / 65 / 16 capitole) |
| PDF Wells se deschide, 102 pagini, text pe pagină | OK |
| Căutare corectă „Phileas” | OK: 197 pasaje, cartea se deschide la „Phileas Fogg…” |
| Căutare greșită „Phileaz” | OK: găsește „Phileas”, cartea se deschide la el |
| Căutare corectă „Morlocks” (în PDF) | OK: pagina 78, cuvântul colorat |
| Căutare greșită „Morlok” | OK: găsește „Morlocks”, pagina 78 |

## Ce nu merge / nu e făcut
- Android / iOS / Windows / Mac: nu s-au construit (s-a lucrat doar pe Linux, pe stup).
  Meilisearch e acum un program separat pentru Linux: pe telefon trebuie altă soluție (de hotărât).
- Cărțile sunt puse în interiorul programului. E bine pentru 4 cărți, dar pentru o bibliotecă mare trebuie citite de pe disc.
- Pachet de instalare (.deb / AppImage): nu e făcut încă (`bundle` oprit). Programul merge din `porneste.sh`.
- Corectat pe drum: serverul de test lăsa Meilisearch pornit după oprire. Reparat și verificat.
  Aplicația Tauri își oprește corect Meilisearch-ul la închidere (verificat).

## Cum se pornește
- **Aplicația:** `bash /media/stup/NEOBYTE_INDEX/NEOBYTE/FABRICA/WIHUB-APP-SOFT/porneste.sh`. Setările WebKit stau în `stare/`, nu în `~`.
- **Construire din nou** (după schimbări): `bash construieste-app.sh`.
- **Test:** `bash testeaza-app.sh` (fereastra se deschide și se închide singură).
- **Probă în browser, fără Tauri:** `python3 unelte/server_test.py`, apoi `http://127.0.0.1:8791/`.
- **Carte nouă:**
  1. `source mediu.sh; calibredb --with-library biblioteca add <carte.epub|pdf>`;
  2. `python3 unelte/construieste.py`;
  3. din nou `construieste-app.sh`.

## Ce rămâne de hotărât în chat
- Fișa spune „FĂRĂ Ollama”, iar regula FABRICA spune „Ollama scrie codul”. Am înțeles că fișa e mai precisă, așa că **Ollama n-a scris nimic aici**. Așa ați vrut?
- Cărți în franceză / română (Gutenberg, când revine; Standard Ebooks are doar engleză)?
- Calibre și Meilisearch pe Android/iOS: Meilisearch nu merge pe telefon. Căutare făcută direct în aplicație pentru mobil?
- Calibre a scris la început setări în `~/.config/calibre` și `~/.cache/calibre`. Le-am mutat în `_to_delete/calibre-din-home/`; acum stau în `stare/`.
  `_to_delete/` mai are capturile rulărilor de test vechi. Se pot șterge?
- Discul NEOBYTE_INDEX e plin 98% (12 GB liberi). Rust și construirea ocupă aici ~2,7 GB (`terti/rust` 1,4 GB, `app/src-tauri/target` 1,3 GB).
