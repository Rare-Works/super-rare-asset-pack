import http.server, json, sys, threading, urllib.parse, re, time
from pathlib import Path
src, out, port = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]); every=int(sys.argv[4]); here=Path(__file__).parent
files=sorted((p for p in src.glob("*-*.js")), key=lambda p:(int(p.name.split("-")[0]),p.name))
files=[p for p in files if (int(p.name.split("-")[0])-1)//10 % every==0 and not (out/f"{p.stem}.json").exists()]
lock=threading.Lock(); got={}; total=len(files); t0=time.time()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,body=b"",kind="text/plain",**h):
        self.send_response(200); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(body)))
        for k,v in h.items(): self.send_header(k.replace("_","-"),v)
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path in ("/page.html","/frame.html"): return self.send((here/self.path[1:]).read_bytes(),"text/html; charset=utf-8")
        if self.path=="/next":
            with lock: p=files.pop(0) if files else None
            return self.send(p.read_bytes() if p else b"","text/plain; charset=utf-8",**({"x_file":p.stem} if p else {}))
        self.send_error(404)
    def do_POST(self):
        q=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); f=q["file"][0]; i=int(q["i"][0]); a=json.loads(q["about"][0])
        assert re.fullmatch(r"\d+-[a-z0-9]+",f) and 0<=i<10
        body=self.rfile.read(int(self.headers["Content-Length"] or 0))
        if body: (out/f"{f}-{i}.png").write_bytes(body)
        with lock:
            got.setdefault(f,{})[i]=a
            if len(got[f])==10 or "error" in a and a["error"].startswith("batch"):
                (out/f"{f}.json").write_text(json.dumps(got[f])); n=len(list(got)); print(n,total,f,round(time.time()-t0),flush=True)
        self.send()
http.server.ThreadingHTTPServer(("127.0.0.1",port),H).serve_forever()
