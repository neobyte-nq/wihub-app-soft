"""Firefox fara ecran prin Marionette (protocol simplu, fara selenium). Profil de test separat."""
import json, socket, subprocess, sys, time, base64, os, tempfile
class FF:
    def __init__(s, profil, w=1280, h=900):
        os.makedirs(profil, exist_ok=True)
        open(os.path.join(profil, 'user.js'), 'w').write('user_pref("marionette.port", 28281);\nuser_pref("browser.shell.checkDefaultBrowser", false);\nuser_pref("datareporting.policy.dataSubmissionEnabled", false);\nuser_pref("toolkit.telemetry.enabled", false);\nuser_pref("app.update.enabled", false);\nuser_pref("browser.startup.homepage_override.mstone", "ignore");\n')
        s.p = subprocess.Popen([os.environ.get('FIREFOX', 'firefox-esr'), '--headless', '--marionette', '--no-remote', '--profile', profil, '--width', str(w), '--height', str(h)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try: s.k = socket.create_connection(('127.0.0.1', 28281)); break
            except OSError: time.sleep(0.5)
        s.f = s.k.makefile('rb'); s._read(); s.id = 0
        s.cmd('WebDriver:NewSession', {'capabilities': {}})
    def _read(s):
        n = b''
        while not n.endswith(b':'): n += s.f.read(1)
        return json.loads(s.f.read(int(n[:-1])))
    def cmd(s, name, params=None):
        s.id += 1; m = json.dumps([0, s.id, name, params or {}]).encode()
        s.k.sendall(str(len(m)).encode() + b':' + m)
        r = s._read()
        if r[2]: raise RuntimeError(name + ': ' + json.dumps(r[2])[:400])
        return r[3]
    def go(s, url): s.cmd('WebDriver:Navigate', {'url': url})
    def js(s, code, args=None): return s.cmd('WebDriver:ExecuteScript', {'script': code, 'args': args or []}).get('value')
    def ajs(s, code): return s.cmd('WebDriver:ExecuteAsyncScript', {'script': code, 'args': [], 'scriptTimeout': 60000}).get('value')
    def shot(s, path):
        d = s.cmd('WebDriver:TakeScreenshot', {'full': True})['value']; open(path, 'wb').write(base64.b64decode(d))
    def size(s, w, h): s.cmd('WebDriver:SetWindowRect', {'width': w, 'height': h})
    def gata(s):
        try: s.cmd('Marionette:Quit')
        except Exception: pass
        s.p.wait(10)
