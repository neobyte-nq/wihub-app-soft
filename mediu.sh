# Mediul de lucru WiHub App/Soft: totul rămâne în acest folder (nimic în ~/.cargo, ~/.config, ~/.npm ...).
# Folosire: source mediu.sh
export WS="/media/stup/NEOBYTE_INDEX/NEOBYTE/FABRICA/WIHUB-APP-SOFT"
export RUSTUP_HOME="$WS/terti/rust/rustup" CARGO_HOME="$WS/terti/rust/cargo"
export PATH="$CARGO_HOME/bin:$WS/terti/calibre/calibre-9.19.0:$PATH"
export CALIBRE_CONFIG_DIRECTORY="$WS/stare/calibre-config" CALIBRE_CACHE_DIRECTORY="$WS/stare/calibre-cache"
export QT_QPA_PLATFORM=offscreen
export npm_config_cache="$WS/terti/npm-cache" npm_config_update_notifier=false npm_config_fund=false npm_config_audit=false
export MEILI_NO_ANALYTICS=true
mkdir -p "$CALIBRE_CONFIG_DIRECTORY" "$CALIBRE_CACHE_DIRECTORY"
