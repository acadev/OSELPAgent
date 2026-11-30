"""Read-only projection dashboard and token-protected LAN event relay."""
import hmac
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .core import snapshot

STATIC=Path(__file__).resolve().parent.parent/'static'

def serve(store,host='127.0.0.1',port=8765,token=None):
    if host not in ('127.0.0.1','localhost') and not token:
        raise ValueError('LAN serving requires OSELP_TOKEN')
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,body,kind='application/json'):
            self.send_response(status); self.send_header('Content-Type',kind)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(body)
        def authorized(self):
            return not token or hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+token)
        def do_GET(self):
            if self.path in ('/','/app.js','/style.css'):
                name={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[self.path]
                kind={'html':'text/html','js':'text/javascript','css':'text/css'}[name.split('.')[-1]]
                return self.send(200,(STATIC/name).read_bytes(),kind+'; charset=utf-8')
            if not self.authorized(): return self.send(401,b'{"error":"Token required"}')
            if self.path=='/api/snapshot': return self.send(200,json.dumps(snapshot(store)).encode())
            if self.path=='/api/analyses': return self.send(200,json.dumps(list(store.analyses().values())).encode())
            if self.path=='/api/events': return self.send(200,json.dumps(store.events()).encode())
            self.send(404,b'{}')
        def do_POST(self):
            if not self.authorized(): return self.send(401,b'{}')
            if self.path not in ('/api/events','/api/analyses'): return self.send(404,b'{}')
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.send(415,b'{}')
            origin=self.headers.get('Origin')
            if origin and origin!='http://'+self.headers.get('Host',''): return self.send(403,b'{}')
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=1024*1024: raise ValueError('Invalid body size')
                events=json.loads(self.rfile.read(length))
                if not isinstance(events,list) or len(events)>100: raise ValueError('Expected at most 100 events')
                ids=[store.ingest(e) for e in events] if self.path=='/api/events' else [store.import_analysis(e) for e in events]
                self.send(200,json.dumps({'accepted':ids}).encode())
            except (ValueError,TypeError,KeyError) as e:
                self.send(400,json.dumps({'error':str(e)}).encode())
        def log_message(self,*args): pass
    print(f'Dashboard: http://{host}:{port} (Ctrl+C to stop)',flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
