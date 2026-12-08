from array import array
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave
from oselp.audio import inspect_wav, resolve_device
from oselp.core import Store
from oselp.capture import transcribe
from oselp.diagnostics import database_report, make_report, capture_sample


def write_wav(path, samples=None, rate=16000):
    values=samples if samples is not None else [int(10000*math.sin(2*math.pi*440*n/rate)) for n in range(rate)]
    data=array('h',values)
    if sys.byteorder!='little':data.byteswap()
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(data.tobytes())

class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.wav=self.root/'sample.wav';write_wav(self.wav)
    def tearDown(self):self.tmp.cleanup()
    def test_signal_measurement(self):
        result=inspect_wav(self.wav)
        self.assertFalse(result['digital_silence']);self.assertGreater(result['rms_dbfs'],-20)
        self.assertEqual(result['duration_s'],1);self.assertTrue(result['compatible'])
    def test_digital_silence_and_low_signal_are_distinguished(self):
        write_wav(self.wav,[0]*16000);result=inspect_wav(self.wav)
        self.assertTrue(result['digital_silence']);self.assertIsNone(result['rms_dbfs']);self.assertTrue(result['warnings'])
        write_wav(self.wav,[1,-1]*8000);result=inspect_wav(self.wav)
        self.assertFalse(result['digital_silence']);self.assertLess(result['rms_dbfs'],-50)
    def test_clipping_and_incompatible_format(self):
        write_wav(self.wav,[32767,-32768]*8000);self.assertEqual(inspect_wav(self.wav)['clipped_fraction'],1)
        write_wav(self.wav,rate=44100);self.assertFalse(inspect_wav(self.wav)['compatible'])
    def test_numeric_device_selectors(self):
        self.assertEqual(resolve_device('2'),2);self.assertEqual(resolve_device(' USB Microphone '),' USB Microphone ')
        self.assertIsNone(resolve_device(None))
    def test_database_inspection_is_readonly_and_session_specific(self):
        missing=self.root/'missing.db'
        self.assertFalse(database_report(missing,'T01','current')['exists']);self.assertFalse(missing.exists())
        store=Store(self.root/'db')
        for n,session in enumerate(['old','current']):
            store.ingest(dict(id=str(n),session=session,table='T01',round='1',speaker='unknown',source='audio',text='An intelligible source sentence.',start=0,end=1))
        revision=store.revision();result=database_report(store.path,'T01','current')
        self.assertEqual(result['all_events'],2);self.assertEqual(result['audio_observations'],1)
        self.assertEqual(result['awaiting_analysis'],1);self.assertEqual(store.revision(),revision)
    def meta(self):return {'session':'diagnostic','table':'T01','round':'check'}
    def test_whisper_error_keeps_stderr_and_log(self):
        store=Store(self.root/'db')
        with patch('subprocess.run',side_effect=subprocess.CalledProcessError(1,['whisper'],stderr='Failed to load model: invalid file')):
            with self.assertRaisesRegex(RuntimeError,'Failed to load model'):
                transcribe(store,self.wav,'whisper','missing.bin',self.meta())
        self.assertIn('Failed to load model',(self.root/'sample.whisper.log').read_text())
        self.assertEqual(len(store.events()),0)
    def test_success_without_json_output_is_explicit(self):
        store=Store(self.root/'db')
        with patch('subprocess.run',return_value=SimpleNamespace(stdout='',stderr='warning')):
            with self.assertRaisesRegex(RuntimeError,'did not create'):
                transcribe(store,self.wav,'whisper','model.bin',self.meta())
    def test_empty_whisper_output_is_counted_not_silently_invented(self):
        store=Store(self.root/'db')
        def fake(command,**kwargs):
            Path(command[command.index('-of')+1]+'.json').write_text('{"transcription":[]}')
            return SimpleNamespace(stdout='',stderr='No speech detected')
        with patch('subprocess.run',side_effect=fake):result=transcribe(store,self.wav,'whisper','model.bin',self.meta())
        self.assertEqual(result['observations_emitted'],0);self.assertEqual(store.events(),[])
        self.assertIn('No speech',(self.root/'sample.whisper.log').read_text())
    def test_timeout_and_wrong_json_schema_are_explicit(self):
        store=Store(self.root/'db')
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired(['whisper'],300,stderr=b'loading model')):
            with self.assertRaisesRegex(RuntimeError,'timed out'):transcribe(store,self.wav,'whisper','model.bin',self.meta())
        def fake(command,**kwargs):
            Path(command[command.index('-of')+1]+'.json').write_text('{"segments":[]}')
            return SimpleNamespace(stdout='',stderr='')
        with patch('subprocess.run',side_effect=fake):
            with self.assertRaisesRegex(RuntimeError,'expected transcription list'):transcribe(store,self.wav,'whisper','model.bin',self.meta())
    def test_isolated_recording_levels_and_wav(self):
        class Input:
            def __init__(self,**kwargs):self.args=kwargs
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return b'\x01\x00'*n,False
        target=self.root/'diagnostic.wav'
        with patch.dict('sys.modules',{'sounddevice':SimpleNamespace(RawInputStream=Input)}),patch('builtins.print'):
            capture_sample(target,1,device='2')
        self.assertEqual(inspect_wav(target)['duration_s'],1)
    def test_missing_wav_report_never_creates_workshop_database(self):
        import os
        args=SimpleNamespace(table='T01',session='current',audio_dir=None,db=None,device=None,wav=None,record_seconds=0,transcribe=False)
        old=Path.cwd()
        try:
            os.chdir(self.root)
            with patch('oselp.diagnostics.microphone_report',return_value={'selected_name':'fake'}),patch('builtins.print'):
                result=make_report(args)
            self.assertFalse((self.root/'data/table-T01.sqlite3').exists())
            self.assertIn('No sidecar-backed WAV',result['audio']['warning'])
        finally:os.chdir(old)
    def test_capture_failure_still_produces_report(self):
        import os
        args=SimpleNamespace(table='T01',session='current',audio_dir=None,db=None,device=None,wav=None,record_seconds=1,transcribe=True,whisper_cli=None,whisper_model=None)
        old=Path.cwd()
        try:
            os.chdir(self.root)
            with patch('oselp.diagnostics.microphone_report',return_value={'error':'denied'}),patch('oselp.diagnostics.capture_sample',side_effect=RuntimeError('Microphone denied')),patch('builtins.print'):
                result=make_report(args)
            self.assertEqual(result['recording_error'],'Microphone denied')
            self.assertTrue(list((self.root/'data/diagnostics').glob('*/report.json')))
        finally:os.chdir(old)
