"""Real HTTP relay, authentication, idempotency and outage recovery. No models."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from oselp.core import Store
from oselp.sync import exchange

with tempfile.TemporaryDirectory() as tmp:
    a=Store(Path(tmp)/'a.db'); b=Store(Path(tmp)/'b.db')
    rows=json.loads(Path('examples/demo.json').read_text())
    a.ingest(rows[0]['event']); a.save_analysis(rows[0]['event'],rows[0]['analysis'],'fixture','fixture',0); b.ingest(rows[2]['event'])
    env={**os.environ,'OSELP_TOKEN':'test-only-token'}
    server=subprocess.Popen([sys.executable,'-m','oselp','--db',b.path,'serve','--port','18765'],env=env,stdout=subprocess.DEVNULL)
    try:
        url='http://127.0.0.1:18765'
        for _ in range(50):
            try:
                urllib.request.urlopen(url,timeout=.5).close(); break
            except (OSError,urllib.error.URLError):time.sleep(.1)
        else: raise RuntimeError('Server did not start')
        try: exchange(a,url,'wrong-token');raise AssertionError('Bad token accepted')
        except urllib.error.HTTPError as e:assert e.code==401
        exchange(a,url,'test-only-token');exchange(a,url,'test-only-token')
        assert len(a.events())==len(b.events())==2
        assert len(a.analyses())==len(b.analyses())==1
        assert len(a.events())==len(Store(a.path).events())
        req=urllib.request.Request(url+'/api/events',data=b'[]',headers={'Content-Type':'text/plain','Authorization':'Bearer test-only-token'})
        try:urllib.request.urlopen(req);raise AssertionError('Unsafe content type accepted')
        except urllib.error.HTTPError as e:assert e.code==415
        req=urllib.request.Request(url+'/api/events',data=b'[]',headers={'Content-Type':'application/json','Origin':'https://evil.example','Authorization':'Bearer test-only-token'})
        try:urllib.request.urlopen(req);raise AssertionError('Foreign origin accepted')
        except urllib.error.HTTPError as e:assert e.code==403
        js=urllib.request.urlopen(url+'/app.js').read();assert b'innerHTML' not in js
        # A new observation survives a disconnected relay and reaches the peer on retry.
        server.terminate();server.wait(timeout=5);a.ingest(rows[3]['event'])
        try:exchange(a,url,'test-only-token');raise AssertionError('Expected connection failure')
        except urllib.error.URLError:pass
        assert len(a.events())==3
        server=subprocess.Popen([sys.executable,'-m','oselp','--db',b.path,'serve','--port','18765'],env=env,stdout=subprocess.DEVNULL)
        for _ in range(50):
            try:exchange(a,url,'test-only-token');break
            except urllib.error.URLError:time.sleep(.1)
        assert len(b.events())==3
        print('PASS: HTTP authentication, bidirectional delivery, duplicates, restart, outage recovery, content type, origin, safe DOM rendering')
    finally:
        server.terminate();server.wait(timeout=5)
