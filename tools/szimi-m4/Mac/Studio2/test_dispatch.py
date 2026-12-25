import unittest,tempfile,json,fcntl,subprocess,sys
from pathlib import Path
from unittest import mock
import dispatch as d
import engine as e
class Dispatch(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.base=Path(self.t.name)
 def tearDown(self):self.t.cleanup()
 def test_whitelist(self):
  self.assertEqual(d.check(["create","Teszt"]),["create","Teszt"])
  for args in (["bash","x"],["draft","../../etc"],["create","\0"]):
   with self.assertRaises(ValueError):d.check(args)
 def test_actual_worker(self):
  job=d.directory(self.base,"a"*32);job.mkdir()
  d.enqueue(job,["create","Elkülönített teszt"])
  self.assertEqual(d.supervise(self.base,"a"*32),0)
  self.assertEqual(json.loads((job/"status.json").read_text())["phase"],"succeeded")
  data=json.loads((job/"stdout").read_text());self.assertEqual(e.load(e.project(self.base,data["id"]))["title"],"Elkülönített teszt")
 def test_reconcile_abandoned_no_replay(self):
  stale=d.directory(self.base,"c"*32);stale.mkdir()
  e.atomic(stale/"request.json",{"args":["create","Nem indítható újra"]})
  d.status(stale,"running",pid=999,action="create")
  queued=d.directory(self.base,"d"*32);queued.mkdir();d.status(queued,"queued",action="create")
  old=d.directory(self.base,"e"*32);old.mkdir()
  e.atomic(old/"status.json",{"phase":"queued","updated":"2020-01-01T00:00:00+00:00"})
  with d.worker_lock(self.base) as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);d.reconcile_dispatch(self.base)
  self.assertEqual(json.loads((stale/"status.json").read_text())["phase"],"interrupted")
  self.assertEqual(json.loads((old/"status.json").read_text())["phase"],"interrupted")
  self.assertEqual(json.loads((queued/"status.json").read_text())["phase"],"queued")
  self.assertEqual(d.supervise(self.base,"c"*32),1)
  self.assertFalse(any(self.base.glob("20*")))
 def test_killed_worker_recovery(self):
  project=e.create(self.base,"Megszakítási teszt");p=e.project(self.base,project["id"])
  job=d.directory(self.base,"f"*32);job.mkdir()
  e.atomic(job/"request.json",{"args":["recover",project["id"]]})
  d.status(job,"running",action="draft")
  code="""import sys,fcntl,time
from pathlib import Path
import dispatch as d
import engine as e
base=Path(sys.argv[1]);p=e.project(base,sys.argv[2])
with d.worker_lock(base) as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 with e.lock(p):
  s=e.load(p);s["jobs"].append(dict(id="crash",kind="draft",inputHash="fake",status="running"));e.save(p,s)
  print("ready",flush=True);time.sleep(60)
"""
  proc=subprocess.Popen([sys.executable,"-c",code,str(self.base),project["id"]],cwd=Path(__file__).parent,stdout=subprocess.PIPE,text=True)
  try:
   self.assertEqual(proc.stdout.readline().strip(),"ready")
   with d.worker_lock(self.base) as lock:
    with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   proc.kill();proc.wait(timeout=5)
   recover=d.directory(self.base,"1"*32);recover.mkdir()
   d.enqueue(recover,["recover",project["id"]])
   self.assertEqual(d.supervise(self.base,recover.name),0)
   self.assertEqual(e.load(p)["jobs"][-1]["status"],"interrupted")
   self.assertEqual(json.loads((job/"status.json").read_text())["phase"],"interrupted")
   self.assertEqual(len(e.load(p)["jobs"]),1)
  finally:
   if proc.poll() is None:proc.kill();proc.wait()
   proc.stdout.close()
 def test_live_project_recovery_is_busy(self):
  project=e.create(self.base,"Élő projekt");p=e.project(self.base,project["id"])
  project["jobs"].append(dict(id="live",kind="draft",inputHash="fake",status="running"));e.save(p,project)
  before=(p/"state.json").read_bytes()
  with e.lock(p):
   result=subprocess.run([sys.executable,str(Path(e.__file__)),"--base",str(self.base),"recover",project["id"]],capture_output=True,text=True)
   self.assertEqual(result.returncode,75)
   self.assertIn("másik munkás",result.stderr)
   self.assertEqual((p/"state.json").read_bytes(),before)
  result=subprocess.run([sys.executable,str(Path(e.__file__)),"--base",str(self.base),"recover",project["id"]],capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr)
  self.assertEqual(e.load(p)["jobs"][-1]["status"],"interrupted")
 def test_symlink_lock_rejected(self):
  victim=self.base/"victim";victim.write_text("unchanged")
  (self.base/".studio-worker.lock").symlink_to(victim)
  with self.assertRaises(OSError):d.worker_lock(self.base)
  self.assertEqual(victim.read_text(),"unchanged")
 def test_running_duplicate_preserves_journal(self):
  job=d.directory(self.base,"9"*32);job.mkdir()
  e.atomic(job/"request.json",{"args":["create","Duplicate"]})
  d.status(job,"running",action="create",pid=123)
  old=(job/"status.json").read_bytes()
  with d.worker_lock(self.base) as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   self.assertEqual(d.supervise(self.base,job.name),75)
  self.assertEqual((job/"status.json").read_bytes(),old)
 def test_busy(self):
  job=d.directory(self.base,"b"*32);job.mkdir()
  d.enqueue(job,["create","Nem futhat"])
  with (self.base/".studio-worker.lock").open("a") as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   self.assertEqual(d.supervise(self.base,"b"*32),75)
  self.assertEqual(json.loads((job/"status.json").read_text())["phase"],"failed")
  self.assertFalse(any(self.base.glob("20*")))
 def queued(self, number, args=None):
  job=d.directory(self.base,f"{number:032x}");job.mkdir()
  d.enqueue(job,args or ["create","Teszt"])
  return job
 def test_queued_duplicate_during_global_reconciliation(self):
  job=self.queued(10)
  before=(job/"status.json").read_bytes()
  def race(base,exclude):
   self.assertEqual(exclude,job.name)
   self.assertEqual(d.supervise(base,job.name),75)
   self.assertEqual(d.settle(job),(75,"active"))
   self.assertEqual((job/"status.json").read_bytes(),before)
   self.assertFalse((job/"stderr").exists())
  with mock.patch.object(d,"reconcile_dispatch",side_effect=race) as reconcile:
   self.assertEqual(d.supervise(self.base,job.name),0)
   reconcile.assert_called_once()
  self.assertEqual(d.settle(job),(0,None))
  after=(job/"status.json").read_bytes()
  self.assertEqual(d.supervise(self.base,job.name),1)
  self.assertEqual((job/"status.json").read_bytes(),after)
  self.assertEqual(len(list(self.base.glob("20*"))),1)
 def test_own_expired_request_and_wrong_project_never_execute(self):
  for n,bad in enumerate(("status-time","request-time","no-state","mismatch","partial","malformed","copied-state")):
   job=self.queued(20+n,["recover","2026-01-01"])
   state=job/"status.json";request=job/"request.json"
   expired="2020-01-01T00:00:00+00:00"
   if bad=="no-state":state.rename(job/"preserved.json")
   elif bad=="status-time":e.atomic(state,{**d.read_record(state),"updated":expired})
   elif bad=="request-time":e.atomic(request,{**d.read_record(request),"submitted":expired})
   elif bad=="mismatch":e.atomic(request,{**d.read_record(request),"args":["recover","2026-01-02"]})
   elif bad=="partial":request.write_text("{")
   elif bad=="malformed":e.atomic(request,{"args":[["create"],"bad"]})
   elif bad=="copied-state":e.atomic(state,d.read_record(self.queued(40,["recover","2026-01-01"])/"status.json"))
   with self.subTest(case=bad),mock.patch.object(d.subprocess,"run") as worker:
    self.assertEqual(d.supervise(self.base,job.name),1)
    worker.assert_not_called()
    if state.exists():self.assertEqual(d.read_record(state)["phase"],"interrupted")
    self.assertFalse((job/"stdout").exists())
 def test_inherited_receipt_protects_orphan_running(self):
  job=self.queued(50);d.status(job,"running",action="draft")
  before=(job/"status.json").read_bytes()
  with d.journal_lock(job) as receipt:
   child=subprocess.Popen([sys.executable,"-c","import time;print('ready',flush=True);time.sleep(60)"],
                          pass_fds=(receipt,),stdout=subprocess.PIPE,text=True)
  try:
   self.assertEqual(child.stdout.readline().strip(),"ready")
   self.assertEqual(d.settle(job),(75,"active"))
   with d.worker_lock(self.base) as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    d.reconcile_dispatch(self.base)
   self.assertEqual((job/"status.json").read_bytes(),before)
  finally:
   child.kill();child.wait(timeout=5);child.stdout.close()
  self.assertEqual(d.settle(job),(1,"supervisor-exited"))
  self.assertEqual(d.read_record(job/"status.json")["phase"],"interrupted")
 def test_signalled_engine_interrupted_not_replayed(self):
  job=self.queued(51)
  with mock.patch.object(d.subprocess,"run",return_value=subprocess.CompletedProcess([], -15)) as worker:
   self.assertEqual(d.supervise(self.base,job.name),1)
   self.assertEqual(len(worker.call_args.kwargs["pass_fds"]),2)
   state=d.read_record(job/"status.json")
   self.assertEqual((state["phase"],state["signal"]),("interrupted",15))
   self.assertEqual(d.supervise(self.base,job.name),1)
   worker.assert_called_once()
 def test_failure_to_spawn_settles_without_replay(self):
  with mock.patch.object(d.subprocess,"Popen",side_effect=OSError("no supervisor")):
   with self.assertRaises(OSError):d.submit(self.base,["create","Teszt"])
  job,=(self.base/".dispatch").iterdir()
  self.assertEqual(d.read_record(job/"status.json")["phase"],"interrupted")
  self.assertEqual(d.supervise(self.base,job.name),1)
 def test_journal_links_and_stale_outputs_are_never_overwritten(self):
  for n,name in enumerate(("request.json","status.json","stdout","stderr")):
   job=self.queued(60+n)
   victim=self.base/("victim-"+name)
   f=job/name
   if f.exists():f.rename(victim)
   else:victim.write_text("unchanged")
   before=victim.read_bytes()
   f.symlink_to(victim)
   with self.subTest(file=name),mock.patch.object(d.subprocess,"run") as worker:
    self.assertEqual(d.supervise(self.base,job.name),1)
    worker.assert_not_called()
    self.assertEqual(victim.read_bytes(),before)
  job=self.queued(70)
  (job/"stdout").write_text("prior output")
  self.assertEqual(d.supervise(self.base,job.name),1)
  self.assertEqual((job/"stdout").read_text(),"prior output")
 def test_submit_with_real_isolated_supervisor(self):
  command=[sys.executable,str(Path(d.__file__)),"--base",str(self.base),"create","Próba"]
  result=subprocess.run(command,capture_output=True,text=True,timeout=15)
  self.assertEqual(result.returncode,0,result.stderr)
  self.assertEqual(json.loads(result.stdout)["title"],"Próba")
  with d.worker_lock(self.base) as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   duplicate=subprocess.run(command,capture_output=True,text=True,timeout=15)
   self.assertEqual(duplicate.returncode,75)
   self.assertIn("Másik Studio-feladat",duplicate.stderr)
   self.assertEqual(duplicate.stdout,"")
  self.assertEqual(len(list(self.base.glob("20*"))),1)
 def test_mismatched_terminal_record_not_success(self):
  job=self.queued(80)
  fields=d.identity(job,["create","Teszt"])
  d.status(job,"succeeded",returncode=0,**fields)
  with self.assertRaises(ValueError):d.settle(job,["create","Másik projekt"])
  d.status(job,"failed",returncode=0,**fields)
  with self.assertRaises(ValueError):d.settle(job,["create","Teszt"])
if __name__=="__main__":unittest.main()
