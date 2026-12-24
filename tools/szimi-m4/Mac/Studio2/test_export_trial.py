import unittest,tempfile,json
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
import export_trial as m
import engine as e
class ExportTrial(unittest.TestCase):
 def test_schema_persisted_before_export_work(self):
  with tempfile.TemporaryDirectory() as d:
   s=e.create(Path(d),"Schema")
   p=e.project(Path(d),s["id"])
   for kind in ("export-trial","approved-export-trial","brand-master-trial"):
    for profile in (m.PROFILE,{},None,{"schema":"2"}):
     request={"revision":1,"profile":profile}
     def work(job):
      saved=e.load(p)["jobs"][-1]
      self.assertEqual(saved,job)
      self.assertEqual(saved.get("exportSchema"),m.PROFILE["schema"] if profile==m.PROFILE else None)
      self.assertEqual(saved["exportFingerprint"],e.fingerprint(request))
      return "OK"
     e.task(p,s,kind,dict(request=request),work)
 def test_profile_required_for_branding_body(self):
  import branded_master_trial as branded
  s=dict(activeRevision=1,revisions=[dict(id=1)],brandProposals=[dict(revision=1,key="k",evidenceHash=e.fingerprint([]))],
         brandReviews=[dict(revision=1,key="k",alphaAuditPassed=True)])
  with patch.object(branded,"require",return_value="key"),patch.object(branded,"current",return_value=[]):
   for extra in ({},{"exportSchema":1}):
    s["trialExports"]=[dict(revision=1,approval="key",**extra)]
    with self.assertRaisesRegex(ValueError,"4K-próba szükséges"):branded.exact_review(None,s,1)
 def test_resume_identity(self):
  request=dict(revision=3,approval="approved",plan={"spans":[[0,3000]]},profile=m.PROFILE)
  job=dict(id="j",projectID="p",kind="approved-export-trial",status="interrupted",exportRevision=3,exportFingerprint=e.fingerprint(request))
  state=dict(id="p",jobs=[job])
  m.check_resume(state,"j",job["kind"],request)
  for change in ({"approval":None},{"revision":4},{"profile":{}},{"plan":{}}):
   with self.assertRaises(ValueError):m.check_resume(state,"j",job["kind"],{**request,**change})
  for change in ({"id":"other"},{"projectID":"other"},{"kind":"export-trial"},{"status":"succeeded"},{"exportFingerprint":None}):
   with self.assertRaises(ValueError):m.check_resume(dict(id="p",jobs=[{**job,**change}]),"j",job["kind"],request)
 def test_strict_filter_invalidates_chunk_and_prior_approval(self):
  import picture_timeline as t
  self.assertEqual(m.PROFILE["schema"],2)
  with tempfile.TemporaryDirectory() as d,patch.object(m,"cached",return_value=Path("hit")) as cached:
   def key():
    m.render_chunk(Path(d),None,"source",101,200,6,1.003,.012)
    return cached.call_args.args[1]
   with patch.object(t,"video_filter",wraps=t.video_filter) as vf:
    actual=key()
    vf.assert_called_once_with(3840,2160,60,1.003,99)
   with patch.object(t,"video_filter",return_value="different-filter"):
    self.assertNotEqual(key(),actual)
  request=dict(revision=1,profile=m.PROFILE)
  old={**request,"profile":{**m.PROFILE,"schema":1}}
  job=dict(id="j",projectID="p",kind="approved-export-trial",status="interrupted",exportRevision=1,exportFingerprint=e.fingerprint(old))
  with self.assertRaises(ValueError):m.check_resume({"jobs":[job],"id":"p"},"j",job["kind"],request)
 def test_frames(self):
  spans=[[0,5033],[8000,9211],[10000,10017]]
  self.assertEqual(sum(n for a,b,n in m.chunks(spans)),round(sum(b-a for a,b in spans)*.06))
  self.assertTrue(all(b-a<=5000 for a,b,n in m.chunks(spans)))
  with self.assertRaises(ValueError):m.chunks([[2,1]])
 def test_cache_integrity(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);f=folder/"x.mp4";f.write_bytes(b"test")
   e.atomic(folder/"manifest.json",{"key":"a","file":f.name,"frames":3,"sha256":e.digest(f)})
   with patch.object(m,"frame_info",return_value={}),patch.object(m,"packet_grid",return_value=256):
    self.assertEqual(m.cached(folder,"a",3),f)
    self.assertIsNone(m.cached(folder,"b",3));self.assertIsNone(m.cached(folder,"a",2))
    f.write_bytes(b"same");self.assertIsNone(m.cached(folder,"a",3))
 def test_invalid_media_with_matching_hash(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);f=folder/"bad.mp4";f.write_bytes(b"not media")
   e.atomic(folder/"manifest.json",{"key":"a","file":f.name,"frames":3,"sha256":e.digest(f)})
   self.assertIsNone(m.cached(folder,"a",3))
   self.assertEqual(f.read_bytes(),b"not media")
 def test_packet_grid_boundary_repair(self):
  packets=[{"pts":246+i*256,"dts":246+i*256,"duration":256 if i<2 else 10} for i in range(3)]
  def fake(*args,**kw):return SimpleNamespace(stdout=json.dumps({"packets":packets}).encode())
  with patch.object(e,"command",side_effect=fake):
   self.assertEqual(m.packet_grid("fake",3,strict=False),256)
   with self.assertRaises(ValueError):m.packet_grid("fake",3)
   packets[1]["dts"]=0
   with self.assertRaises(ValueError):m.packet_grid("fake",3,strict=False)
if __name__=="__main__":unittest.main()
