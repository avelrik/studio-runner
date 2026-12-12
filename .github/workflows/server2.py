import os, subprocess, http.server, socketserver, urllib.parse, base64
CODE = os.environ.get("ACCESS_CODE", "")
SHOT = r"C:\srv\shot.jpg"

HTML = """<!doctype html><html><head><meta name=viewport content="width=device-width,initial-scale=1">
<title>studio</title><style>body{margin:0;background:#111;color:#eee;font:16px system-ui}
#s{width:100%;display:block}#b{padding:8px;display:flex;gap:6px;flex-wrap:wrap}
input{flex:1;font-size:16px;padding:8px}button{font-size:16px;padding:8px 12px}</style></head><body>
<img id=s src="/shot?k=__K__">
<div id=b><input id=t placeholder="type here"><button onclick="send()">Send</button>
<button onclick="key(13)">Enter</button><button onclick="key(9)">Tab</button>
<button onclick="key(27)">Esc</button></div>
<script>
const K="__K__";
setInterval(()=>{document.getElementById('s').src="/shot?k="+K+"&t="+Date.now();},900);
function send(){const v=document.getElementById('t').value;if(!v)return;
fetch('/type?k='+K,{method:'POST',body:v}).then(()=>document.getElementById('t').value='');}
function key(c){fetch('/key?k='+K+'&c='+c,{method:'POST'});}
document.getElementById('s').addEventListener('click',e=>{
 const i=e.target,r=i.getBoundingClientRect();
 const x=Math.round((e.clientX-r.left)*i.naturalWidth/r.width);
 const y=Math.round((e.clientY-r.top)*i.naturalHeight/r.height);
 fetch('/click?k='+K+'&x='+x+'&y='+y,{method:'POST'});});
</script></body></html>"""

def inp(args):
    subprocess.Popen(["powershell","-NoProfile","-WindowStyle","Hidden","-ExecutionPolicy","Bypass","-File",r"C:\srv\input.ps1"]+args)

def sh(cmd):
    try:
        p = subprocess.run(["cmd","/c",cmd],capture_output=True,text=True,timeout=180)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "ERR " + repr(e)

def ps(cmd):
    try:
        p = subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-Command",cmd],capture_output=True,text=True,timeout=300)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "ERR " + repr(e)

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def ok(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return bool(CODE) and q.get("k", [""])[0] == CODE
    def txt(self, s, code=200):
        b = s.encode("utf-8", "replace")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if not self.ok(): self.txt("no", 403); return
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); p = u.path
        if p == "/":
            b = HTML.replace("__K__", CODE).encode()
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b)
        elif p == "/shot":
            try: d = open(SHOT, "rb").read()
            except Exception: d = b""
            self.send_response(200); self.send_header("Content-Type", "image/jpeg"); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(d)
        elif p == "/sh": self.txt(sh(q.get("cmd", [""])[0]))
        elif p == "/ps": self.txt(ps(q.get("cmd", [""])[0]))
        elif p == "/down":
            path = q.get("path", [""])[0]
            try:
                d = open(path, "rb").read()
                self.send_response(200); self.send_header("Content-Type", "application/octet-stream"); self.end_headers(); self.wfile.write(d)
            except Exception as e: self.txt("ERR " + repr(e), 404)
        else: self.txt("404", 404)
    def do_POST(self):
        if not self.ok(): self.txt("no", 403); return
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        b = body.decode("utf-8", "replace")
        p = u.path
        if p == "/click": inp(["click", q.get("x", ["0"])[0], q.get("y", ["0"])[0]])
        elif p == "/type" and b: inp(["type", b])
        elif p == "/key": inp(["key", q.get("c", ["13"])[0]])
        elif p == "/chord": inp(["chord", q.get("mods", ["ctrl"])[0], q.get("c", ["13"])[0]])
        elif p == "/paste" and b: inp(["paste", b])
        elif p == "/sh": self.txt(sh(b)); return
        elif p == "/ps": self.txt(ps(b)); return
        elif p == "/up":
            path = q.get("path", [""])[0]
            try:
                open(path, "wb").write(body); self.txt("ok " + str(len(body))); return
            except Exception as e: self.txt("ERR " + repr(e), 500); return
        self.txt("ok")

class S(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

S(("127.0.0.1", 8080), H).serve_forever()
