#!/bin/bash
# Testul de acceptare în fereastra aplicației Tauri: pornește, verifică 3 EPUB + 1 PDF și căutările, se închide singură.
cd "$(dirname "$0")"; mkdir -p teste
REZ="$PWD/teste/rezultat-tauri.json"; mv -f "$REZ" "$REZ.vechi" 2>/dev/null
WIHUB_AUTOTEST="$REZ" timeout 420 ./porneste.sh 2> teste/app-stderr.log; echo "aplicatia a iesit cu codul $?"
[ -f "$REZ" ] || { echo "STOP: aplicația nu a scris rezultatul"; exit 1; }
python3 -c "
import json,sys; d=json.load(open('$REZ'))
for k,v in d.items(): print(('OK   ' if v['ok'] else 'GREȘ ')+k, json.dumps({x:y for x,y in v.items() if x!='ok'}, ensure_ascii=False)[:160])
print('TOTAL:', sum(v['ok'] for v in d.values()), '/', len(d)); sys.exit(0 if all(v['ok'] for v in d.values()) else 1)"
