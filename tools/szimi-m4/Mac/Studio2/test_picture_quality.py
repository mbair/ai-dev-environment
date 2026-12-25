import unittest
from unittest.mock import patch
import numpy as np
from picture_quality import metrics,preference,compare,HEIGHT,WIDTH
class PictureQualityTest(unittest.TestCase):
 def test_clipping(self):
  a=metrics(np.zeros((HEIGHT,WIDTH),np.uint8))
  b=metrics(np.full((HEIGHT,WIDTH),128,np.uint8))
  self.assertEqual(preference(a,b),"second")
  self.assertEqual(preference(b,a),"first")
  self.assertEqual(preference(b,b),"inconclusive")
 def test_alignment_and_no_automatic_choice_on_equal_frames(self):
  a={"id":"a","duration":12};b={"id":"b","duration":10}
  pair=dict(first="a",second="b",strongCorrelation=True,points=[[0,1,.8],[4,1,.8],[8,1,.8]],maxResidualSeconds=0,offsetSeconds=1,drift=0)
  with patch("picture_quality.sample",return_value=metrics(np.full((HEIGHT,WIDTH),128,np.uint8))) as call:
   r=compare("ffmpeg",a,b,"a.mp4","b.mp4",pair)
  self.assertEqual(call.call_count,6)
  self.assertIsNone(r["suggestedPicture"]);self.assertTrue(r["requiresReview"])
  for s in r["samples"]:self.assertAlmostEqual(s["referenceSeconds"]-s["alternateSeconds"],1)
  pair["strongCorrelation"]=False
  self.assertIsNone(compare("ffmpeg",a,b,"a.mp4","b.mp4",pair))
if __name__=="__main__":unittest.main()
