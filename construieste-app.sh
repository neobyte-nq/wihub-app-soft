#!/bin/bash
# Construiește aplicația Tauri (Linux). Cere pachetele din sudo-aurel/pachete-tauri.sh (o singură dată).
# Pași: catalog + index din biblioteca Calibre, apoi programul. Rezultat: app/src-tauri/target/release/wihub-biblioteca
set -e
cd "$(dirname "$0")"; source ./mediu.sh
python3 unelte/construieste.py
cd app && npx tauri build --no-bundle
ls -la src-tauri/target/release/wihub-biblioteca
