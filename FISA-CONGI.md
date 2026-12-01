# Fișă pentru Congi — WiHub App/Soft, punctul 5: Cititor e-book

Data: 2026-12-01 · Comandă: Aurel (Neobyte)

## Reguli
- Softul este de sine stătător: FĂRĂ Ollama, fără AI, fără servere externe.
- Numai motoare și biblioteci open-source (nimic legat de Google/Microsoft).
- Lucrezi DOAR în `/media/stup/NEOBYTE_INDEX/NEOBYTE/FABRICA/WIHUB-APP-SOFT/`. Nu crea alte directoare în afara lui.
- Baza aplicației: Tauri (multi-platformă: Linux, Windows, Mac, Android, iOS).

## Ce construiești
1. Afișare cărți: foliate-js (EPUB) și pdf.js (PDF).
2. Motor de căutare: Meilisearch, local, cu toleranță la greșeli de scriere.
3. Bibliotecă: Calibre organizează colecția; cărți gratuite din domeniul public (Project Gutenberg, Standard Ebooks), descărcate o dată și ținute local.
4. Totul rulează local în WiHub, fără conexiuni externe în timpul folosirii.

## Test de acceptare
- 3 cărți EPUB și 1 PDF încărcate și afișate corect.
- O căutare reușită după un cuvânt corect și una după un cuvânt scris greșit.

## Raport
La final scrii raportul în `WIHUB-APP-SOFT/raport.md`: ce ai instalat (cu versiuni), ce merge, ce nu merge, și cum se pornește aplicația.
