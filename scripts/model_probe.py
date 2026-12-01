"""Repeatable real-model benchmark against synthetic workshop observations."""
import argparse
import json
import statistics
import time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from oselp.core import Store,Ollama,validate
from oselp.models import DEFAULT_MODEL, TEXT_MODELS
p=argparse.ArgumentParser();p.add_argument('--model',default=DEFAULT_MODEL,choices=list(TEXT_MODELS));p.add_argument('--out',default='exports/model-benchmark.json');args=p.parse_args()
rows=json.loads(Path('examples/demo.json').read_text()); model=Ollama(args.model); results=[]
for row in rows:
    start=time.monotonic(); result={};error=None
    try:
        result=model.extract(row['event']);validate(result,row['event'])
    except Exception as exc:error=str(exc)
    gold=row['analysis']['ideas'][0];ideas=result.get('ideas',[])
    results.append({'event':row['event'],'expected':gold,'actual':result,'error':error,
                    'seconds':round(time.monotonic()-start,3),
                    'expected_path_found':any(i.get('path')==gold['path'] for i in ideas),
                    'expected_stance_found':any(i.get('stance')==gold['stance'] for i in ideas),
                    'informative_summary':bool(ideas) and all(len(i.get('summary','').split())>=5 for i in ideas)})
    print(row['event']['id'],results[-1]['seconds'],error or 'valid',flush=True)
report={'model':args.model,'environment':'Development Mac; not a Dell/Windows performance measurement',
        'synthetic':True,'count':len(results),'valid':sum(r['error'] is None for r in results),
        'path_match':sum(r['expected_path_found'] for r in results),'stance_match':sum(r['expected_stance_found'] for r in results),
        'informative_summary':sum(r['informative_summary'] for r in results),
        'median_seconds':statistics.median(r['seconds'] for r in results),'results':results}
out=Path(args.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='results'}))
