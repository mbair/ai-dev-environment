import json,tempfile,unittest,sys,base64,struct,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import engine as e
def png(color):
 def chunk(kind,data): return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
 return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(bytes([0,*color])))+chunk(b"IEND",b"")
class StudioTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
  self.s=e.create(self.base,"Tesztprojekt");self.p=e.project(self.base,self.s["id"])
 def tearDown(self): self.tmp.cleanup()
 def test_isolation(self):
  other=e.create(self.base,"Másik")
  self.assertNotEqual(other["id"],self.s["id"])
  self.assertEqual(e.load(self.p)["title"],"Tesztprojekt")
  for ident in ["../../etc","2026-02-31","2026-12-23-../../"]:
   with self.assertRaises(ValueError):e.project(self.base,ident)
  link=self.base/"2026-12-23-abcdef01";link.symlink_to(self.p)
  with self.assertRaises(ValueError):e.project(self.base,link.name)
 def test_atomic_schema(self):
  self.s["title"]="Javított";e.save(self.p,self.s)
  self.assertEqual(e.load(self.p)["title"],"Javított")
  self.assertEqual(json.loads((self.p/"state.previous.json").read_text())["title"],"Tesztprojekt")
  (self.p/"state.json").write_text('{"schema":999}')
  with self.assertRaises(ValueError):e.load(self.p)
 def test_import_idempotent(self):
  src=self.base/"a.png";original=png([255,0,0]);src.write_bytes(original)
  e.import_one(self.p,self.s,src)
  another=self.base/"b.png";another.write_bytes(src.read_bytes())
  e.import_one(self.p,self.s,another)
  self.assertEqual(len(self.s["assets"]),1)
  self.assertEqual(src.read_bytes(),original)
  src.write_bytes(png([0,255,0]))
  e.import_one(self.p,self.s,src);self.assertEqual(len(self.s["assets"]),2)
  self.assertEqual(len(list((self.p/"sources").iterdir())),2)
 def test_path(self):
  (self.p/"work"/"bad").symlink_to(self.base)
  with self.assertRaises(ValueError):e.child(self.p,"work/bad/test")
 def test_lock(self):
  with e.lock(self.p):
   with self.assertRaises(BlockingIOError):
    with e.lock(self.p):pass
 def test_subtitles(self):
  seg=[{"start":1,"end":2,"text":"Első."},{"start":10,"end":11,"text":"Második."}]
  spans=e.ranges(seg,12)
  self.assertEqual(spans,[[0,2450],[9650,12000]])
  s=e.captions(seg,spans)
  self.assertIn("00:00:02,800 --> 00:00:03,800",s)
 def test_exclusion(self):
  kept,removed=e.exclusion([[0,5000],[7000,10000]],4000,6000)
  self.assertEqual(kept,[[0,4000],[8000,10000]])
  self.assertEqual(removed,[[4000,5000],[7000,8000]])
  self.assertNotIn("titkos",e.captions([{"start":3,"end":5,"text":"titkos"}],kept,removed))
 def test_single_source(self):
  self.s["assets"]=[dict(id="a",role="video",verified=True,media=[{"codec_type":"audio"}]),dict(id="b",role="video",verified=True,media=[{"codec_type":"video"}])]
  with self.assertRaises(ValueError):e.selected_source(self.s)
  with self.assertRaises(ValueError):e.selected_source(self.s,"b")
  with self.assertRaises(ValueError):e.selected_source(self.s,"unknown")
  self.assertEqual(e.selected_source(self.s,"a")["id"],"a")
 def test_task(self):
  fn=lambda j:"ok"
  e.task(self.p,self.s,"test",{"a":1},fn)
  e.task(self.p,self.s,"test",{"a":1},lambda j:self.fail("duplicate"))
  self.assertEqual(len(self.s["jobs"]),1)
  with self.assertRaises(ValueError):e.task(self.p,self.s,"test",{"a":2},lambda j:(_ for _ in ()).throw(ValueError("test")))
  self.assertEqual(self.s["jobs"][-1]["status"],"failed")
if __name__=="__main__":unittest.main()
