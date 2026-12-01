#!/usr/bin/env python3
"""Server de TEST (doar pe stup, doar 127.0.0.1): servește app/ui și /api/cauta -> Meilisearch local.
Face în browser ce face comanda Rust „cauta” în Tauri, ca paginile să poată fi testate fără Tauri.
  python3 unelte/server_test.py [port]     (implicit 8791)
"""
import http.server, json, os, signal, subprocess, sys, time, urllib.parse, urllib.request

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(WS, "app", "ui")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
MPORT = int(os.environ.get("WIHUB_MEILI_PORT", "7781"))
CHEIE = open(os.path.join(WS, "date", "meili.cheie")).read().strip()
CERERE = {"limit": 20, "attributesToHighlight": ["text"], "attributesToCrop": ["text"], "cropLength": 40,
          "highlightPreTag": "<em>", "highlightPostTag": "</em>"}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=UI, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path != "/api/cauta":
            return super().do_GET()
        q = urllib.parse.parse_qs(u.query).get("q", [""])[0][:200]
        r = urllib.request.Request(f"http://127.0.0.1:{MPORT}/indexes/pasaje/search",
                                   data=json.dumps({"q": q, **CERERE}).encode(),
                                   headers={"Authorization": f"Bearer {CHEIE}", "Content-Type": "application/json"})
        corp = urllib.request.urlopen(r, timeout=10).read()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(corp)


    def do_POST(self):
        if self.path != "/api/voce":
            return self.send_error(404)
        cerere = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        text = str(cerere.get("text", ""))[:2000].replace("\n", " ")
        nume = {"fr": "fr_FR-siwis-medium", "ro": "ro_RO-mihai-medium"}.get(cerere.get("limba"), "en_US-ljspeech-medium")
        d = os.path.join(WS, "terti", "piper")
        pcm = subprocess.run([os.path.join(d, "x86_64", "piper", "piper"), "--model", os.path.join(d, "voci", nume + ".onnx"),
                              "--output_raw", "--quiet"], input=text.encode(), capture_output=True,
                             env={**os.environ, "LD_LIBRARY_PATH": os.path.join(d, "x86_64", "piper")}).stdout
        rata = json.load(open(os.path.join(d, "voci", nume + ".onnx.json")))["audio"]["sample_rate"]
        import struct
        wav = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rata, rata * 2, 2, 16) \
            + b"data" + struct.pack("<I", len(pcm)) + pcm
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(wav)))
        self.end_headers()
        self.wfile.write(wav)


H.extensions_map.update({".mjs": "text/javascript", ".js": "text/javascript", ".epub": "application/epub+zip"})

if __name__ == "__main__":
    m = subprocess.Popen([os.path.join(WS, "terti", "meilisearch", "meilisearch-linux-amd64"),
                          "--db-path", os.path.join(WS, "date", "meili"), "--http-addr", f"127.0.0.1:{MPORT}",
                          "--master-key", CHEIE, "--no-analytics", "--env", "production"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))   # la kill: oprim și Meilisearch (finally)
    time.sleep(2)
    try:
        http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
    finally:
        m.terminate()
