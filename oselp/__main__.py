import argparse
import json
import os
import time
from pathlib import Path
from .core import Store,Ollama,process,snapshot
from .models import DEFAULT_MODEL, TEXT_MODELS


def main():
    p=argparse.ArgumentParser(description='Silent local PATH workshop agents')
    p.add_argument('--db',default='data/workshop.sqlite3')
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('demo'); a.add_argument('--eight-tables',action='store_true',help='Load the director overview fixture'); a.add_argument('--reset',action='store_true',help='Use a new empty DB instead; never deletes data')
    a=sub.add_parser('ingest'); a.add_argument('file')
    a=sub.add_parser('worker'); a.add_argument('--model',default=DEFAULT_MODEL,choices=list(TEXT_MODELS)); a.add_argument('--once',action='store_true'); a.add_argument('--interval',type=int,default=15); a.add_argument('--review',action='store_true'); a.add_argument('--table',help='Analyze only this table; coordinator may omit')
    a=sub.add_parser('serve'); a.add_argument('--host',default='127.0.0.1'); a.add_argument('--port',type=int,default=8765); a.add_argument('--roster',help='JSON session and expected table/topic assignments')
    a=sub.add_parser('sync'); a.add_argument('--peer',action='append',required=True); a.add_argument('--once',action='store_true'); a.add_argument('--interval',type=int,default=20)
    a=sub.add_parser('export'); a.add_argument('--out',default='exports/snapshot.json')
    for cmd in ('transcribe','record','sticky','sticky-watch'):
        a=sub.add_parser(cmd)
        a.add_argument('--session',required=True); a.add_argument('--table',required=True)
        a.add_argument('--topic',required=True,choices=['OPEX','Workforce','PPP']); a.add_argument('--round',required=True)
        a.add_argument('--question',default='Themes pending')
        if cmd in ('sticky','sticky-watch'):
            a.add_argument('image'); a.add_argument('--cli',default='tesseract')
            if cmd=='sticky': a.add_argument('--note-id',required=True)
            else: a.add_argument('--once',action='store_true')
        else:
            a.add_argument('--cli',default='whisper-cli'); a.add_argument('--model',required=True); a.add_argument('--speaker',default='unknown')
            if cmd=='transcribe': a.add_argument('wav'); a.add_argument('--offset',type=float,default=0); a.add_argument('--turns',help='JSON produced by diarize on this full recording')
            else: a.add_argument('--directory',default='data/audio'); a.add_argument('--device'); a.add_argument('--seconds',type=int,default=30)
    a=sub.add_parser('watch'); a.add_argument('directory'); a.add_argument('--cli',default='whisper-cli'); a.add_argument('--model',required=True)
    a=sub.add_parser('diarize'); a.add_argument('wav'); a.add_argument('--segmentation',required=True); a.add_argument('--embedding',required=True); a.add_argument('--out',required=True); a.add_argument('--speakers',type=int,default=-1)
    args=p.parse_args(); store=Store(args.db)
    if args.cmd=='demo':
        if args.reset: p.error('Choose a fresh --db path for a clean demo')
        fixture=Path(__file__).resolve().parent.parent/('examples/demo-eight-tables.json' if args.eight_tables else 'examples/demo.json')
        for row in json.loads(fixture.read_text()):
            store.ingest(row['event']); store.save_analysis(row['event'],row['analysis'],'fixture','scripted demonstration',0)
        print('Loaded scripted demo, not model output. Run serve to view.')
    elif args.cmd=='ingest':
        for line in Path(args.file).read_text(encoding='utf-8').splitlines():
            if line.strip(): store.ingest(json.loads(line))
    elif args.cmd=='worker':
        while True:
            model=Ollama(args.model)
            count=len(process(store,model,table=args.table))
            if args.review:
                from .synthesis import review
                review(store,model)
            print(json.dumps({'processed':count,'pending':len(store.pending())}),flush=True)
            if args.once: break
            time.sleep(max(1,args.interval))
    elif args.cmd=='serve':
        from .server import serve
        roster=None
        if args.roster:
            from .analytics import load_roster
            roster=load_roster(json.loads(Path(args.roster).read_text(encoding='utf-8')))
        serve(store,args.host,args.port,os.environ.get('OSELP_TOKEN'),roster)
    elif args.cmd=='sync':
        from .sync import exchange
        while True:
            for peer in args.peer:
                try: exchange(store,peer,os.environ.get('OSELP_TOKEN',''))
                except Exception as exc: store.status('sync:'+peer,{'ok':False,'error':str(exc)})
            if args.once: break
            time.sleep(max(1,args.interval))
    elif args.cmd=='export':
        out=Path(args.out); out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(snapshot(store),indent=2),encoding='utf-8'); print(out)
    elif args.cmd=='diarize':
        from .diarization import diarize
        diarize(args.wav,args.segmentation,args.embedding,args.out,args.speakers)
    elif args.cmd=='watch':
        from .capture import watch
        watch(store,args.directory,args.cli,args.model)
    else:
        from .capture import transcribe,record,sticky
        meta={k:getattr(args,k) for k in ('session','table','topic','round','question')}
        if args.cmd=='transcribe':
            turns=json.loads(Path(args.turns).read_text())['turns'] if args.turns else None
            transcribe(store,args.wav,args.cli,args.model,meta,args.speaker,args.offset,turns)
        elif args.cmd=='record': record(store,args.directory,args.cli,args.model,meta,args.device,args.seconds,args.speaker)
        elif args.cmd=='sticky-watch':
            from .stickies import watch_stickies
            watch_stickies(store,args.image,args.cli,meta,once=args.once)
        else: sticky(store,args.image,args.cli,meta,args.note_id)

if __name__=='__main__': main()
