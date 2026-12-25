"""Local durable native dispatch; app close does not cancel the detached supervisor.
Only engine actions are accepted. No shell, no network, no automatic retry.
"""
import argparse,contextlib,datetime,fcntl,json,os,re,stat,subprocess,sys,uuid
from pathlib import Path
import engine as e

ACTIONS={"create","import","prepare","process","draft","recover","rebuild-timeline","edit","picture-switch","correct","export-trial","receipt-scan","receipt-record","package-trial","package-save","package-align-brand","package-visuals","package-frame","brand-trial","brand-review","brand-master-trial","brand-plan","audio-ab","price-link","price-suggest","delivery-simulation","brand-sample","analyze","benchmark","restore","approve-trial","approved-export-trial","approve-and-export-trial"}
def check(args):
    if not isinstance(args,list) or len(args)<2 or any(not isinstance(x,str) or "\0" in x or len(x)>100000 for x in args) or args[0] not in ACTIONS:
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
    info=os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
        os.close(fd);raise ValueError("Hibás munkaszár.")
    return os.fdopen(fd,"a")

QUEUE_GRACE = 60

@contextlib.contextmanager
def journal_lock(job):
    """Pin the request directory. status.json itself is replaced on every write.
    Never block a global lock owner waiting for another request's lock.
    """
    fd = os.open(job, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield None
        else:
            yield fd
    finally:
        os.close(fd)

@contextlib.contextmanager
def journal_file(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Érvénytelen munkasorbejegyzés.")
        yield stream

def read_record(path):
    with journal_file(path) as stream:
        data = stream.read(2**20 + 1)
    if len(data) > 2**20:
        raise ValueError("Túl nagy munkasorbejegyzés.")
    record = json.loads(data)
    if not isinstance(record, dict):
        raise ValueError("Érvénytelen munkasorbejegyzés.")
    return record

def identity(job, args):
    return dict(schema=1, jobID=job.name, action=args[0], inputHash=e.fingerprint(args),
                projectID=None if args[0] == "create" else args[1])

def enqueue(job, args):
    checked = check(args)
    e.atomic(job/"request.json", {"args":checked, "submitted":e.now()})
    status(job, "queued", **identity(job, checked))

def interrupted(job, old, reason):
    retained = {k:old[k] for k in ("schema","jobID","action","projectID","inputHash") if k in old}
    status(job, "interrupted", returncode=1, previousPhase=old["phase"], reason=reason, **retained)

def fresh(timestamp, grace=QUEUE_GRACE):
    try:
        age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(timestamp)).total_seconds()
        return 0 <= age < grace
    except (ValueError,TypeError,OverflowError):
        return False

def reconcile_dispatch(base,exclude=None,queued_grace=QUEUE_GRACE):
    """Exclusive global lock required. No retries, no inferred success."""
    root=base/".dispatch"
    if root.is_symlink():raise ValueError("Hibás munkasorútvonal.")
    if not root.is_dir():return
    for job in root.iterdir():
        if job.name==exclude or not re.fullmatch(r"[a-f0-9]{32}",job.name) or job.is_symlink() or not job.is_dir():continue
        try:
            with journal_lock(job) as fd:
                if fd is None:continue
                old=read_record(job/"status.json")
                phase=old["phase"]
                if phase=="queued":
                    if fresh(old.get("updated"),queued_grace):continue
                elif phase!="running":continue
                interrupted(job,old,"abandoned")
        except (OSError,ValueError,TypeError,KeyError,RecursionError):continue

def supervise(base,key):
    job = directory(base,key)
    # Reserve the key before competing for the global lock. A second supervisor
    # arriving between lock acquisition and "running" cannot write a busy result.
    with journal_lock(job) as receipt, worker_lock(base) as lock:
        if receipt is None:return 75
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            busy = False
        except BlockingIOError:
            busy = True
        try:
            old = read_record(job/"status.json")
        except (OSError,ValueError,RecursionError):
            return 1
        if old.get("phase") != "queued":
            return 75 if busy else 1
        try:
            request = read_record(job/"request.json")
            args = check(request["args"])
            fields = identity(job,args)
            if not all(k in old and old[k] == v for k,v in fields.items()):
                raise ValueError("A feladat időközben megváltozott.")
        except (OSError,ValueError,KeyError,RecursionError):
            interrupted(job,old,"invalid-request")
            return 1
        if not fresh(old.get("updated")) or not fresh(request.get("submitted")):
            interrupted(job,old,"expired")
            return 1
        if busy:
            status(job,"failed",returncode=75,reason="busy",**fields)
            return 75
        reconcile_dispatch(base,exclude=key)
        status(job,"running",pid=os.getpid(),**fields)
        # Exclusive log creation also rejects stale outputs, links and FIFOs.
        try:
            with (job/"stdout").open("xb") as out,(job/"stderr").open("xb") as err:
                try:
                    code = subprocess.run(
                        [sys.executable,str(Path(__file__).with_name("engine.py")),"--base",str(base),*args],
                        stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                        pass_fds=(lock.fileno(),receipt),check=False
                    ).returncode
                except OSError as exc:
                    err.write(str(exc).encode());code=1
        except OSError:
            status(job,"failed",returncode=1,reason="output-unavailable",**fields)
            return 1
        if code < 0:
            status(job,"interrupted",returncode=1,signal=-code,previousPhase="running",**fields)
            return 1
        status(job,"succeeded" if code==0 else "failed",returncode=code,**fields)
        return code

def settle(job, args=None):
    """Read one consistent result. A surviving engine still holds the receipt."""
    with journal_lock(job) as fd:
        if fd is None:return 75,"active"
        state = read_record(job/"status.json")
        if state.get("phase") in ("queued","running"):
            interrupted(job,state,"supervisor-exited")
            return 1,"supervisor-exited"
        if state.get("phase") not in ("succeeded","failed"):
            return 1,state.get("reason") or "interrupted"
        if args is not None and not identity(job,args).items() <= state.items():
            raise ValueError("Másik feladat eredménye érkezett. Ellenőrizd a kiválasztott projektet.")
        code = state.get("returncode")
        if type(code) is not int or not 0 <= code <= 255 or (code == 0) != (state["phase"] == "succeeded"):
            raise ValueError("A feladat eredménye nem ellenőrizhető.")
        return code,state.get("reason")

def submit(base,args):
    check(args);base.mkdir(parents=True,exist_ok=True)
    key=uuid.uuid4().hex;job=directory(base,key);job.mkdir(mode=0o700)
    enqueue(job,args)
    # Detached session deliberately survives closing the originating UI.
    try:
        with (job/"supervisor.log").open("xb") as supervisor_log:
            child=subprocess.Popen(["/usr/bin/caffeinate","-i",sys.executable,str(Path(__file__).resolve()),"--base",str(base),"--supervise",key],stdin=subprocess.DEVNULL,stdout=supervisor_log,stderr=subprocess.STDOUT,start_new_session=True)
    except OSError:
        settle(job)
        raise
    child.wait()
    code,reason = settle(job,args)
    # Never echo linked files or incomplete results from an orphaned engine.
    if reason:
        message = {
            "active":"A háttérfeladat még fut. Várd meg a befejezését.",
            "busy":"Másik Studio-feladat fut. Az előző munka nem szakadt meg.",
            "expired":"A kérés lejárt. Ellenőrizd a projektet, majd indítsd újra a műveletet.",
            "invalid-request":"A mentett kérés hiányos vagy megváltozott. Ellenőrizd a projektet.",
            "output-unavailable":"A munkanapló nem hozható létre. Ellenőrizd a helyi tárhelyet."
        }.get(str(reason),"A művelet megszakadt. Ellenőrizd a feldolgozás állapotát a folytatás előtt.")
        print(message,file=sys.stderr)
    else:
        for name,target in (("stdout",sys.stdout.buffer),("stderr",sys.stderr.buffer)):
            with journal_file(job/name) as stream:
                while block := stream.read(65536):
                    target.write(block)
                target.flush()
    return code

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
