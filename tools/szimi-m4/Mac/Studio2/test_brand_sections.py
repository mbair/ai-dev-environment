import unittest
from brand_sections import ranges,video_args
from master_plan import filter_graph,compile_plan
from brand_trial import trial_plan
from branded_master_trial import compose_args
from pathlib import Path

class Sections(unittest.TestCase):
 def setUp(self):
  props=trial_plan(65)
  props["ctas"]=[840,1800,3600]
  self.plan=compile_plan(props,3900)
 def test_coverage(self):
  for n in (1,599,600,601,629,630,1200,4015,5400):
   spans=list(ranges(n))
   self.assertEqual([x for a,b in spans for x in range(a,b)],list(range(n)))
   self.assertTrue(all(b-a>=30 for a,b in spans) or n<30)
  with self.assertRaises(ValueError):list(ranges(0))
 def test_crossing(self):
  graph=filter_graph(self.plan,window=(900,1200))
  self.assertIn("fps=60,trim=start_frame=60,scale=",graph)
  self.assertIn("setpts=N+0",graph)
  self.assertIn("NEM PUBLIKALHATO",graph)
  self.assertNotIn("overlay=",filter_graph(self.plan,window=(1560,1620)))
 def test_interrupted_and_corrupt(self):
  import tempfile
  from unittest.mock import patch
  import brand_sections as sections
  import export_trial
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)
   f=root/"input"
   args=compose_args(self.plan,f,f,{ev["key"]:f for ev in self.plan["events"]},f,3840,2160)
   calls=[]
   def runner(cmd,log,*rest):
    calls.append(log.name)
    if len(calls)==3:raise InterruptedError()
    cmd[-1].write_bytes(b"part")
   def run(name):
    folder=root/name;folder.mkdir()
    return sections.encode(root,folder,dict(plan=self.plan),args,f,folder/"out",lambda *_:None,runner,None)
   with patch.object(sections.e,"command"),patch.object(sections,"frame_info"),patch.object(sections,"packet_grid"),patch.object(export_trial,"frame_info"),patch.object(export_trial,"packet_grid"):
    with self.assertRaises(InterruptedError):run("first")
    result=run("second")
    self.assertEqual(result["cachedSections"],2)
    self.assertEqual(calls.count("compose-0.log"),1)
    self.assertEqual(calls.count("compose-1200.log"),2)
    (root/"second/section-0001.mp4").write_bytes(b"oops")
    before=len(calls)
    result=run("third")
    self.assertEqual(calls[before:],["compose-600.log"])
    self.assertEqual(result["cachedSections"],result["sections"]-1)
 def test_video_only(self):
  f=Path("fixture")
  args=compose_args(self.plan,f,f,{ev["key"]:f for ev in self.plan["events"]},f,3840,2160)
  part=video_args(args,self.plan,600,1200)
  self.assertEqual(part.count("-map"),1)
  self.assertEqual(part[part.index("-frames:v")+1],"600")
  self.assertEqual(part[part.index("-allow_sw")+1],"0")
  self.assertIn("-an",part)
  self.assertNotIn("-c:a",part)
if __name__=="__main__":unittest.main()
