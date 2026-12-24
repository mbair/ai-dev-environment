import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import youtube_adapter_dry_run as y
class AdapterDryRun(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();p=Path(self.t.name)
  self.files=(p/"local.mp4",p/"local.srt",p/"local.jpg")
  self.files[0].write_bytes(b"synthetic-video")
  self.files[1].write_text("1\n00:00:00,000 --> 00:00:01,000\nPróba\n",encoding="utf-8")
  self.files[2].write_bytes(b"synthetic-image")
  self.d=dict(title="Teszt",description="00:00 Első\n00:10 Második\n00:20 Harmadik",kids=False,paid=False,synthetic=False)
 def tearDown(self):self.t.cleanup()
 def test_full_sdk_request_construction(self):
  with patch.object(y.legacy,"account",side_effect=AssertionError("No account")):
   r=y.exercise(self.files,30,self.d)
  self.assertEqual(r["calls"],["video","thumbnail","caption"])
  self.assertEqual(r["networkRequests"],0);self.assertEqual(r["publicUpdates"],0)
 def test_legacy_rejects_empty_chapters(self):
  with self.assertRaises(y.legacy.Problem):y.exercise(self.files,30,dict(self.d,description="Próba"))
 def test_required_answers_and_time(self):
  with self.assertRaises(ValueError):y.exercise(self.files,30,dict(self.d,kids=None))
  with self.assertRaises(ValueError):y.exercise(self.files,29,self.d)
 def test_state_machine_sdk_fault_matrix(self):
  import delivery_trial as trial
  import engine as e
  package=y.sdk_package(self.files,self.d)
  declarations={k:self.d[k] for k in ("kids","paid","synthetic")}
  target=y.SDKStateMachineMock.target
  approval=e.fingerprint(trial.approved_payload(package,declarations,True,target))
  checks=dict(quality4K=True,rights=True,monetization=True,adSuitability=True)
  for fault in ("auth","video","thumbnail","caption","public",None):
   with self.subTest(fault=fault):
    state={};remote={};writes=[]
    def save_state(value):writes.append(("state",dict(value)))
    def client(failure=None):return y.SDKStateMachineMock(self.files,30,self.d,remote,lambda:writes.append(("remote",dict(remote))),failure)
    def upload(c):return trial.upload(state,package,declarations,True,target,approval,c,save_state)
    with self.assertRaises(ValueError):trial.upload(state,package,declarations,True,target,"wrong",client(),save_state)
    self.assertFalse(writes)
    if fault in ("auth","video","thumbnail","caption"):
     with self.assertRaises((trial.Uncertain,RuntimeError)):upload(client(fault))
     if fault in ("video","caption"):trial.reconcile(state,client(),save_state)
    upload(client());upload(client())
    self.assertEqual(state["phase"],"private")
    self.assertEqual(remote["calls"].count("video"),1)
    self.assertEqual(remote["calls"].count("caption"),1)
    self.assertEqual(remote["calls"].count("thumbnail"),2 if fault=="thumbnail" else 1)
    self.assertNotIn("public",remote["calls"])
    confirmation=e.fingerprint(dict(key=state["key"],video=state["video"],target=target,manual=checks))
    if fault=="public":
     with self.assertRaises(trial.Uncertain):trial.publish(state,target,confirmation,checks,client("public"),save_state)
     trial.reconcile(state,client(),save_state)
    else:trial.publish(state,target,confirmation,checks,client(),save_state)
    self.assertEqual(remote["calls"].count("public"),1)
    self.assertEqual(state["phase"],"public")
 def test_changed_media_before_write(self):
  import engine as e
  import delivery_trial as trial
  package=y.sdk_package(self.files,self.d);self.files[0].write_bytes(b"changed")
  d={k:self.d[k] for k in ("kids","paid","synthetic")}
  remote={};client=y.SDKStateMachineMock(self.files,30,self.d,remote,lambda:None)
  approval=e.fingerprint(trial.approved_payload(package,d,True,client.target))
  state={};writes=[]
  with self.assertRaisesRegex(ValueError,"Megváltozott"):
   trial.upload(state,package,d,True,client.target,approval,client,lambda _:writes.append(1))
  self.assertFalse(remote);self.assertFalse(state);self.assertFalse(writes)
 def test_no_transport(self):
  with self.assertRaises(AssertionError):y.DeniedHTTP().request("never")
if __name__=="__main__":unittest.main()
