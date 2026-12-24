import unittest,tempfile
from pathlib import Path
import engine as e
from unittest.mock import patch
import picture_timeline as t
class TimelineTest(unittest.TestCase):
 def setUp(self):
  self.plan={"asset":"a","spans":[[0,5000],[7000,10000]],"alignedAudio":{"asset":"audio"}}
 def test_source_mapping(self):
  with patch.object(t,"select_pair",return_value=({"sha256":"hash"},1.,.45,(450,10000))):
   plan=t.make_switch(None,None,self.plan,"b",4000,6000)
  self.assertEqual(list(t.segments(plan)),[(0,4000,"a",1.,0.),(4000,5000,"b",1.,.45),(7000,8000,"b",1.,.45),(8000,10000,"a",1.,0.)])
  self.assertEqual(plan["alignedAudio"],self.plan["alignedAudio"])
  self.assertEqual(sum(r[2] for r in t.frame_chunks(plan,60)),480)
  self.assertAlmostEqual(t.mapped_seconds(7000,1,.45),6.55)
  restored=t.make_switch(None,None,plan,"a",4500,5500)
  self.assertEqual([x["range"] for x in restored["pictureSwitches"]],[[4000,4500],[7500,8000]])
  self.assertEqual(restored["spans"],self.plan["spans"])
 def test_outside_overlap(self):
  with patch.object(t,"select_pair",return_value=({"sha256":"hash"},1.,.45,(450,10000))):
   with self.assertRaises(ValueError):t.make_switch(None,None,self.plan,"b",0,2000)
 def test_edit_no_reappearing_excluded_picture(self):
  with patch.object(t,"select_pair",return_value=({"sha256":"hash"},1.,0.,(0,10000))):
   plan=t.make_switch(None,None,self.plan,"b",1000,4000)
  plan["spans"]=[[0,1500],[3500,5000],[7000,10000]]
  self.assertEqual([(a,b) for a,b,c,_,_ in t.segments(plan) if c=="b"],[(1000,1500),(3500,4000)])
 def test_prune_removed_camera_decisions(self):
  with patch.object(t,"select_pair",return_value=({"sha256":"hash"},1.,0.,(0,10000))):
   plan=t.make_switch(None,None,self.plan,"b",1000,4000)
  self.assertEqual(t.retained_switches(plan,[[0,1000],[4000,5000]]),[])
  kept=t.retained_switches(plan,[[0,1500],[3500,5000],[0,1500]])
  self.assertEqual([x["range"] for x in kept],[[1000,1500],[3500,4000]])
  self.assertEqual(plan["pictureSwitches"][0]["range"],[1000,4000])
 def test_verified_alternative_bytes_and_bounds(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);file=p/"alt.mp4";file.write_bytes(b"fixture")
   a=dict(id="b",sha256=e.digest(file),duration=10,path="alt.mp4",role="video",verified=True)
   plan={**self.plan,"pictureSwitches":[dict(range=[1000,2000],asset="b",sha256=a["sha256"],ratio=1.,offset=0.,coverage=[0,10000])]}
   self.assertEqual(t.validate(p,{"assets":[a]},plan),{"b":a})
   file.write_bytes(b"changed")
   with self.assertRaises(ValueError):t.validate(p,{"assets":[a]},plan)
 def test_audio_timeline_not_split_by_camera(self):
  graph=t.audio_graph(self.plan["spans"])
  self.assertIn("atrim=start=0.0:end=5.0",graph)
  self.assertIn("atrim=start=7.0:end=10.0",graph)
  self.assertIn("concat=n=2:v=0:a=1",graph)
  self.assertIn("atrim=end_sample=384000,asetpts=N/SR/TB",graph)
  self.assertIn("atrim=end_sample=1272800",t.audio_graph([[38490,65000]],1591))
  self.assertNotIn("apad",graph)
 def test_continuous_short_tail_stays_in_previous_chunk(self):
  plan={"asset":"a","spans":[[0,75054]]}
  chunks=list(t.frame_chunks(plan,60))
  self.assertEqual(len(chunks),15)
  self.assertEqual(chunks[-1][:3],(70000,75054,303))
  self.assertEqual(sum(r[2] for r in chunks),4503)
  # Never merge across a separately chosen camera or source interval.
  cut={"asset":"a","spans":[[0,5000],[75000,75054]]}
  self.assertEqual([(a,b) for a,b,*_ in t.frame_chunks(cut,60)],[(0,5000),(75000,75054)])
 def test_drift_frame_counts(self):
  with patch.object(t,"select_pair",return_value=({"sha256":"hash"},1.002,-.45,(0,10000))):
   plan=t.make_switch(None,None,self.plan,"b",2001,4999)
  self.assertEqual(sum(r[2] for r in t.frame_chunks(plan,60)),480)
  self.assertEqual(sum(r[2] for r in t.frame_chunks(plan,30)),240)
  self.assertAlmostEqual(t.mapped_seconds(2001,1.002,-.45),2.451/1.002)
class PreviewCacheTest(unittest.TestCase):
 def test_invalid_cache_preserved(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);folder=p/"cache";folder.mkdir()
   f=folder/"part-a.mp4";f.write_bytes(b"fixture")
   e.atomic(folder/"manifest.json",dict(key="key",frames=60,file=f.name,sha256=e.digest(f)))
   with patch.object(t,"preview_chunk_info",return_value={}):
    self.assertEqual(t.cached_preview(p,folder,"key",60),f)
    self.assertIsNone(t.cached_preview(p,folder,"other",60))
   with patch.object(t,"preview_chunk_info",side_effect=ValueError("not video")):
    self.assertIsNone(t.cached_preview(p,folder,"key",60))
   self.assertEqual(f.read_bytes(),b"fixture")
   f.write_bytes(b"damaged")
   with patch.object(t,"preview_chunk_info",return_value={}):
    self.assertIsNone(t.cached_preview(p,folder,"key",60))
   self.assertEqual(f.read_bytes(),b"damaged")
if __name__=="__main__":unittest.main()
