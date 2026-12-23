import unittest,numpy as np
from multicam import align,RATE
class SyncTest(unittest.TestCase):
 def test_offset(self):
  rng=np.random.default_rng(42);a=rng.normal(size=RATE*20).astype(np.float32)
  b=a[2*RATE:17*RATE].copy();r=align(a,b)
  self.assertTrue(r["strongCorrelation"]);self.assertAlmostEqual(r["offsetSeconds"],2,places=3);self.assertFalse(r["verified"])
 def test_short(self): self.assertFalse(align(np.zeros(50),np.zeros(60))["verified"])
 def test_unrelated(self):
  rng=np.random.default_rng(8);r=align(rng.normal(size=RATE*10),rng.normal(size=RATE*10))
  self.assertFalse(r.get("strongCorrelation",False))
if __name__=="__main__":unittest.main()
