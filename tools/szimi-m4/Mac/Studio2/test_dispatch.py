import unittest,tempfile,json,fcntl,subprocess,sys
from pathlib import Path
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
  e.atomic(job/"request.json",{"args":["create","Elkülönített teszt"]})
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
   e.atomic(recover/"request.json",{"args":["recover",project["id"]]});d.status(recover,"queued",action="recover")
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
  e.atomic(job/"request.json",{"args":["create","Nem futhat"]})
  with (self.base/".studio-worker.lock").open("a") as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   self.assertEqual(d.supervise(self.base,"b"*32),75)
  self.assertEqual(json.loads((job/"status.json").read_text())["phase"],"failed")
  self.assertFalse(any(self.base.glob("20*")))
if __name__=="__main__":unittest.main()
