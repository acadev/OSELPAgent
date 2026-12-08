"""Single-command local table supervisor. No topic/question configuration required."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from urllib.parse import urlsplit
from .models import TEXT_MODELS


def resolve_file(override, candidates, description):
    for name in ([override] if override else candidates):
        path = shutil.which(str(name)) or str(Path(name).expanduser())
        if Path(path).is_file():
            return str(Path(path).resolve())
    raise ValueError(f'{description} not found. Install it or supply an explicit path. Checked: '+', '.join(str(p) for p in ([override] if override else candidates)))


def resolve_speech(cli=None, model=None):
    executable=resolve_file(cli,['tools/whisper/whisper-cli.exe','.local/whisper.cpp/build/bin/whisper-cli','whisper-cli'],'Whisper executable')
    weights=resolve_file(model,['models/ggml-base.en.bin','.local/whisper.cpp/models/ggml-base.en.bin'],'Whisper model')
    return executable,weights


def build_plan(args):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}', args.table):
        raise ValueError('Use a table identifier such as T01 (letters, digits, hyphens, underscores; at most 32 characters)')
    if not args.session.strip():
        raise ValueError('Session name cannot be empty')
    if args.model not in TEXT_MODELS:
        raise ValueError('Text model is outside the local model policy')
    if args.controller:
        u = urlsplit(args.controller)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ('','/'):
            raise ValueError('Controller must be an http(s) server URL without credentials or an API path')
    cli,speech=resolve_speech(args.whisper_cli,args.whisper_model)
    db = str(Path(args.db or f'data/table-{args.table}.sqlite3').resolve())
    session_dir = re.sub(r'[^A-Za-z0-9_-]','_',args.session)
    directory = str(Path(f'data/audio/{session_dir}/{args.table}').resolve())
    prefix = [sys.executable,'-u','-m','oselp','--db',db]
    commands = {
        'capture': prefix+['record','--session',args.session,'--table',args.table,'--seconds',str(args.seconds),
                           '--directory',directory,'--cli',cli,'--model',speech],
        'summaries': prefix+['worker','--table',args.table,'--model',args.model,'--interval','5'],
    }
    if args.device:
        commands['capture'] += ['--device',args.device]
    if args.controller:
        commands['sync'] = prefix+['sync','--peer',args.controller,'--interval','20']
    if args.dashboard:
        commands['dashboard'] = prefix+['serve','--port',str(args.port)]
    return {'table':args.table,'session':args.session,'database':db,'audio_directory':directory,
            'controller':args.controller,'commands':commands,
            'discovery':'Source-grounded subjects and keywords; no predefined themes or questions'}


def preflight(plan, model):
    if importlib.util.find_spec('sounddevice') is None:
        raise ValueError('Install microphone support: python -m pip install "sounddevice>=0.5,<0.6"')
    if plan['controller'] and not os.environ.get('OSELP_TOKEN'):
        raise ValueError('Set OSELP_TOKEN in this terminal before connecting to the controller')
    try:
        with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=5) as r:
            available={m['name'] for m in json.load(r).get('models',[])}
    except Exception as exc:
        raise ValueError(f'Local Ollama is unavailable: {exc}. Start Ollama before starting the table.') from exc
    if model not in available:
        raise ValueError(f'Local text model is missing. Run: ollama pull {model}')


def stop_child(process, timeout=5):
    if process.poll() is not None:
        return
    try:
        if os.name == 'nt':
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid,signal.SIGINT)
        process.wait(timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        process.terminate()
        try: process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill();process.wait(timeout=3)


def run(plan, model):
    preflight(plan,model)
    from .core import Store
    store=Store(plan['database'])
    children={}
    def log_lines(label,process):
        for line in process.stdout:
            print(f'[{label}] {line.rstrip()}',flush=True)
    interrupted=False
    try:
        print(f"Table {plan['table']} · {plan['session']} · automatic subject discovery",flush=True)
        print('Audio, summaries and sharing run together. Ctrl+C stops this table. No agent prompts participants.',flush=True)
        for label,command in plan['commands'].items():
            kwargs={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}
            process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env={**os.environ,'PYTHONUNBUFFERED':'1','PYTHONIOENCODING':'utf-8'},**kwargs)
            children[label]=process
            threading.Thread(target=log_lines,args=(label,process),daemon=True).start()
        store.status('table-launcher',{'ok':True,'table':plan['table']})
        while True:
            for label,process in children.items():
                if process.poll() is not None:
                    raise RuntimeError(f'{label} process exited with code {process.returncode}. Source files remain at {plan["audio_directory"]}.')
            time.sleep(.25)
    except KeyboardInterrupt:
        interrupted=True
        print('Stopping capture first, then summaries and sharing. Source files are retained.',flush=True)
    except Exception as exc:
        store.status('table-launcher',{'ok':False,'error':str(exc)})
        raise
    finally:
        if 'capture' in children: stop_child(children['capture'],timeout=15)
        for label,process in children.items():
            if label!='capture': stop_child(process)
        print('Stopped. Recover untranscribed audio with the watch command; finish pending summaries and final sync if needed.',flush=True)
    return 0 if interrupted else 1
