import subprocess,unittest,tempfile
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
 def test_repeat_switch_exclusion_on_both_cameras(self):
  montage={**self.plan,"spans":[[0,3000],[0,3000],[1000,3000]]}
  with patch.object(t,"select_pair",return_value=({"sha256":"hash"},1.,0.,(0,10000))):
   switched=t.make_switch(None,None,montage,"b",1000,8000)
  self.assertEqual([x["range"] for x in switched["pictureSwitches"]],[[0,3000]])
  split=t.make_switch(None,None,switched,"a",0,1500)
  self.assertEqual([x["range"] for x in split["pictureSwitches"]],[[1500,3000]])
  kept,excluded=e.exclusion(split["spans"],1200,1800)
  self.assertEqual(excluded,[[1200,1800]])
  edited={**split,"spans":kept,"excluded":excluded,"pictureSwitches":t.retained_switches(split,kept)}
  self.assertEqual([x["range"] for x in edited["pictureSwitches"]],[[1800,3000]])
  self.assertEqual([(a,b,c) for a,b,c,*_ in t.segments(edited)],[(0,1200,"a"),(1800,3000,"b")]*2+[(1000,1200,"a"),(1800,3000,"b")])
  self.assertEqual(sum(f for a,b,f,*_ in t.frame_chunks(edited,60)),372)
  with self.assertRaisesRegex(ValueError,"kizárt"):
   t.validate(None,None,{**edited,"spans":kept+[[1500,1700]]})
  self.assertEqual(montage["spans"],[[0,3000],[0,3000],[1000,3000]])
 def test_exclusion_bounds_and_malformed_ranges(self):
  self.assertEqual(t.validate(None,None,{**self.plan,"excluded":[[5000,7000],[10000,11000]]}),{})
  for excluded in ([[4999,5001]],[[6999,7001]],[[8000,9000]],[[1,1]],[[True,12]],None,["ab"]):
   with self.subTest(excluded=excluded),self.assertRaises(ValueError):
    t.validate(None,None,{**self.plan,"excluded":excluded})
  for spans in ([],[[100,101],[900,100]],[[1,3.5]],[[1,2,3]]):
   with self.subTest(spans=spans),self.assertRaises(ValueError):
    t.validate(None,None,{**self.plan,"spans":spans})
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
 def test_short_audio_uses_retained_length_not_camera_duration(self):
  for spans in ([[0,1000]], [[0,1000],[6000,7999]], [[0,2999]]):
   self.assertNotIn("loudnorm",t.audio_graph(spans))
  self.assertIn("loudnorm",t.audio_graph([[0,1500],[6000,7500]]))
 def test_short_silence_muxes_without_invalid_samples(self):
  graph=t.audio_graph([[0,333],[500,834],[1200,1533]],60)
  result=e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-f","lavfi","-i","anullsrc=d=1",
                    "-f","lavfi","-i","anullsrc=r=48000:cl=stereo:d=2","-filter_complex",graph,
                    "-map","[a]","-c:a","aac","-f","adts","pipe:1"],capture_output=True)
  self.assertTrue(result.stdout)
  raw=e.command([e.BIN/"ffmpeg","-v","error","-f","aac","-i","pipe:0","-f","s16le","pipe:1"],
                input=result.stdout,capture_output=True).stdout
  self.assertTrue(48000 <= len(raw)//4 <= 48000+2048)
  self.assertFalse(any(raw))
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
class SilentBoundaryTest(unittest.TestCase):
 def pixels(self,inputs,vf,count):
  # Decode only a tiny synthetic raw stream. No hardware encoder or audio.
  cmd=[e.BIN/"ffmpeg","-nostdin","-v","error",*inputs,"-map","0:v:0","-an","-vf",vf,
       "-frames:v",str(count),"-pix_fmt","gray","-f","rawvideo","-"]
  data=subprocess.run(cmd,capture_output=True,check=True,timeout=10).stdout
  self.assertEqual(len(data),64*64*count)
  return list(data[::64*64])
 def test_fractional_seek_and_source_drift(self):
  inputs=["-f","lavfi","-i","color=black:size=64x64:r=30:duration=0.4"]
  prefix="drawbox=color=white:t=fill:enable='gte(n,2)',settb=AVTB,setpts=PTS+32500,"
  for ratio in (1.,1.005):
   self.assertEqual(self.pixels(inputs,prefix+t.video_filter(64,64,60,ratio,99),6),[0]*6)
  # With a slower mapped clock the 99.167 ms frame is inside the cut.
  self.assertEqual(self.pixels(inputs,prefix+t.video_filter(64,64,60,.995,99),6),[0]*4+[255]*2)
 def test_tiny_tail_keeps_only_last_valid_sample(self):
  inputs=["-f","lavfi","-i","color=black:size=64x64:r=30:duration=0.4"]
  prefix="drawbox=color=white:t=fill:enable='gte(n,1)',settb=AVTB,setpts=PTS+9000,"
  self.assertEqual(self.pixels(inputs,prefix+t.video_filter(64,64,60,1.,11),1),[0])
 def test_real_input_seek_exact_end(self):
  with tempfile.TemporaryDirectory() as d:
   source=Path(d)/"raw.mov"
   # Stream-copy literal RGB samples into a container with a precise seek clock.
   samples=b"".join(bytes([pixel])*(64*64*3) for pixel in [255,64,0]+[255]*9)
   subprocess.run([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-f","rawvideo","-framerate","30",
                   "-pixel_format","rgb24","-video_size","64x64","-i","pipe:0","-an","-c:v","copy",
                   "-video_track_timescale","90000",source],input=samples,capture_output=True,check=True,timeout=10)
   pixels=self.pixels(["-ss","0.001","-i",source],t.video_filter(64,64,60,1.,99),6)
   # The two whites at t=0 and t=100ms are both outside [1,100).
   self.assertTrue(all(62<=x<=66 for x in pixels[:2]),pixels)
   self.assertEqual(pixels[2:],[0]*4)
 def test_preview_chunk_uses_exact_filter(self):
  with tempfile.TemporaryDirectory() as d,patch.object(t,"cached_preview",return_value=Path("hit")),patch.object(t,"video_filter",wraps=t.video_filter) as vf:
   t.render_preview_chunk(Path(d),None,"source",101,200,6,1.003,.012,"ffmpeg")
   vf.assert_called_once_with(1280,720,60,1.003,99)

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
