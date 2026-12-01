#!/bin/bash
# Pornește WiHub · Bibliothèque. Tot ce scrie aplicația (WebKit, setări) rămâne în stare/, nu în ~.
cd "$(dirname "$0")"; source ./mediu.sh
export XDG_DATA_HOME="$WS/stare/xdg-data" XDG_CACHE_HOME="$WS/stare/xdg-cache" XDG_CONFIG_HOME="$WS/stare/xdg-config"
mkdir -p "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME"
export WIHUB_SOFT_DIR="$WS"
exec "$WS/app/src-tauri/target/release/wihub-biblioteca" "$@"
