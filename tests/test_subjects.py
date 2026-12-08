import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from oselp.core import Store, Ollama, validate, snapshot
from oselp.subjects import grounded, keywords
from oselp.analytics import Catalog, load_roster
from oselp.table import build_plan, preflight

class SubjectTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name)/'db')
 def tearDown(self):self.tmp.cleanup()
 def event(self,eid='first',table='T01',text='Neutron scattering requires precise detector calibration.'):
  return dict(id=eid,session='open',table=table,round='1',speaker='unknown',text=text,source='audio',start=0,end=20)
 def idea(self,e,subject='neutron scattering'):
  return {'summary':e['text'],'quote':e['text'],'subject':subject,'path':'Unresolved','stance':'proposal','concepts':[subject,'detector calibration']}
 def test_capture_metadata_without_topic_or_question(self):
  self.store.ingest(self.event());saved=self.store.events()[0]
  self.assertEqual(saved['topic'],'Unassigned');self.assertEqual(saved['question'],'')
 def test_new_subjects_not_forced_into_old_topics(self):
  e=self.event();self.store.ingest(e);self.store.save_analysis(e,{'ideas':[self.idea(e)]},'fixture','fixture',0)
  state=snapshot(self.store);self.assertEqual(state['cards'][0]['topic'],'neutron scattering')
  self.assertEqual(self.store.events()[0]['topic'],'Unassigned')
  data=Catalog(state,load_roster({'session':'open','tables':[{'table':'T01'},{'table':'T02'}]}),1).query({})
  self.assertIn('neutron scattering',data['options']['topics']);self.assertNotIn('OPEX',data['options']['topics'])
  self.assertEqual(next(t for t in data['themes'] if t['label']=='neutron scattering')['table_count'],1)
 def test_local_single_observation_themes_before_model(self):
  self.store.ingest(self.event())
  data=Catalog(snapshot(self.store),None,1).query({})
  self.assertTrue(any('neutron scattering' in t['label'] for t in data['themes']))
  self.assertEqual(data['coverage']['pending'],1)
 def test_subject_changes_within_same_table(self):
  for e,subject in [(self.event(),'neutron scattering'),(self.event('later',text='Cryogenic refrigeration needs helium compressor repairs.'),'cryogenic refrigeration')]:
   self.store.ingest(e);self.store.save_analysis(e,{'ideas':[self.idea(e,subject)]},'fixture','fixture',0)
  state=snapshot(self.store)
  self.assertEqual({s['subject'] for s in state['subject_summaries']},{'neutron scattering','cryogenic refrigeration'})
  data=Catalog(state,None,1).query({'topic':['cryogenic refrigeration'],'view':['cards']})
  self.assertEqual(len(data['cards']),1);self.assertEqual(data['cards'][0]['event_id'],'later')
 def test_multiple_subjects_per_observation_filter_independently(self):
  e=self.event(text='Neutron scattering and battery recycling require careful measurements.')
  self.store.ingest(e)
  self.store.save_analysis(e,{'ideas':[self.idea(e,'neutron scattering'),self.idea(e,'battery recycling')]},'fixture','fixture',0)
  data=Catalog(snapshot(self.store),None,1).query({'topic':['battery recycling'],'view':['cards']})
  self.assertEqual(len(data['cards']),1);self.assertEqual(data['cards'][0]['subject'],'battery recycling')
  self.assertEqual(len(data['events']),0) # raw evidence is fetched through source/theme drilldown
 def test_hallucinated_subject_does_not_become_label(self):
  e=self.event();i=self.idea(e,'international personnel policy')
  i['concepts']=['also absent']
  clean=validate({'ideas':[i]},e)[0]
  self.assertEqual(clean['subject'],'Unassigned');self.assertEqual(clean['concepts'],[])
 def test_source_word_boundaries_and_unicode(self):
  self.assertEqual(grounded('rain','We discuss rainfall.'),'')
  self.assertEqual(grounded('NEUTRON  SCATTERING','Neutron scattering works.'),'neutron scattering')
  self.assertEqual(keywords(['soil carbon','workforce'],'Soil carbon requires measurement.'),['soil carbon'])
 def test_peer_digests_keep_discovered_subjects_without_raw_relabel(self):
  e=self.event();self.store.ingest(e)
  a={'event_id':e['id'],'ideas':[self.idea(e)],'mode':'ollama','model':'granite3.3:2b'}
  self.store.import_analysis(a);self.store.import_analysis(a)
  self.assertEqual(len(self.store.analyses()),1)
  self.assertEqual(snapshot(self.store)['cards'][0]['subject'],'neutron scattering')
  self.assertEqual(self.store.events()[0]['topic'],'Unassigned')
 def test_roster_needs_no_subject_assignments(self):
  r=load_roster({'session':'open','tables':[{'table':f'T{i:02}'} for i in range(1,9)]})
  self.store.ingest(self.event())
  data=Catalog(snapshot(self.store),r,1).query({})
  self.assertEqual(data['coverage']['total'],8);self.assertIn('T08',data['coverage']['missing'])
 def test_legacy_explicit_labels_remain_readable(self):
  e={**self.event(),'topic':'A custom historical category','question':'Old reference question'}
  self.store.ingest(e);idea=self.idea(e);idea.pop('subject')
  self.store.save_analysis(e,{'ideas':[idea]},'fixture','fixture',0)
  self.assertEqual(snapshot(self.store)['cards'][0]['topic'],'A custom historical category')
 def test_model_input_excludes_configured_topic_and_question(self):
  e={**self.event(),'topic':'DO_NOT_FEED_TOPIC','question':'DO_NOT_FEED_QUESTION'};captured={}
  class Response:
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self):return b'{"message":{"content":"{\\"ideas\\":[]}"}}'
  def fake(req,timeout):captured.update(json.loads(req.data));return Response()
  with patch('urllib.request.urlopen',fake):Ollama().extract(e)
  body=json.dumps(captured)
  self.assertNotIn('DO_NOT_FEED',body)
  self.assertIn('subject',captured['format']['properties']['ideas']['items']['required'])

class LauncherTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.cli=Path(self.tmp.name)/'whisper-cli';self.cli.write_text('test')
  self.speech=Path(self.tmp.name)/'model.bin';self.speech.write_text('test')
  self.args=SimpleNamespace(table='T01',session='open',model='granite3.3:2b',controller='http://localhost:8765',
    whisper_cli=str(self.cli),whisper_model=str(self.speech),db=None,seconds=30,device=None,dashboard=False,port=8767)
 def tearDown(self):self.tmp.cleanup()
 def test_launcher_command_plan_has_no_topic_question_or_agenda(self):
  plan=build_plan(self.args)
  self.assertEqual(set(plan['commands']),{'capture','summaries','sync'})
  for command in plan['commands'].values():
   self.assertNotIn('--topic',command);self.assertNotIn('--question',command)
  self.assertIn('table-T01.sqlite3',plan['database']);self.assertIn('--table',plan['commands']['summaries'])
 def test_standalone_and_explicit_paths(self):
  self.args.controller=None;self.args.dashboard=True
  plan=build_plan(self.args)
  self.assertNotIn('sync',plan['commands']);self.assertIn('dashboard',plan['commands'])
  self.assertIn(str(self.speech.resolve()),plan['commands']['capture'])
 def test_missing_speech_model_reports_preflight_error(self):
  self.args.whisper_model=str(Path(self.tmp.name)/'missing')
  with self.assertRaisesRegex(ValueError,'Whisper model not found'):build_plan(self.args)
 def test_credentials_not_in_commands(self):
  with patch.dict('os.environ',{'OSELP_TOKEN':'secret-not-in-plan'}):
   self.assertNotIn('secret-not-in-plan',json.dumps(build_plan(self.args)))
 def test_invalid_identity_or_controller_is_rejected(self):
  self.args.table='../bad'
  with self.assertRaises(ValueError):build_plan(self.args)
  self.args.table='T01';self.args.controller='http://user:password@localhost:8765'
  with self.assertRaises(ValueError):build_plan(self.args)
 def test_dry_run_launches_no_process_and_creates_no_database(self):
  target=Path(self.tmp.name)/'not-created.sqlite3'
  result=subprocess.run([sys.executable,'-m','oselp','--db',str(target),'table','--table','T01',
   '--whisper-cli',str(self.cli),'--whisper-model',str(self.speech),'--dry-run'],capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr);self.assertFalse(target.exists())
  self.assertEqual(json.loads(result.stdout)['table'],'T01')
 def test_preflight_missing_token_fails_before_opening_microphone(self):
  with patch('oselp.table.importlib.util.find_spec',return_value=object()), patch.dict('os.environ',{},clear=True):
   with self.assertRaisesRegex(ValueError,'Set OSELP_TOKEN'):preflight(build_plan(self.args),self.args.model)
 def test_supervisor_cleans_up_children_if_capture_exits(self):
  from oselp.table import run
  from unittest.mock import MagicMock
  capture=MagicMock();capture.stdout=[];capture.poll.return_value=1;capture.returncode=1
  worker=MagicMock();worker.stdout=[];worker.poll.return_value=None
  sync=MagicMock();sync.stdout=[];sync.poll.return_value=None
  with patch('oselp.table.preflight'), patch('oselp.table.subprocess.Popen',side_effect=[capture,worker,sync]), patch('oselp.table.stop_child') as stop, patch('builtins.print'):
   plan=build_plan(self.args);plan['database']=str(Path(self.tmp.name)/'run.sqlite3')
   with self.assertRaisesRegex(RuntimeError,'capture process exited'):run(plan,self.args.model)
   self.assertEqual(stop.call_count,3)
   self.assertIs(stop.call_args_list[0].args[0],capture)

