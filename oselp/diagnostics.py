"""Isolated capture/transcription checks. No LLM, controller, or workshop ingestion."""
import json
import re
import shutil
import sqlite3
from pathlib import Path
import time
import wave
from .audio import inspect_wav, pcm_stats, levels, resolve_device


def database_report(path, table, session):
    path=Path(path).resolve()
    result={'path':str(path),'exists':path.is_file()}
    if not result['exists']:
        return {**result,'warning':'Database not found. Use exactly the --db used by your table launcher; no database was created.'}
    try:
        connection=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5)
        try:
            events=[json.loads(r[0]) for r in connection.execute('SELECT body FROM events ORDER BY rowid')]
            analyzed={r[0] for r in connection.execute('SELECT event_id FROM analyses')}
            statuses={k:json.loads(v) for k,v in connection.execute('SELECT key,body FROM status')}
        finally:connection.close()
        selected=[e for e in events if e['table']==table and e['session']==session and e['source']=='audio']
        return {**result,'all_events':len(events),'tables_found':sorted({e['table'] for e in events}),
                'sessions_found':sorted({e['session'] for e in events}),
                'audio_observations':len(selected),'awaiting_analysis':sum(e['id'] not in analyzed for e in selected),
                'last_inserted_excerpts':[{'id':e['id'],'text':e['text'][:500]} for e in selected[-3:]],
                'service_errors':{k:v for k,v in statuses.items() if v.get('ok') is False}}
    except (sqlite3.Error,ValueError,KeyError) as exc:
        return {**result,'error':str(exc)}


def microphone_report(device=None):
    try:
        import sounddevice as sd
        inputs=[{'index':i,'name':d['name'],'input_channels':int(d['max_input_channels']),
                 'default_sample_rate':float(d['default_samplerate'])} for i,d in enumerate(sd.query_devices()) if d['max_input_channels']>0]
        requested=resolve_device(device)
        selected=sd.query_devices(requested,'input')
        result={'inputs':inputs,'requested':requested if requested is not None else 'system default',
                'selected_name':selected['name'],'selected_default_sample_rate':float(selected['default_samplerate'])}
        try:
            sd.check_input_settings(device=requested,channels=1,dtype='int16',samplerate=16000)
            result['accepts_16khz_mono_pcm16']=True
        except Exception as exc:
            result.update(accepts_16khz_mono_pcm16=False,error=str(exc))
        return result
    except Exception as exc:
        return {'error':str(exc),'note':'Existing WAV/database checks can still run. Install sounddevice only if microphone testing is needed.'}


def capture_sample(path, seconds, device=None):
    import sounddevice as sd
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    print(f'Recording an isolated {seconds}-second microphone test. Speak a complete sentence, then listen to the saved WAV.',flush=True)
    written=0
    try:
        with wave.open(str(path),'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(16000)
            with sd.RawInputStream(samplerate=16000,channels=1,dtype='int16',device=resolve_device(device),blocksize=1600) as stream:
                count=squares=peak=clipped=0
                for n in range(seconds*10):
                    data,overflow=stream.read(1600);out.writeframes(data);written+=len(data)//2
                    c,s,p,k=pcm_stats(data);count+=c;squares+=s;peak=max(peak,p);clipped+=k
                    if overflow:print('WARNING: input overflow during this microphone test',flush=True)
                    if (n+1)%10==0:
                        print('Input level: '+json.dumps({'second':(n+1)//10,**levels(count,squares,peak,clipped)}),flush=True)
                        count=squares=peak=clipped=0
    except KeyboardInterrupt:
        print('Microphone test interrupted; saving the captured portion.',flush=True)
    if not written:raise ValueError('No microphone samples were saved')
    return str(path.resolve())


def make_report(args):
    session_dir=re.sub(r'[^A-Za-z0-9_-]','_',args.session)
    directory=Path(args.audio_dir or f'data/audio/{session_dir}/{args.table}').resolve()
    db=Path(args.db or f'data/table-{args.table}.sqlite3')
    report={'table':args.table,'session':args.session,'audio_directory':str(directory),
            'database':database_report(db,args.table,args.session),'microphone':microphone_report(args.device)}
    folder=Path('data/diagnostics')/str(time.time_ns());folder.mkdir(parents=True)
    wavs=sorted(directory.glob('*.wav'),key=lambda p:p.stat().st_mtime) if directory.exists() else []
    complete=[p for p in wavs if p.with_suffix('.meta.json').exists()]
    report['files']={'wav_count':len(wavs),'sidecar_backed_wavs':len(complete),
                     'whisper_json_count':len(list(directory.glob('*.whisper.json'))) if directory.exists() else 0,
                     'failure_log':str(directory/'transcription-errors.jsonl')}
    errors=directory/'transcription-errors.jsonl'
    if errors.exists():
        # Read bounded data at the tail, not an entire long-running event log.
        with errors.open('rb') as f:
            f.seek(max(0,errors.stat().st_size-8000));report['recent_transcription_errors']=f.read().decode('utf-8',errors='replace').splitlines()[-3:]
    selected=Path(args.wav).resolve() if args.wav else (complete[-1] if complete else None)
    if args.record_seconds:
        try: selected=Path(capture_sample(folder/'mic-test.wav',args.record_seconds,args.device))
        except Exception as exc:
            report['recording_error']=str(exc);selected=None
    if selected is not None:
        report['wav']=str(selected)
        try:report['audio']=inspect_wav(selected)
        except (OSError,EOFError,wave.Error) as exc:report['audio']={'error':str(exc)}
    else:
        report['audio']={'warning':'No sidecar-backed WAV found. Check the session/folder, wait for a chunk to close, or run --record-seconds 15 after stopping the live recorder.'}
    if args.transcribe:
        if selected is None:report['transcription']={'error':'No WAV selected. Use --wav or --record-seconds.'}
        elif not report['audio'].get('compatible'):report['transcription']={'error':'WAV format is not ready for this adapter; inspect audio report.'}
        else:
            # Work on a copy; never overwrite workshop Whisper output or insert into its DB.
            sample=folder/'whisper-input.wav';shutil.copyfile(selected,sample)
            try:
                from .table import resolve_speech
                from .capture import transcribe
                from .core import Store
                cli,model=resolve_speech(args.whisper_cli,args.whisper_model)
                test_store=Store(folder/'isolated.sqlite3')
                result=transcribe(test_store,sample,cli,model,{'session':'AUDIO-DIAGNOSTIC','table':args.table,'round':'check'})
                report['transcription']={**result,'text':'\n'.join(e['text'] for e in test_store.events()),
                                         'note':'Isolated diagnostic output; not sent to workshop workers or controller'}
            except Exception as exc:
                report['transcription']={'error':str(exc)}
    path=folder/'report.json';path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)
    print(f'Diagnostic report: {path.resolve()}',flush=True)
    print('Listen to the WAV, compare the printed transcript, then compare local DB observations with the controller. Reports contain source excerpts; review/redact before sharing.',flush=True)
    return report
