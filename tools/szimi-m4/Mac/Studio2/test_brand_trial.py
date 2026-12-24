import unittest
from brand_trial import trial_plan,shift_srt
class BrandTrial(unittest.TestCase):
 def test_bounded(self):
  with self.assertRaises(ValueError):trial_plan(20)
  with self.assertRaises(ValueError):trial_plan(100)
  p=trial_plan(65);self.assertEqual(len(p["ctas"]),3);self.assertEqual(p["overhead"],[]);self.assertEqual(p["duration"],76*60)
 def test_subtitles(self):
  s,c=shift_srt("1\n00:00:03,000 --> 00:00:04,500\nMinta\n\n2\n00:00:05,000 --> 00:00:06,000\nMásik\n")
  self.assertEqual(c,1);self.assertIn("00:00:03,000 --> 00:00:04,000",s);self.assertIn("00:00:10,000 --> 00:00:11,000",s)
if __name__=="__main__":unittest.main()
