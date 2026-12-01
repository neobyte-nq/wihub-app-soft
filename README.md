# WiHub App/Soft — Neobyte

Application WiHub multi-plateforme (Tauri), construite uniquement avec des logiciels open-source.
Tout fonctionne en local, sans serveur externe et sans IA.

**Premier module : la Bibliothèque (lecteur e-book)**
- EPUB avec foliate-js, PDF avec pdf.js
- Recherche locale Meilisearch, tolérante aux fautes de frappe (« Phileaz » trouve « Phileas »)
- Collection organisée avec Calibre ; livres du domaine public (Standard Ebooks)
- Un clic sur un résultat ouvre le livre exactement au passage trouvé

## Captures

| Bibliothèque | Lecture EPUB |
|---|---|
| ![Bibliothèque](docs/captures/biblioteca.jpg) | ![EPUB](docs/captures/epub.jpg) |
| **Lecture PDF** | **Recherche avec faute de frappe** |
| ![PDF](docs/captures/pdf.jpg) | ![Recherche](docs/captures/cautare.jpg) |

## Prochains modules prévus
Cloud privé avec code QR (photos du téléphone), radio Bluetooth, calendrier avec événements audio, impression (CUPS/IPP).

## Démarrer (Linux)
- `bash construieste-app.sh` — construire l'application
- `bash porneste.sh` — la lancer
- `bash testeaza-app.sh` — test d'acceptation (9/9)

Détails complets (en roumain) : [`raport.md`](raport.md) · Fiche de travail : [`FISA-CONGI.md`](FISA-CONGI.md)

| Composant | Licence |
|---|---|
| foliate-js | MIT |
| pdf.js | Apache-2.0 |
| Meilisearch | MIT |
| Calibre | GPL-3.0 |
| Tauri | MIT / Apache-2.0 |

## Contribuer
Problème ou idée : ouvrez une *issue* (modèles « Problème » et « Idée »).

---
© Neobyte Construction FR, Toulouse · https://www.neobyte.fr
