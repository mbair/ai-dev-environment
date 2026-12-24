import unittest,tempfile,json,fcntl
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
 def test_busy(self):
  job=d.directory(self.base,"b"*32);job.mkdir()
  e.atomic(job/"request.json",{"args":["create","Nem futhat"]})
  with (self.base/".studio-worker.lock").open("a") as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   self.assertEqual(d.supervise(self.base,"b"*32),75)
  self.assertEqual(json.loads((job/"status.json").read_text())["phase"],"failed")
  self.assertFalse(any(self.base.glob("20*")))
if __name__=="__main__":unittest.main()
