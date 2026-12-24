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
