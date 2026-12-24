import tempfile,unittest
from pathlib import Path
import engine as e
import trial_approval as a
from export_trial import PROFILE

class Approval(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.base=Path(self.temp.name);self.s=e.create(self.base,"Approval-test")
  self.p=e.project(self.base,self.s["id"])
  self.source=self.p/"sources"/"source.mp4";self.source.write_bytes(b"synthetic")
  self.s["assets"]=[dict(id="a",path="sources/source.mp4",sha256=e.digest(self.source),verified=True)]
  self.artifacts=[]
  for kind in ("technicalPreview","draftSubtitle"):
   f=self.p/"work"/kind;f.write_bytes(kind.encode())
   self.artifacts.append(dict(kind=kind,path=str(f.relative_to(self.p)),sha256=e.digest(f),verified=True))
  self.s["revisions"]=[dict(id=1,plan=dict(asset="a",spans=[[0,5000]],excluded=[]),artifacts=self.artifacts)]
  self.s["activeRevision"]=1;e.save(self.p,self.s)
 def tearDown(self):self.temp.cleanup()
 def test_gate(self):
  with self.assertRaises(ValueError):a.require(self.p,self.s,1,PROFILE)
  with self.assertRaises(ValueError):a.approve(self.p,self.s,1,PROFILE,"no")
  key=a.approve(self.p,self.s,1,PROFILE,"confirmed")
  self.assertEqual(key,a.require(self.p,self.s,1,PROFILE))
  a.approve(self.p,self.s,1,PROFILE,"confirmed")
  self.assertEqual(len(self.s["approvals"]),1)
  with self.assertRaises(ValueError):a.require(self.p,self.s,1,{**PROFILE,"fps":30})
 def test_changes(self):
  a.approve(self.p,self.s,1,PROFILE,"confirmed")
  self.s["revisions"][0]["plan"]["spans"]=[[1000,6000]]
  with self.assertRaises(ValueError):a.require(self.p,self.s,1,PROFILE)
  self.s["revisions"][0]["plan"]["spans"]=[[0,5000]]
  self.source.write_bytes(b"SYNTHETIC")
  with self.assertRaises(ValueError):a.require(self.p,self.s,1,PROFILE)
 def test_subtitle_change_and_version(self):
  a.approve(self.p,self.s,1,PROFILE,"confirmed")
  self.s["activeRevision"]=2
  with self.assertRaises(ValueError):a.require(self.p,self.s,1,PROFILE)
  self.s["activeRevision"]=1
  (self.p/"work"/"draftSubtitle").write_text("new")
  with self.assertRaises(ValueError):a.require(self.p,self.s,1,PROFILE)
if __name__=="__main__":unittest.main()
