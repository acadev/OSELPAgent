"""Silent folder ingestion: one note photograph per file, stable printed note IDs."""
import time
from pathlib import Path
from .capture import sticky


def watch_stickies(store,directory,cli,meta,interval=5,once=False):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    while True:
        known={e.get('note_id') for e in store.events() if e['source']=='sticky' and all(e[k]==meta[k] for k in ('session','table','round'))}
        for path in sorted(directory.iterdir()):
            if path.suffix.lower() not in ('.jpg','.jpeg','.png','.tif','.tiff') or path.stem in known: continue
            if time.time()-path.stat().st_mtime<3: continue # wait for a copy to settle
            try:
                sticky(store,path,cli,meta,path.stem)
                store.status('sticky:'+path.stem,{'ok':True})
            except Exception as exc: store.status('sticky:'+path.stem,{'ok':False,'error':str(exc)})
        if once:return
        time.sleep(max(1,interval))
