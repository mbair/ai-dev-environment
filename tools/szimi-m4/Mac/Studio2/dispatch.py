"""Local durable native dispatch; app close does not cancel the detached supervisor.
Only engine actions are accepted. No shell, no network, no automatic retry.
"""
import argparse,datetime,fcntl,json,os,re,stat,subprocess,sys,time,uuid
from pathlib import Path
import engine as e

ACTIONS={"create","import","prepare","draft","recover","rebuild-timeline","edit","picture-switch","correct","export-trial","receipt-scan","receipt-record","package-trial","package-save","package-align-brand","package-visuals","package-frame","brand-trial","brand-review","brand-master-trial","brand-plan","audio-ab","price-link","price-suggest","delivery-simulation","brand-sample","analyze","benchmark","restore","approve-trial","approved-export-trial","approve-and-export-trial"}
def check(args):
    if not args or args[0] not in ACTIONS or len(args)<2 or any(not isinstance(x,str) or "\0" in x or len(x)>100000 for x in args):
        raise ValueError("Ismeretlen Studio-feladat.")
    if args[0]!="create" and not e.ID.fullmatch(args[1]):raise ValueError("Hibás projektazonosító.")
    return args

def directory(base,key):
    if not re.fullmatch(r"[a-f0-9]{32}",key):raise ValueError("Hibás feladatazonosító.")
    root=base/".dispatch"
    if root.is_symlink():raise ValueError("Hibás munkasorútvonal.")
    root.mkdir(mode=0o700,exist_ok=True)
    job=root/key
    if job.is_symlink() or job.resolve().parent!=root.resolve():raise ValueError("Hibás feladatútvonal.")
    return job

def status(job,phase,**values):
    e.atomic(job/"status.json",dict(phase=phase,updated=e.now(),**values))

def worker_lock(base):
    """Never follow a substituted lock file; all workers use the same inode."""
    fd=os.open(base/".studio-worker.lock",os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd);raise ValueError("Hibás munkaszár.")
    return os.fdopen(fd,"a")

def reconcile_dispatch(base,exclude=None,queued_grace=60):
    """Exclusive global lock required. No retries, no inferred success.
    Fresh queued requests may be waiting for their supervisor to acquire the lock.
    """
    root=base/".dispatch"
    if root.is_symlink():raise ValueError("Hibás munkasorútvonal.")
    if not root.is_dir():return
    now=datetime.datetime.now(datetime.timezone.utc)
    for job in root.iterdir():
        if job.name==exclude or not re.fullmatch(r"[a-f0-9]{32}",job.name) or job.is_symlink() or not job.is_dir():continue
        state_file=job/"status.json"
        if state_file.is_symlink():continue
        try:
            old=json.loads(state_file.read_text())
            phase=old["phase"]
            if phase=="queued":
                age=(now-datetime.datetime.fromisoformat(old["updated"])).total_seconds()
                if age<queued_grace:continue
            elif phase!="running":continue
            status(job,"interrupted",returncode=1,action=old.get("action"),previousPhase=phase)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):continue

def supervise(base,key):
    job=directory(base,key);args=check(json.loads((job/"request.json").read_text())["args"])
    # The lock lives across the detached supervisor and all media operations.
    with worker_lock(base) as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            # A duplicate supervisor for the same key must not overwrite an
            # already-running worker's journal. Only this untouched request
            # may receive a busy result.
            state_file=job/"status.json"
            if not state_file.exists() or json.loads(state_file.read_text()).get("phase")=="queued":
                status(job,"failed",returncode=75)
                (job/"stderr").write_text("Másik Studio-feladat fut. Az előző munka nem szakadt meg.")
            return 75
        state_file=job/"status.json"
        if state_file.exists() and json.loads(state_file.read_text()).get("phase")!="queued":
            # A delayed/restarted supervisor may not replay a completed/abandoned request.
            return 1
        reconcile_dispatch(base,exclude=key)
        status(job,"running",pid=os.getpid(),action=args[0])
        with (job/"stdout").open("wb") as out,(job/"stderr").open("wb") as err:
            try:
                code=subprocess.run([sys.executable,str(Path(__file__).with_name("engine.py")),"--base",str(base),*args],stdin=subprocess.DEVNULL,stdout=out,stderr=err,pass_fds=(lock.fileno(),),check=False).returncode
            except OSError as exc:
                err.write(str(exc).encode());code=1
        status(job,"succeeded" if code==0 else "failed",returncode=code)
        return code

def submit(base,args):
    check(args);base.mkdir(parents=True,exist_ok=True)
    key=uuid.uuid4().hex;job=directory(base,key);job.mkdir(mode=0o700)
    e.atomic(job/"request.json",{"args":args,"submitted":e.now()})
    status(job,"queued",action=args[0])
    # Detached session deliberately survives closing the originating UI.
    with (job/"supervisor.log").open("wb") as supervisor_log:
        child=subprocess.Popen(["/usr/bin/caffeinate","-i",sys.executable,str(Path(__file__).resolve()),"--base",str(base),"--supervise",key],stdin=subprocess.DEVNULL,stdout=supervisor_log,stderr=subprocess.STDOUT,start_new_session=True)
    code=child.wait()
    # Persisted output remains available after app disconnect; direct UI gets real exit status.
    for name,target in (("stdout",sys.stdout.buffer),("stderr",sys.stderr.buffer)):
        f=job/name
        if f.is_file():target.write(f.read_bytes());target.flush()
    if not (job/"status.json").is_file():return 1
    state=json.loads((job/"status.json").read_text())
    if state["phase"] not in {"succeeded","failed"}:
        status(job,"interrupted",returncode=1)
        return 1
    return state.get("returncode",code)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",type=Path,required=True)
    parser.add_argument("--supervise")
    parser.add_argument("args",nargs=argparse.REMAINDER)
    ns=parser.parse_args();base=ns.base.resolve()
    if ns.supervise:
        return supervise(base,ns.supervise)
    return submit(base,ns.args)
if __name__=="__main__":
    try:sys.exit(main())
    except Exception as exc:print(str(exc),file=sys.stderr);sys.exit(1)
