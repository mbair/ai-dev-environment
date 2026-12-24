import unittest,numpy as np
from audio_ab import measure
class AudioAB(unittest.TestCase):
 def test_clipping(self):
  stats=measure(np.array([1.0,0.0,-1.0,.2],dtype=np.float32))
  self.assertEqual(stats["clippedFraction"],.5)
  self.assertEqual(stats["peakDB"],0.0)
if __name__=="__main__":unittest.main()
