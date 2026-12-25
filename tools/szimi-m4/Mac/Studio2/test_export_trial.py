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
 def test_only_broken_middle_chunk_is_rebuilt_then_reused(self):
  encoded=[]
  def simulate(args,**kw):
   if "-frames:v" in args:
    encoded.append(args[-1])
    args[-1].write_bytes(b"simulated")
  with tempfile.TemporaryDirectory() as d,patch.object(e,"command",side_effect=simulate),patch.object(m,"frame_info"),patch.object(m,"packet_grid"):
   def run():
    return [m.render_chunk(Path(d),Path("input.mov"),"source",a,a+5000,300,check_inputs=lambda:None) for a in (0,5000,10000)]
   initial=run()
   self.assertEqual(len(encoded),3)
   middle=initial[1][0]
   (middle.parent/"manifest.json").write_text("["*1500+"]"*1500)
   repaired=run()
   self.assertEqual([hit for _,hit in repaired],[True,False,True])
   self.assertEqual(len(encoded),4)
   self.assertNotEqual(middle,repaired[1][0])
   self.assertEqual(middle.read_bytes(),b"simulated")
   self.assertEqual(run(),[(file,True) for file,_ in repaired])
   self.assertEqual(len(encoded),4)
 def test_damaged_cache_never_reads_special_files(self):
  import os
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d)
   pipe=folder/"pipe.mp4"
   os.mkfifo(pipe)
   manifest=folder/"manifest.json"
   with patch.object(e,"digest",side_effect=AssertionError("unexpected read")):
    for name in (pipe.name,str(pipe),"../other.mp4","bad.mp4\x00.mp4",None):
     e.atomic(manifest,{"key":"a","file":name,"frames":3,"sha256":"x"})
     self.assertIsNone(m.cached(folder,"a",3))
    for raw in ("["*1200+"]"*1200," "*17000,"null"):
     manifest.write_text(raw)
     self.assertIsNone(m.cached(folder,"a",3))
   self.assertTrue(pipe.is_fifo())
 def test_manifest_pipe_is_not_opened(self):
  import os
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d)
   os.mkfifo(folder/"manifest.json")
   with patch.object(Path,"read_text",side_effect=AssertionError("unexpected read")):
    self.assertIsNone(m.cached(folder,"a",3))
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

