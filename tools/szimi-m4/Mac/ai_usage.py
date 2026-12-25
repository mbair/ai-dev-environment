"""Local token ledger and read-only ChatGPT quota snapshots; no prompts stored."""
import fcntl
import json
import queue
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

LEDGER = Path(__file__).resolve().parent.parent / '.local' / 'ai-usage.jsonl'
TOKEN_FIELDS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')

def parse_usage(stdout):
    for line in reversed(stdout.splitlines()):
        try: event = json.loads(line)
        except ValueError: continue
        if event.get('type') != 'turn.completed': continue
        usage = event.get('usage') or {}
        if all(type(usage.get(key)) is int and usage[key] >= 0 for key in ('input_tokens','output_tokens')):
            return {key:usage[key] for key in TOKEN_FIELDS if type(usage.get(key)) is int and usage[key] >= 0}
    return None

def normalize_limits(result):
    buckets = result.get('rateLimitsByLimitId') or {}
    if not buckets and isinstance(result.get('rateLimits'),dict):
        b = result['rateLimits']; buckets = {b.get('limitId') or 'codex':b}
    rows = []
    for key, bucket in buckets.items():
        if not isinstance(bucket,dict): continue
        for window in ('primary','secondary'):
            x = bucket.get(window)
            if not isinstance(x,dict) or not isinstance(x.get('usedPercent'),(int,float)): continue
            rows.append({'bucket':key,'window':window,'name':bucket.get('limitName') or key,'used':x['usedPercent'],'minutes':x.get('windowDurationMins'),'reset':x.get('resetsAt')})
    return rows

def read_limits(cli, env):
    """Use only documented read method, no account changes, no inference."""
    with tempfile.TemporaryDirectory(prefix='szimi-quota-') as tmp:
        cmd = [str(cli),'app-server','--listen','stdio://','--forced-login-method','chatgpt','--log-dir',tmp,'-c','model_provider="openai"']
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env, cwd=tmp, bufsize=1)
        q = queue.Queue()
        def reader():
            for line in p.stdout:
                try: q.put(json.loads(line))
                except ValueError: pass
            q.put(None)
        threading.Thread(target=reader,daemon=True).start()
        def send(obj):
            p.stdin.write(json.dumps(obj)+'\n');p.stdin.flush()
        def recv(id):
            deadline = time.monotonic()+12
            while True:
                event = q.get(timeout=max(0.01,deadline-time.monotonic()))
                if event is None: raise RuntimeError('A keretlekérdezés nem elérhető.')
                if event.get('id') == id:
                    if 'error' in event: raise RuntimeError('A keretlekérdezés nem elérhető.')
                    return event.get('result',{})
        try:
            send({'method':'initialize','id':1,'params':{'clientInfo':{'name':'szimi_studio','title':'Szimi Studio','version':'1.0'}}});recv(1)
            send({'method':'initialized','params':{}})
            send({'method':'account/rateLimits/read','id':2})
            return normalize_limits(recv(2))
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=2)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            p.stdin.close();p.stdout.close()

def snapshot(cli, env):
    try: return read_limits(cli,env)
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,queue.Empty):return []

def deltas(before,after):
    old={(r['bucket'],r['window'],r['reset'],r['minutes']):r['used'] for r in before if r['reset'] is not None}
    result=[]
    for r in after:
        key=(r['bucket'],r['window'],r['reset'],r['minutes'])
        if key in old and r['used']>=old[key]:result.append(dict(r,delta=round(r['used']-old[key],3)))
    return result

def record(model, effort, usage, before, after, success, backend="codex"):
    LEDGER.parent.mkdir(parents=True,exist_ok=True)
    row={'at':datetime.now().astimezone().isoformat(),'backend':backend,'model':model,'effort':effort,'usage':usage,'success':success,'quota_delta':deltas(before,after)}
    with LEDGER.open('a',encoding='utf-8') as f:
        fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();fcntl.flock(f,fcntl.LOCK_UN)
    return row

def ledger_summary(models,backend=None):
    totals={model:{'runs':0,'measured':0,**{k:0 for k in TOKEN_FIELDS}} for model in models}
    if LEDGER.exists():
        with LEDGER.open(encoding='utf-8') as f:
            fcntl.flock(f,fcntl.LOCK_SH)
            for line in f:
                try: row=json.loads(line)
                except ValueError: continue
                if row.get('model') not in totals or (backend and row.get('backend','codex')!=backend):continue
                t=totals[row['model']];t['runs']+=1
                if isinstance(row.get('usage'),dict):
                    t['measured']+=1
                    for k in TOKEN_FIELDS:t[k]+=row['usage'].get(k,0)
    lines=[]
    for model,r in totals.items():
        lines.append(f"{model} · {r['measured']}/{r['runs']} mért kérés\n  Bemenet: {r['input_tokens']:,} · Kimenet: {r['output_tokens']:,} · Összesen: {r['input_tokens']+r['output_tokens']:,}\n  Gyorsítótárazott: {r['cached_input_tokens']:,} · Reasoning: {r['reasoning_output_tokens']:,}")
    return '\n'.join(lines)

def quota_summary(rows):
    if not rows:return 'A fiókszintű keret jelenleg nem lekérdezhető.'
    lines=[]
    for r in rows:
        reset=datetime.fromtimestamp(r['reset']).astimezone().strftime('%m.%d. %H:%M') if r['reset'] is not None else 'ismeretlen'
        minutes=r.get('minutes'); window=f'{minutes//60} óra' if isinstance(minutes,int) and minutes%60==0 else f'{minutes} perc' if minutes else r['window']
        lines.append(f"{r['name']} · {window}: {r['used']:g}% felhasználva · {max(0,100-r['used']):g}% maradt · Megújul: {reset}")
    return '\n'.join(lines)

def last_summary(row):
    u=row['usage']; parts=[]
    if u is None:parts.append('A Codex nem közölt tokenadatot ehhez a kéréshez.')
    else:parts.append(f"{u['input_tokens']+u['output_tokens']:,} token · bemenet {u['input_tokens']:,} · kimenet {u['output_tokens']:,}")
    for r in row['quota_delta']:
        parts.append(f"{r['name']} / {r['window']}: +{r['delta']:g} százalékpont (közös fiókváltozás)")
    if not row['quota_delta']:parts.append('A keretváltozás nem mérhető ehhez a kéréshez.')
    return '\n'.join(parts)
