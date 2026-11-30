"""Idempotent pull/push via a coordinator or named peers. SQLite is never shared."""
import json
import urllib.request

def exchange(store,url,token):
    if not token: raise ValueError('Peer token required')
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
    # Pull before push; retries are safe because event IDs are immutable.
    with urllib.request.urlopen(urllib.request.Request(url.rstrip('/')+'/api/events',headers=headers),timeout=10) as r:
        incoming=json.load(r)
    for e in incoming: store.ingest(e)
    events=store.events()
    for n in range(0,len(events),100):
        req=urllib.request.Request(url.rstrip('/')+'/api/events',data=json.dumps(events[n:n+100]).encode(),headers=headers)
        with urllib.request.urlopen(req,timeout=10) as r: json.load(r)
    # Share evidence-linked table digests as well as original observations.
    with urllib.request.urlopen(urllib.request.Request(url.rstrip('/')+'/api/analyses',headers=headers),timeout=10) as r:
        for a in json.load(r): store.import_analysis(a)
    analyses=list(store.analyses().values())
    for n in range(0,len(analyses),100):
        req=urllib.request.Request(url.rstrip('/')+'/api/analyses',data=json.dumps(analyses[n:n+100]).encode(),headers=headers)
        with urllib.request.urlopen(req,timeout=10) as r: json.load(r)
    store.status('sync:'+url,{'ok':True,'received':len(incoming),'sent':len(events)})
