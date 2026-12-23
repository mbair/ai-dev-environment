import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import export_trial as m
import engine as e
class ExportTrial(unittest.TestCase):
 def test_frames(self):
  spans=[[0,5033],[8000,9211],[10000,10017]]
  self.assertEqual(sum(n for a,b,n in m.chunks(spans)),round(sum(b-a for a,b in spans)*.06))
  self.assertTrue(all(b-a<=5000 for a,b,n in m.chunks(spans)))
  with self.assertRaises(ValueError):m.chunks([[2,1]])
 def test_cache_integrity(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);f=folder/"x.mp4";f.write_bytes(b"test")
   e.atomic(folder/"manifest.json",{"key":"a","file":f.name,"frames":3,"sha256":e.digest(f)})
   with patch.object(m,"frame_info",return_value={}):
    self.assertEqual(m.cached(folder,"a",3),f)
    self.assertIsNone(m.cached(folder,"b",3));self.assertIsNone(m.cached(folder,"a",2))
    f.write_bytes(b"same");self.assertIsNone(m.cached(folder,"a",3))
if __name__=="__main__":unittest.main()
