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
 def test_silent_fixed_anchor(self):
  rng=np.random.default_rng(42);a=rng.normal(size=RATE*67).astype(np.float32)
  b=a[2*RATE:].copy();b[-5*RATE:]=0
  r=align(a,b)
  self.assertTrue(r["strongCorrelation"],r);self.assertAlmostEqual(r["offsetSeconds"],2,places=3)
  self.assertEqual(len(r["points"]),3);self.assertGreater(r["supportCount"],3)
 def test_ambiguous_periodic_signal(self):
  a=np.sin(np.arange(RATE*12)*2*np.pi*200/RATE).astype(np.float32)
  self.assertFalse(align(a,a.copy())["strongCorrelation"])
 def test_discontinuous_offset(self):
  rng=np.random.default_rng(42);a=rng.normal(size=RATE*67).astype(np.float32)
  b=a[2*RATE:].copy();b[30*RATE:-400]=a[32*RATE+400:]
  self.assertFalse(align(a,b)["strongCorrelation"])
if __name__=="__main__":unittest.main()