class ExportRestart(unittest.TestCase):
 """Use the real journal, SHA checks, chunking and cache. No encoder or real media."""
 def setUp(self):
  import trial_approval
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  base=Path(tmp.name)
  self.s=e.create(base,"Recovery test")
  self.p=e.project(base,self.s["id"])
  self.source=self.p/"sources"/"source.mp4"
  self.source.write_bytes(b"synthetic-original")
  self.sub=self.p/"work"/"caption.hu.srt"
  self.sub.write_text("1\n00:00:00,000 --> 00:00:01,000\nPróba\n",encoding="utf-8")
  preview=self.p/"work"/"preview.mp4"
  preview.write_bytes(b"review")
  def record(path,kind):
   return dict(kind=kind,verified=True,path=str(path.relative_to(self.p)),sha256=e.digest(path))
  self.s["assets"]=[dict(record(self.source,"source"),role="video",id="camera",media=[{"codec_type":"video"},{"codec_type":"audio"}])]
  self.s["revisions"]=[dict(id=1,plan=dict(asset="camera",spans=[[0,15000]]),
                            artifacts=[record(preview,"technicalPreview"),record(self.sub,"draftSubtitle")])]
  self.s["activeRevision"]=1
  trial_approval.approve(self.p,self.s,1,m.PROFILE,"confirmed")
  self.encoded=[]
  self.on_chunk=lambda:None
  self.on_mux=lambda:None
  def fake_command(args,**kw):
   if "-frames:v" in args:
    self.encoded.append(args[args.index("-ss")+1])
    self.on_chunk()
    args[-1].write_bytes(b"section")
   elif "-filter_complex" in args:
    self.on_mux()
    args[-1].write_bytes(b"trial")
   elif "-xerror" not in args:raise AssertionError(args)
  self.streams=[dict(codec_type="video",duration="15.0"),dict(codec_type="audio",duration="15.0")]
  for mocked in (patch.object(e,"command",side_effect=fake_command),
                 patch.object(m,"packet_grid",return_value=256),
                 patch.object(m,"frame_info",return_value={"streams":self.streams}),
                 patch.object(m.shutil,"disk_usage",return_value=SimpleNamespace(free=20_000_000_000))):
   mocked.start()
   self.addCleanup(mocked.stop)
 def render(self,resume_job=None):
  m.render(self.p,self.s,1,approved=True,resume_job=resume_job)
 def test_restart_after_second_chunk_and_corrupt_cache(self):
  def interrupt():
   if len(self.encoded)==2:raise KeyboardInterrupt
  self.on_chunk=interrupt
  with self.assertRaises(KeyboardInterrupt):self.render()
  self.s=e.load(self.p)
  with e.lock(self.p):self.assertTrue(e.recover_jobs(self.p,self.s))
  job=self.s["jobs"][-1]
  self.assertEqual(job["status"],"interrupted")
  self.assertFalse(self.s.get("trialExports"))
  # Same duration or file size does not prove that the approved material survived.
  saved=self.source.read_bytes()
  self.source.write_bytes(saved.upper())
  with self.assertRaisesRegex(ValueError,"forrás"):self.render(job["id"])
  self.assertEqual(len(self.encoded),2)
  self.source.write_bytes(saved)
  self.on_chunk=lambda:None
  self.encoded.clear()
  self.render(job["id"])
  self.assertEqual(self.encoded,["5.000000000","10.000000000"])
  prior=self.p/self.s["trialExports"][0]["video"]
  (prior.parent/"part-0001.mp4").write_bytes(b"corrupt")
  self.encoded.clear()
  self.render()
  self.assertEqual(self.encoded,["5.000000000"])
  self.assertEqual(prior.read_bytes(),b"trial")
  self.assertEqual(len(self.s["trialExports"]),2)
 def test_mid_chunk_camera_swap_does_not_commit_cache(self):
  def swap():
   self.source.rename(self.source.with_suffix(".original"))
   self.source.write_bytes(b"SYNTHETIC-ORIGINAL")
  self.on_chunk=swap
  with self.assertRaisesRegex(ValueError,"megváltozott"):self.render()
  self.assertEqual(len(self.encoded),1)
  self.assertEqual(list((self.p/"work/cache4k").glob("*/manifest.json")),[])
  self.assertFalse(e.load(self.p).get("trialExports"))
 def test_subtitle_replaced_during_encoding(self):
  def swap():
   self.sub.write_bytes(self.sub.read_bytes().replace(b"Pr",b"Tr"))
  self.on_mux=swap
  with self.assertRaisesRegex(ValueError,"megváltozott"):self.render()
  self.assertFalse(e.load(self.p).get("trialExports"))
 def test_unverified_subtitle_cannot_shadow_approval(self):
  old=self.sub.with_name("old.hu.srt")
  old.write_bytes(self.sub.read_bytes().replace(b"Pr",b"Tr"))
  self.s["revisions"][0]["artifacts"].insert(0,dict(kind="draftSubtitle",verified=False,
    path=str(old.relative_to(self.p)),sha256=e.digest(old)))
  self.render()
  self.assertEqual(self.s["trialExports"][0]["subtitleHash"],e.digest(self.sub))
 def test_nonfinite_duration_is_not_a_valid_sync_measurement(self):
  self.streams[1]["duration"]="NaN"
  with self.assertRaises(ValueError):self.render()
  self.assertFalse(e.load(self.p).get("trialExports"))
 def test_damaged_subtitle_copy_never_completes(self):
  def damaged(src,dest):
   dest.write_bytes(src.read_bytes().replace(b"Pr",b"Tr"))
  with patch.object(m.shutil,"copyfile",side_effect=damaged):
   with self.assertRaisesRegex(ValueError,"felirat eltér"):self.render()
  self.assertFalse(e.load(self.p).get("trialExports"))
 def test_out_of_bounds_caption_rejected_before_encoding(self):
  import trial_approval
  self.sub.write_bytes(self.sub.read_bytes().replace(b"01,000",b"15,001"))
  self.s["revisions"][0]["artifacts"][1]["sha256"]=e.digest(self.sub)
  trial_approval.approve(self.p,self.s,1,m.PROFILE,"confirmed")
  with self.assertRaisesRegex(ValueError,"túlnyúlik"):self.render()
  self.assertFalse(self.encoded)

if __name__=="__main__":unittest.main()
