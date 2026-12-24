import unittest,tempfile
from pathlib import Path
from master_plan import compile_plan,filter_graph
from brand_trial import trial_plan
class MasterPlan(unittest.TestCase):
 def test_sparse_reuse(self):
  p=trial_plan(65);p["ctas"]=[840,1800,3600];plan=compile_plan(p,3900)
  self.assertEqual(plan["frames"],4560);self.assertEqual(len(plan["events"]),6);self.assertEqual(plan["uniqueClips"],4)
  cta=next(x for x in plan["events"] if x["kind"]=="cta");self.assertIsNone(cta["props"]["opening"]);self.assertIsNone(cta["props"]["closing"])
  self.assertIn("concat=n=4",filter_graph(plan));self.assertIn("NEM PUBLIKALHATO",filter_graph(plan))
 def test_shared_graphics(self):
  from branded_master_trial import verify_shared_graphics,ALPHA_PROFILE,compose_args
  import engine as e
  p=trial_plan(65);p["ctas"]=[840,1800,3600];plan=compile_plan(p,3900)
  graph=filter_graph(plan,1280,720)
  self.assertIn("scale=1280:720",graph);self.assertIn("720P ELOZETES",graph);self.assertNotIn("3840:2160",graph)
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/"graphic";f.write_bytes(b"validated");files={ev["key"]:f for ev in plan["events"]}
   review=dict(alphaAuditPassed=True,alphaProfile=ALPHA_PROFILE,graphicHashes={k:e.digest(v) for k,v in files.items()})
   verify_shared_graphics(review,files)
   args=compose_args(plan,f,f,files,f,1280,720)
   self.assertIn("h264_videotoolbox",args);self.assertIn("-allow_sw",args);self.assertIn("copy",args)
   f.write_bytes(b"changed")
   with self.assertRaises(ValueError):verify_shared_graphics(review,files)
 def test_alpha_visibility(self):
  from branded_master_trial import verify_alpha_frames,ALPHA_SAMPLE
  data=bytearray(360*ALPHA_SAMPLE);pixel=bytes([255])*ALPHA_SAMPLE
  for i in range(42,306):data[i*ALPHA_SAMPLE:(i+1)*ALPHA_SAMPLE]=pixel
  verify_alpha_frames(data,360,"cta")
  for i in range(54,94,3):data[i*ALPHA_SAMPLE:(i+1)*ALPHA_SAMPLE]=bytes(ALPHA_SAMPLE)
  with self.assertRaisesRegex(ValueError,"14 látható képkockán"):verify_alpha_frames(data,360,"cta")
  with self.assertRaises(ValueError):verify_alpha_frames(data[:-1],360,"cta")
 def test_ffmpeg_progress(self):
  from branded_master_trial import ffmpeg_count
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"log";p.write_text("frame=12\nprogress=continue\nframe=100\nprogress=end\n")
   self.assertEqual(ffmpeg_count(p,99),99)
 def test_teaser_and_reject_mismatch(self):
  p=trial_plan(65);p.update(teaser=True,hookStartFrame=2400,closing=p["closing"]+240,duration=p["duration"]+240)
  # Shift existing product/callouts away from their previous overlap for this fixture.
  p.update(opening=None,prices=[],ctas=[800,1800,3000])
  r=compile_plan(p,3900);self.assertEqual(r["base"][0]["start"],2400);self.assertEqual(r["base"][2]["start"],0)
  with self.assertRaises(ValueError):compile_plan(p,3901)
if __name__=="__main__":unittest.main()
