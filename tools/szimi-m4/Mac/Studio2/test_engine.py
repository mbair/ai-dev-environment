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
 def test_duplicate_import_damaged_copy(self):
  src=self.base/"source.png";orig=png([1,2,3]);src.write_bytes(orig)
  e.import_one(self.p,self.s,src)
  dst=e.child(self.p,self.s["assets"][0]["path"]);dst.write_bytes(b"damaged")
  with self.assertRaisesRegex(ValueError,"hiányzik vagy sérült"):e.import_one(self.p,self.s,src)
  self.assertEqual(src.read_bytes(),orig);self.assertEqual(dst.read_bytes(),b"damaged")
  self.assertEqual(len(self.s["assets"]),1)
 def test_batch_space_preflight_no_partial_copy(self):
  from unittest.mock import patch
  from types import SimpleNamespace
  a=self.base/"a.png";b=self.base/"b.png"
  a.write_bytes(png([1,2,3]));b.write_bytes(png([3,2,1]))
  before=(a.read_bytes(),b.read_bytes())
  # One file would fit its per-file guard, but the complete selection won't.
  with patch.object(e.shutil,"disk_usage",return_value=SimpleNamespace(free=2_000_000_000+2*a.stat().st_size)):
   with self.assertRaisesRegex(ValueError,"Kevés a szabad hely"):e.import_files(self.p,self.s,[str(a),str(b)])
  self.assertFalse(self.s["assets"]);self.assertFalse(list((self.p/"sources").iterdir()))
  self.assertEqual((a.read_bytes(),b.read_bytes()),before)
 def test_duplicate_does_not_need_new_disk_space(self):
  from unittest.mock import patch
  from types import SimpleNamespace
  a=self.base/"a.png";a.write_bytes(png([1,2,3]));e.import_one(self.p,self.s,a)
  with patch.object(e.shutil,"disk_usage",return_value=SimpleNamespace(free=0)):
   budget,hashes=e.import_budget(self.p,self.s,[a,a])
   self.assertEqual(budget["requiredBytes"],0)
   e.import_one(self.p,self.s,a,hashes[0])
  self.assertEqual(len(self.s["assets"]),1)
 def test_budget_unique_and_changed_source(self):
  a=self.base/"a.png";b=self.base/"b.png"
  a.write_bytes(png([1,2,3]));b.write_bytes(a.read_bytes())
  budget,hashes=e.import_budget(self.p,self.s,[a,b])
  self.assertEqual(budget["uniqueNew"],1);self.assertEqual(budget["copyBytes"],a.stat().st_size)
  a.write_bytes(png([2,3,4]))
  with self.assertRaisesRegex(ValueError,"megváltozott"):e.import_one(self.p,self.s,a,hashes[0])
  self.assertFalse(self.s["assets"])
 def test_recover_before_cached_task(self):
  e.task(self.p,self.s,"demo",{},lambda j:"ok")
  stale=dict(id="orphan",kind="other",inputHash="x",status="running")
  self.s["jobs"].append(stale);e.save(self.p,self.s)
  e.task(self.p,self.s,"demo",{},lambda j:self.fail("duplicate"))
  self.assertEqual(e.load(self.p)["jobs"][-1]["status"],"interrupted")
  self.assertEqual(len(self.s["jobs"]),2)
  self.assertFalse(e.recover_jobs(self.p,self.s))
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
 def test_pause_suggestions(self):
  from unittest.mock import patch
  seg=[dict(start=x,end=x+1,text=str(x)) for x in (1,10,16)]
  spans=[[500,18000]]
  pauses=e.pause_candidates(seg,18,spans)
  self.assertEqual(pauses,[dict(startMs=1950,endMs=9150),dict(startMs=10950,endMs=15150)])
  self.assertEqual(e.pause_candidates(seg,18,[[3000,9000]]),[])
  self.assertEqual(e.pause_candidates(seg[::-1],18,spans),pauses)
  self.assertIn("00:00:09,500",e.captions(seg,spans))
  plan=dict(spans=spans,excluded=[],pauses=pauses)
  state=dict(activeRevision=1,revisions=[dict(id=1,plan=plan)])
  with patch.object(e,"revise_picture") as revise:
   e.edit(self.p,state,1,1950,9150)
   new=revise.call_args.args[3]
   self.assertEqual(new["pauses"],[dict(startMs=3750,endMs=7950)])
   self.assertEqual(new["spans"],[[500,2450],[9650,18000]])
   self.assertIn("00:00:02,300",e.captions(seg,new["spans"],new["excluded"]))
   self.assertEqual(len(plan["pauses"]),2)
 def test_pause_protection(self):
  seg=[dict(start=x,end=x+1,text="teszt") for x in (1,4.99)]
  self.assertEqual(e.pause_candidates(seg,20,[[0,20000]]),[])
  with self.assertRaises(ValueError):e.pause_candidates([],20,[[0,20000]])
 def test_exclusion(self):
  kept,removed=e.exclusion([[0,5000],[7000,10000]],4000,6000)
  self.assertEqual(kept,[[0,4000],[8000,10000]])
  self.assertEqual(removed,[[4000,5000],[7000,8000]])
  self.assertNotIn("titkos",e.captions([{"start":3,"end":5,"text":"titkos"}],kept,removed))
 def test_exclusion_removes_every_source_occurrence(self):
  spans=[[4000,8000],[0,10000],[5000,7000]]
  kept,removed=e.exclusion(spans,1000,2500)
  self.assertEqual(removed,[[5000,6500]])
  self.assertEqual(kept,[[4000,5000],[6500,8000],[0,5000],[6500,10000],[6500,7000]])
  self.assertTrue(all(b<=5000 or a>=6500 for a,b in kept))
  self.assertNotIn("titkos",e.captions([{"start":5.1,"end":6.2,"text":"titkos"}],kept,removed))
 def test_exclusion_all_occurrences_minimum(self):
  with self.assertRaisesRegex(ValueError,"legalább 1 másodperc"):e.exclusion([[0,700],[0,700]],0,600)
 def test_single_source(self):
  self.s["assets"]=[dict(id="a",role="video",verified=True,media=[{"codec_type":"audio"}]),dict(id="b",role="video",verified=True,media=[{"codec_type":"video"}])]
  with self.assertRaises(ValueError):e.selected_source(self.s)
  with self.assertRaises(ValueError):e.selected_source(self.s,"b")
  with self.assertRaises(ValueError):e.selected_source(self.s,"unknown")
  self.assertEqual(e.selected_source(self.s,"a")["id"],"a")
 def test_correction_revision(self):
  folder=self.p/"revisions"/"seed";folder.mkdir()
  video=folder/"technical-preview.mp4";video.write_bytes(b"synthetic-test")
  original=folder/"transcript.json";e.atomic(original,{"segments":[{"start":1,"end":2,"text":"Hibás név"},{"start":3,"end":4,"text":"Marad"}]})
  artifact={"kind":"technicalPreview","path":str(video.relative_to(self.p)),"size":video.stat().st_size,"sha256":e.digest(video),"verified":True}
  plan={"asset":"a","spans":[[0,5000]],"excluded":[]}
  self.s["revisions"]=[dict(id=1,plan=plan,artifacts=[artifact],duration=5,transcript=str(original.relative_to(self.p)))]
  self.s["activeRevision"]=1;e.save(self.p,self.s)
  with self.assertRaises(ValueError):e.correct(self.p,self.s,1,1000,1900,"Nem pontos")
  e.correct(self.p,self.s,1,1000,2000,"Helyes név")
  new=self.s["revisions"][-1]
  self.assertEqual(self.s["activeRevision"],2)
  self.assertEqual(new["artifacts"][0],artifact)
  self.assertIn("Helyes név",e.child(self.p,new["artifacts"][1]["path"]).read_text())
  self.assertIn("Hibás név",original.read_text())
  seg=json.loads(e.child(self.p,new["transcript"]).read_text())["segments"]
  self.assertIn("Helyes név",e.captions(seg,[[0,2500]]))
  self.assertNotIn("Helyes név",e.captions(seg,[[2500,5000]]))
  with self.assertRaises(ValueError):e.correct(self.p,self.s,1,1000,2000,"Régi")
 def test_empty_exception_is_visible(self):
  def fail(_):raise StopIteration()
  with self.assertRaises(StopIteration):e.task(self.p,self.s,"demo",{},fail)
  self.assertIn("StopIteration",e.load(self.p)["jobs"][-1]["detail"])
 def test_task(self):
  fn=lambda j:"ok"
  e.task(self.p,self.s,"test",{"a":1},fn)
  e.task(self.p,self.s,"test",{"a":1},lambda j:self.fail("duplicate"))
  self.assertEqual(len(self.s["jobs"]),1)
  with self.assertRaises(ValueError):e.task(self.p,self.s,"test",{"a":2},lambda j:(_ for _ in ()).throw(ValueError("test")))
  self.assertEqual(self.s["jobs"][-1]["status"],"failed")
if __name__=="__main__":unittest.main()
