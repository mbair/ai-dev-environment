import unittest,tempfile,json
from types import SimpleNamespace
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
   with patch.object(m,"frame_info",return_value={}),patch.object(m,"packet_grid",return_value=256):
    self.assertEqual(m.cached(folder,"a",3),f)
    self.assertIsNone(m.cached(folder,"b",3));self.assertIsNone(m.cached(folder,"a",2))
    f.write_bytes(b"same");self.assertIsNone(m.cached(folder,"a",3))
 def test_invalid_media_with_matching_hash(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);f=folder/"bad.mp4";f.write_bytes(b"not media")
   e.atomic(folder/"manifest.json",{"key":"a","file":f.name,"frames":3,"sha256":e.digest(f)})
   self.assertIsNone(m.cached(folder,"a",3))
   self.assertEqual(f.read_bytes(),b"not media")
 def test_packet_grid_boundary_repair(self):
  packets=[{"pts":246+i*256,"dts":246+i*256,"duration":256 if i<2 else 10} for i in range(3)]
  def fake(*args,**kw):return SimpleNamespace(stdout=json.dumps({"packets":packets}).encode())
  with patch.object(e,"command",side_effect=fake):
   self.assertEqual(m.packet_grid("fake",3,strict=False),256)
   with self.assertRaises(ValueError):m.packet_grid("fake",3)
   packets[1]["dts"]=0
   with self.assertRaises(ValueError):m.packet_grid("fake",3,strict=False)
if __name__=="__main__":unittest.main()