class RecorderShutdownTests(unittest.TestCase):
 def test_partial_chunk_gets_recovery_sidecar(self):
  import types,wave
  from oselp.capture import record
  class Input:
   def __init__(self,**kwargs):self.n=0
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self,n):
    self.n+=1
    if self.n>1:raise KeyboardInterrupt
    return b'\x00'*3200,False
  with tempfile.TemporaryDirectory() as tmp:
   store=Store(Path(tmp)/'db');audio=Path(tmp)/'audio'
   with patch.dict('sys.modules',{'sounddevice':types.SimpleNamespace(RawInputStream=Input)}), patch('oselp.capture.transcribe'), patch('builtins.print'):
    record(store,audio,'test-cli','test-model',{'session':'open','table':'T01'},seconds=5)
   sidecars=list(audio.glob('*.meta.json'));self.assertEqual(len(sidecars),1)
   self.assertEqual(json.loads(sidecars[0].read_text())['frames'],1600)
   wav=next(audio.glob('*.wav'))
   with wave.open(str(wav),'rb') as w:self.assertEqual(w.getnframes(),1600)

class SubjectScaleTests(unittest.TestCase):
 def test_comparison_columns_are_bounded_for_many_discovered_subjects(self):
  with tempfile.TemporaryDirectory() as tmp:
   store=Store(Path(tmp)/'db')
   for i in range(24):
    subject=f'sensor array number {i}'
    e=dict(id=str(i),session='scale',table='T01',round='1',speaker='unknown',source='audio',text=subject+' requires a different calibration procedure.',start=i,end=i+1)
    store.ingest(e)
    store.save_analysis(e,{'ideas':[{'subject':subject,'summary':e['text'],'quote':e['text'],'concepts':[subject],'path':'Unresolved','stance':'proposal'}]},'fixture','fixture',0)
   data=Catalog(snapshot(store),None,1).query({})
   self.assertEqual(len(data['options']['topics']),24)
   self.assertEqual(len(data['options']['comparison_topics']),8)
   self.assertTrue(all(len(t['topic_coverage'])==8 for t in data['themes']))
   filtered=Catalog(snapshot(store),None,1).query({'topic':['sensor array number 23']})
   self.assertEqual(filtered['options']['comparison_topics'],['sensor array number 23'])
