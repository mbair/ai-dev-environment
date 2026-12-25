import unittest
from audio_sync import transform,overlap,restrict
class SyncTests(unittest.TestCase):
 def setUp(self):
  self.pair=dict(first="cameraA",second="cameraB",strongCorrelation=True,points=[[0,.7,.8],[5,.701,.9],[10,.702,.8]],offsetSeconds=.7,drift=.0002,maxResidualSeconds=.001)
 def test_direction(self):
  r,o=transform(self.pair,"cameraA","cameraB")
  self.assertAlmostEqual(r*10+o,10.702)
  inv,off=transform(self.pair,"cameraB","cameraA")
  self.assertAlmostEqual(inv*10.702+off,10)
  self.assertEqual(overlap(15,9,r,o),(700,9701))
 def test_weak(self):
  self.pair["points"][-1][2]=.1
  with self.assertRaises(ValueError):transform(self.pair,"cameraA","cameraB")
 def test_invalid_floats(self):
  for invalid in [float("nan"),float("inf"),-1]:
   self.pair["maxResidualSeconds"]=invalid
   with self.assertRaises(ValueError):transform(self.pair,"cameraA","cameraB")
 def test_restrict(self):
  self.assertEqual(restrict([[0,5000],[7000,12000]],(700,9701)),[[700,5000],[7000,9701]])
if __name__=="__main__":unittest.main()
