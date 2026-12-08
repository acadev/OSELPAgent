"""Optional local audio/printed-note adapters. No cloud transcription or voice ID."""
import json
import queue
import subprocess
import threading
import time
import wave
from pathlib import Path
from .core import stable_id


def transcribe(store,wav,cli,model,meta,speaker='unknown',offset=0,turns=None):
    wav=Path(wav).resolve()
    with wave.open(str(wav),'rb') as w:
        if w.getnchannels()!=1 or w.getsampwidth()!=2 or w.getframerate()!=16000:
            raise ValueError('whisper input must be 16 kHz mono PCM16 WAV')
    output=wav.with_suffix('.whisper')
    subprocess.run([cli,'-m',str(Path(model).resolve()),'-f',str(wav),'-oj','-of',str(output),'-t','4','-l','en'],check=True,timeout=300,capture_output=True)
    doc=json.loads(Path(str(output)+'.json').read_text(encoding='utf-8'))
    for i,s in enumerate(doc['transcription']):
        text=s['text'].strip()
        if not text: continue
        start=offset+s['offsets']['from']/1000; end=offset+s['offsets']['to']/1000
        label=speaker
        if turns is not None:
            from .diarization import label_interval
            label=label_interval(start,end,turns)
        e={**meta,'speaker':label,'attribution':('cluster-unverified' if turns is not None else 'provided') if label!='unknown' else 'unknown',
           'source':'audio','start':start,'end':end,'text':text,
           'artifact':str(wav),'segment':i}
        e['id']=stable_id({**e,'artifact':wav.name})
        store.ingest(e)


def record(store,directory,cli,model,meta,device=None,seconds=30,speaker='unknown'):
    try: import sounddevice as sd
    except ImportError: raise RuntimeError('Install optional dependency: python -m pip install sounddevice')
    if seconds<5 or seconds>120: raise ValueError('Chunk duration must be 5–120 seconds')
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    failures=directory/'transcription-errors.jsonl'; work=queue.Queue(maxsize=8); stop=threading.Event()
    # Transcription watches durable WAVs; it cannot block the recorder. Unqueued WAVs
    # are recovered by the watch command. No audio is discarded to accelerate a model.
    def consumer():
        while not stop.is_set() or not work.empty():
            try: wav,offset=work.get(timeout=.5)
            except queue.Empty: continue
            try: transcribe(store,wav,cli,model,meta,speaker,offset)
            except Exception as exc:
                with failures.open('a',encoding='utf-8') as f: f.write(json.dumps({'wav':str(wav),'offset':offset,'error':str(exc)})+'\n')
                store.status('capture',{'ok':False,'error':str(exc),'wav':str(wav)})
            finally: work.task_done()
    consumer_thread=threading.Thread(target=consumer,daemon=True)
    consumer_thread.start()
    run_id=str(time.time_ns()); offset=0
    print('Recording silently; subjects are discovered from speech. Ctrl+C stops.',flush=True)
    try:
        with sd.RawInputStream(samplerate=16000,channels=1,dtype='int16',device=device,blocksize=1600) as stream:
            stopping=False
            while not stopping:
                wav=directory/f'{run_id}-{offset:08d}.wav'
                frames=0
                try:
                    with wave.open(str(wav),'wb') as out:
                        out.setnchannels(1); out.setsampwidth(2); out.setframerate(16000)
                        for _ in range(seconds*10):
                            data,overflow=stream.read(1600)
                            out.writeframes(data);frames+=len(data)//2
                            if overflow: store.status('audio_overflow',{'ok':False,'wav':str(wav),'error':'Input overflow; inspect missing audio'})
                except KeyboardInterrupt:
                    stopping=True
                finally:
                    # Finalize both complete chunks and a nonempty final partial chunk.
                    # A crash/power loss can still damage the currently open WAV.
                    if frames:
                        wav.with_suffix('.meta.json').write_text(json.dumps({'meta':meta,'speaker':speaker,'offset':offset,'frames':frames}),encoding='utf-8')
                        try: work.put_nowait((wav,offset))
                        except queue.Full: store.status('capture_backlog',{'ok':False,'message':'Transcription queue full. WAV retained; run watch to recover.'})
                offset+=seconds
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        consumer_thread.join(timeout=10)
        print('WAVs and recovery metadata saved. Run watch for unfinished transcription.',flush=True)


def watch(store,directory,cli,model):
    for sidecar in sorted(Path(directory).glob('*.meta.json')):
        info=json.loads(sidecar.read_text(encoding='utf-8'))
        wav=Path(str(sidecar).replace('.meta.json','.wav'))
        transcribe(store,wav,cli,model,info['meta'],info['speaker'],info['offset'])


def sticky(store,image,cli,meta,note_id,path_hint='Unresolved'):
    image=Path(image).resolve()
    result=subprocess.run([cli,str(image),'stdout','--psm','6'],check=True,capture_output=True,text=True,timeout=90)
    text=result.stdout.strip()
    if not text: raise ValueError('No OCR text detected; image retained externally')
    e={**meta,'id':stable_id([meta['session'],meta['table'],meta['round'],'sticky',note_id]),
       'speaker':'unattributed','source':'sticky','start':0,'end':0,'text':text,
       'artifact':str(image),'note_id':note_id,'path_hint':path_hint,'attribution':'unattributed',
       'quality':'unverified OCR; handwriting may be wrong'}
    store.ingest(e)
    return e
