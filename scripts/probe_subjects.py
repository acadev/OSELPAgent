"""Real local-model check on subjects absent from the original workshop vocabulary."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from oselp.core import Ollama, validate
from oselp.models import DEFAULT_MODEL

SAMPLES = [
 ('T01','Neutron scattering measurements need better detector calibration before we compare the samples.'),
 ('T01','Cryogenic refrigeration is now our concern; the helium compressor has failed twice this week.'),
 ('T02','Battery recycling requires a reliable way to separate lithium from contaminated electrode material.'),
 ('T03','Flood forecasting needs local rainfall observations rather than relying only on regional averages.'),
 ('T04','Quantum error correction needs more stable logical qubits before the demonstration can scale.'),
 ('T05','Antibiotic resistance surveillance needs consistent sampling across hospitals and wastewater sites.'),
 ('T06','Satellite debris tracking should share orbital measurements while retaining measurement uncertainty.'),
 ('T07','Soil carbon monitoring requires repeat field measurements before claiming that storage is permanent.'),
 ('T08','Neutron scattering can help us inspect battery recycling materials without destroying the samples.'),
]

def main():
 p=argparse.ArgumentParser();p.add_argument('--model',default=DEFAULT_MODEL);p.add_argument('--out',default='exports/automatic-subject-probe.json');args=p.parse_args()
 model=Ollama(args.model);results=[]
 for n,(table,text) in enumerate(SAMPLES):
  event={'id':f'open-subject-{n:02}','session':'OPEN-SUBJECT-TEST','table':table,'round':'1','speaker':'unknown','text':text,'source':'audio','start':n*30,'end':n*30+20}
  started=time.monotonic();error=None;ideas=[]
  try: ideas=validate(model.extract(event),event)
  except Exception as exc:error=str(exc)
  row={'event':event,'ideas':ideas,'seconds':round(time.monotonic()-started,3),'error':error}
  results.append(row)
  print(table,round(row['seconds'],2),'ERROR '+error if error else [i.get('subject') for i in ideas],flush=True)
 report={'model':args.model,'synthetic':True,'environment':'Development Mac; no microphone/Windows performance qualification',
         'observations':len(results),'valid':sum(r['error'] is None for r in results),
         'observations_with_subject':sum(any(i.get('subject') not in (None,'Unassigned') for i in r['ideas']) for r in results),
         'median_seconds':statistics.median(r['seconds'] for r in results),'results':results}
 out=Path(args.out);out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps({k:v for k,v in report.items() if k!='results'}))

if __name__=='__main__': main()
