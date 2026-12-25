import json,tempfile,unittest,sys,base64,struct,zlib,uuid
from pathlib import Path
from unittest.mock import patch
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
 def seed_process(self,*audio,photo=False):
  self.s["assets"]=[dict(id=str(n),role="video",verified=True,media=[dict(codec_type="audio")] if sound else []) for n,sound in enumerate(audio)]
  if photo:
   src=self.p/"sources"/"test.png";src.write_bytes(png([1,2,3]))
   self.s["assets"].append(dict(id="test",role="receiptCandidate",verified=True,path="sources/test.png",sha256=e.digest(src)))
  self.s["jobs"]=[dict(kind="import",status="succeeded",inputHash="seed")]
  e.save(self.p,self.s)
 def test_process_manual_and_automatic_routes(self):
  import dispatch
  for mode in ("prepare","process","import"):
   self.seed_process(True,photo=True)
   args=[mode,self.p.name]+(["sample.mov"] if mode!="process" else [])
   self.assertEqual(dispatch.check(args),args)
   order=[]
   with patch.object(sys,"argv",["engine","--base",str(self.base),*args]), \
        patch.object(e,"import_files",side_effect=lambda *a:order.append("copy")), \
        patch("receipts.scan",side_effect=lambda *a,explicit:order.append("fresh" if explicit else "resume")), \
        patch.object(e,"draft",side_effect=lambda *a:order.append("draft")):
    e.main()
   self.assertEqual(order,{"prepare":["copy","resume","draft"],"import":["copy"],"process":["resume","draft"]}[mode])
 def test_process_requires_finished_import(self):
  with self.assertRaisesRegex(ValueError,"importáld"):e.process(self.p,self.s)
  self.seed_process(True,photo=True)
  for status in ("queued","running","interrupted","failed"):
   self.s["jobs"].append(dict(kind="import",status=status))
   with patch("receipts.scan") as scan,patch.object(e,"draft") as draft:
    with self.assertRaisesRegex(ValueError,"félbemaradt"):e.process(self.p,self.s)
    scan.assert_not_called();draft.assert_not_called()
  self.seed_process(True)
  self.s["assets"][0]["verified"]=False
  with self.assertRaisesRegex(ValueError,"ellenőrizetlen"):e.process(self.p,self.s)
 def test_process_multi_stops_before_draft(self):
  self.seed_process(True,False,True)
  with patch.object(e,"analyze") as analyze,patch.object(e,"draft") as draft:
   e.process(self.p,self.s)
   analyze.assert_called_once();draft.assert_not_called()
   self.s["activeRevision"]=1
   e.process(self.p,self.s)
   analyze.assert_called_once();draft.assert_not_called()
 def test_process_audio_required(self):
  for tracks in ((False,),(False,False),(False,True)):
   self.seed_process(*tracks)
   with self.assertRaisesRegex(ValueError,"hang"):e.process(self.p,self.s)
   job=e.load(self.p)["jobs"][-1]
   self.assertEqual(job["kind"],"draft" if len(tracks)==1 else "analysis")
   self.assertEqual(job["status"],"failed")
   self.assertFalse(self.s["revisions"])
 def test_process_partial_ocr_preserved(self):
  import io,contextlib
  for tracks,revision in [((True,),None),((True,),1),((),None)]:
   self.seed_process(*tracks,photo=True)
   self.s["activeRevision"]=revision
   with patch.object(e,"command") as ocr,patch.object(e,"draft") as draft,contextlib.redirect_stderr(io.StringIO()):
    ocr.return_value.stdout=b""
    if tracks and revision is None:
     e.process(self.p,self.s)
     draft.assert_called_once()
    else:
     with self.assertRaisesRegex(ValueError,"olvasatlan"):e.process(self.p,self.s)
     draft.assert_not_called()
   state=e.load(self.p)
   self.assertEqual(state["activeRevision"],revision)
   self.assertEqual(state["jobs"][-1]["status"],"failed")
   self.assertEqual(state["receiptScan"]["assets"],["test"])
 def test_process_holds_model_lock(self):
  import fcntl
  self.seed_process(True)
  with (self.p.parent/".model.lock").open("a") as lock,patch.object(e,"draft") as draft:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   with self.assertRaises(BlockingIOError):e.process(self.p,self.s)
   draft.assert_not_called()
 def test_new_video_invalidates_pair_only_once(self):
  src=self.base/"clip.mov";src.write_bytes(b"synthetic-video")
  self.s.update(activeRevision=3,analysis={"path":"old"},audioAB={"analysis":"old"})
  with patch.object(e,"probe",return_value=dict(streams=[dict(codec_type="video")])),patch.object(e,"check_media",return_value=3):
   e.import_one(self.p,self.s,src)
   self.assertIsNone(self.s["activeRevision"])
   self.assertNotIn("analysis",self.s);self.assertNotIn("audioAB",self.s)
   self.s.update(activeRevision=4,analysis={"path":"new"},audioAB={"analysis":"new"})
   e.import_one(self.p,self.s,src)
   self.assertEqual(self.s["activeRevision"],4)
   self.assertEqual(self.s["analysis"]["path"],"new")
   self.assertEqual(self.s["audioAB"]["analysis"],"new")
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
 def test_batch_private_identity_at_start(self):
  from unittest.mock import patch
  import hashlib,unicodedata
  # The Studio URL may reach Python in its decomposed macOS spelling.
  a=str(self.base/"Őszi vásárlás.png");b=str(self.base/"2.png")
  submitted=[unicodedata.normalize("NFD",a),b,b]
  def token(path):
   return hashlib.sha256((self.s["id"]+"\0"+path).encode("utf-8")).hexdigest()
  expected=hashlib.sha256("\n".join(map(token,[a,b,b])).encode("utf-8")).hexdigest()
  self.assertEqual(e._input_key(self.s["id"],submitted[0]),token(a))
  self.assertNotEqual(e._input_key("other",a),token(a))
  def reject(*args,**kwargs):
   job=e.load(self.p)["jobs"][-1]
   self.assertEqual(job["status"],"running")
   self.assertEqual(job["selectionHash"],expected)
   self.assertEqual(job["importedInputs"],{})
   raise ValueError("Nincs hely.")
  with patch.object(e,"import_budget",side_effect=reject):
   with self.assertRaisesRegex(ValueError,"Nincs hely"):e.import_files(self.p,self.s,submitted)
  failed=e.load(self.p)["jobs"][-1]
  self.assertEqual(failed["importedInputs"],{})
  self.assertNotIn(str(self.base),json.dumps(failed))
 def test_partial_import_receipts_for_distinct_paths_and_duplicate_bytes(self):
  from unittest.mock import patch
  first,duplicate,failed=[self.base/name for name in ("a.png","b.png","c.png")]
  first.write_bytes(png([1,2,3]));duplicate.write_bytes(first.read_bytes());failed.write_bytes(png([3,2,1]))
  paths=list(map(str,[first,duplicate,failed]))
  expected={e._input_key(self.s["id"],path):e.digest(first) for path in paths[:2]}
  copy=e._copy_for_import
  def interrupted(src,clone_source,tmp):
   if src==failed:
    # Both previous receipts must be on disk before processing this input.
    self.assertEqual(e.load(self.p)["jobs"][-1]["importedInputs"],expected)
    tmp.write_bytes(b"corrupt")
   else:copy(src,clone_source,tmp)
  with patch.object(e,"_copy_for_import",side_effect=interrupted):
   with self.assertRaisesRegex(ValueError,"másolási hiba"):e.import_files(self.p,self.s,paths)
  saved=e.load(self.p)
  self.assertEqual(len(saved["assets"]),1)
  self.assertEqual(saved["jobs"][-1]["status"],"failed")
  self.assertEqual(saved["jobs"][-1]["importedInputs"],expected)
  self.assertNotIn(str(self.base),json.dumps(saved))
  e.import_files(self.p,saved,[str(failed)])
  later=e.load(self.p)["jobs"]
  self.assertEqual(later[0]["importedInputs"],expected)
  self.assertNotEqual(later[0]["selectionHash"],later[1]["selectionHash"])
  self.assertEqual(later[1]["importedInputs"],{e._input_key(self.s["id"],failed):e.digest(failed)})
 def test_import_interrupt_preserves_atomic_receipt(self):
  from unittest.mock import patch
  src=self.base/"eredeti.png";src.write_bytes(png([10,20,30]))
  expected={e._input_key(self.s["id"],src):e.digest(src)}
  original=e.import_one
  def stop(*args,**kwargs):
   original(*args,**kwargs)
   raise KeyboardInterrupt
  for _ in range(2): # a new asset, then the previously imported duplicate
   with patch.object(e,"import_one",side_effect=stop):
    with self.assertRaises(KeyboardInterrupt):e.import_files(self.p,self.s,[str(src)])
   self.s=e.load(self.p)
   self.assertEqual(len(self.s["assets"]),1)
   self.assertEqual(self.s["jobs"][-1]["status"],"running")
   self.assertTrue(e.recover_jobs(self.p,self.s))
   job=e.load(self.p)["jobs"][-1]
   self.assertEqual(job["status"],"interrupted")
   self.assertEqual(job["importedInputs"],expected)
  self.s["assets"][0]["verified"]=False
  with self.assertRaises(ValueError):e.import_files(self.p,self.s,[str(src)])
  self.assertEqual(e.load(self.p)["jobs"][-1]["importedInputs"],{})
 def sibling_original(self):
  project=e.create(self.base,"Forrás")
  folder=e.project(self.base,project["id"])
  source=self.base/"Őszi vásárlás.PNG"
  source.write_bytes(png([1,2,3]))
  e.import_one(folder,project,source)
  return folder,project,e.child(folder,project["assets"][0]["path"])
 def test_studio_source_import_separate_and_named(self):
  from unittest.mock import patch
  folder,state,path=self.sibling_original()
  original=path.read_bytes()
  before=(folder/"state.json").read_bytes()
  budget,hashes=e.import_budget(self.p,self.s,[path])
  self.assertEqual(budget["copyBytes"],len(original))
  self.assertEqual(budget["requiredBytes"],2_000_000_000+len(original)*2)
  with patch.object(e,"_clonefile",wraps=e._clonefile) as clone:
   e.import_one(self.p,self.s,path,hashes[0])
   clone.assert_called_once()
   self.assertEqual(clone.call_args.args[0],path)
  item=e.load(self.p)["assets"][0]
  self.assertEqual(item["name"],"Őszi vásárlás.PNG")
  copy=e.child(self.p,item["path"])
  self.assertEqual(copy.read_bytes(),original)
  self.assertFalse(copy.samefile(path))
  self.assertEqual((copy.stat().st_nlink,path.stat().st_nlink),(1,1))
  copy.write_bytes(png([3,2,1]))
  self.assertEqual(path.read_bytes(),original)
  self.assertEqual((folder/"state.json").read_bytes(),before)
 @unittest.skipUnless(sys.platform=="darwin","Darwin clonefile")
 def test_native_legacy_clone(self):
  from unittest.mock import patch
  base=self.base.resolve()
  path=base/"Videok/2026-01-02/03-Blokkok/dm/IMG_1080.PNG"
  path.parent.mkdir(parents=True)
  original=png([1,2,3])
  path.write_bytes(original)
  candidate=base/"trial.png"
  if not e._clonefile(path,candidate):self.skipTest("A tesztkötet nem támogatja a klónozást.")
  self.assertFalse(candidate.samefile(path))
  with patch.object(e,"ROOT",base),patch.object(e.shutil,"copyfileobj",side_effect=AssertionError("Nem klónozott")):
   e.import_files(self.p,self.s,[str(path)])
  item=e.load(self.p)["assets"][0]
  copy=e.child(self.p,item["path"])
  self.assertEqual(item["name"],path.name)
  self.assertFalse(copy.samefile(path))
  self.assertEqual(copy.stat().st_mode & 0o777,0o600)
  path.write_bytes(png([3,2,1]))
  self.assertEqual(copy.read_bytes(),original)
 def test_clone_unsupported_copy_fallback(self):
  from unittest.mock import patch
  _,_,path=self.sibling_original()
  with patch.object(e,"_clonefile",return_value=False) as clone,patch.object(e.shutil,"copyfileobj",wraps=e.shutil.copyfileobj) as copy:
   e.import_one(self.p,self.s,path)
   clone.assert_called_once();copy.assert_called_once()
  dst=e.child(self.p,self.s["assets"][0]["path"])
  self.assertFalse(dst.samefile(path))
  self.assertEqual(e.digest(dst),e.digest(path))
 def test_clone_scope(self):
  from unittest.mock import patch
  base=self.base.resolve()
  with patch.object(e,"ROOT",base):
   for name in ("Videok/2026-01-02/01-Szembol","Videok/2026-01-02/01-Olympus","Videok/2026-01-02/02-Felulrol","Videok/2026-01-02/03-Blokkok"):
    path=base/name/"a.PNG"
    path.parent.mkdir(parents=True);path.write_bytes(png([1,2,3]))
    self.assertEqual(e._studio_source(self.p,path,e.digest(path),path.stat().st_size),(path,path.name))
   for folder in (base/"DCIM",base/"Videok/2026-01-02/04-Elozetes",self.p/"sources",self.p/"work"):
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/"a.PNG";file.write_bytes(png([1,2,3]))
    self.assertEqual(e._studio_source(self.p,file,e.digest(file),file.stat().st_size),(None,file.name))
   link=base/"Videok/2026-01-02/03-Blokkok/dm"
   link.symlink_to(base/"DCIM",target_is_directory=True)
   self.assertEqual(e._studio_source(self.p,link/"a.PNG",e.digest(path),path.stat().st_size),(None,"a.PNG"))
 def test_sibling_name_metadata_fails_closed(self):
  folder,state,path=self.sibling_original()
  h=e.digest(path);size=path.stat().st_size
  row=state["assets"][0]
  for changes in (dict(path="./"+row["path"]),dict(path="sources/other.png"),dict(sha256="wrong"),dict(id="wrong"),
                  dict(size=size+1),dict(verified=1),dict(name="../other.PNG"),dict(name="dir\\a.PNG"),
                  dict(name=".hidden.png"),dict(name="a.mov"),dict(name="a\n.png"),dict(name="a\x00.png"),
                  dict(name="x"*256+".png"),dict(name=1),dict(name="a:b.PNG")):
   with self.subTest(changes=changes):
    e.atomic(folder/"state.json",dict(state,assets=[dict(row,**changes)]))
    self.assertEqual(e._studio_source(self.p,path,h,size),(path,path.name))
  e.atomic(folder/"state.json",dict(state,assets=[row,row]))
  self.assertEqual(e._studio_source(self.p,path,h,size),(path,path.name))
  (folder/"state.json").rename(folder/"moved.json")
  (folder/"state.json").symlink_to(folder/"moved.json")
  self.assertEqual(e._studio_source(self.p,path,h,size),(path,path.name))
 def test_clone_rechecks_bytes_and_refuses_existing_destination(self):
  from unittest.mock import patch
  _,_,path=self.sibling_original()
  original=path.read_bytes()
  def corrupt(src,tmp):
   tmp.write_bytes(png([3,2,1]));return True
  with patch.object(e,"_clonefile",side_effect=corrupt):
   with self.assertRaisesRegex(ValueError,"másolási hiba"):e.import_one(self.p,self.s,path)
  self.assertEqual(list((self.p/"sources").iterdir()),[])
  self.assertFalse(self.s["assets"])
  dst=self.p/"sources"/path.name
  dst.write_bytes(b"untouched")
  with self.assertRaises(ValueError):e.import_one(self.p,self.s,path)
  self.assertEqual(dst.read_bytes(),b"untouched")
  self.assertEqual(path.read_bytes(),original)
 def test_install_copy_exclusive_and_retry_after_interruption(self):
  from unittest.mock import patch
  _,_,path=self.sibling_original()
  target=self.p/"sources"/path.name
  other=self.p/"work"/"other.png"
  other.write_bytes(b"untouched")
  with self.assertRaises(FileExistsError):e._install_copy(other,path)
  self.assertEqual(other.read_bytes(),b"untouched")
  install=e._install_copy
  def interrupted(tmp,dst):
   install(tmp,dst)
   raise InterruptedError()
  with patch.object(e,"_install_copy",side_effect=interrupted):
   with self.assertRaises(InterruptedError):e.import_one(self.p,self.s,path)
  self.assertFalse(self.s["assets"])
  self.assertEqual(target.stat().st_nlink,1)
  self.assertFalse(target.samefile(path))
  with patch.object(e,"_copy_for_import",side_effect=AssertionError("Nem kell új másolat")):
   e.import_one(self.p,self.s,path)
  self.assertEqual(len(self.s["assets"]),1)
  self.assertEqual(e.digest(target),e.digest(path))
 def test_clone_rejects_shared_inode(self):
  from unittest.mock import patch
  _,_,path=self.sibling_original()
  mode=path.stat().st_mode
  def shared(src,tmp):
   tmp.hardlink_to(src);return True
  with patch.object(e,"_clonefile",side_effect=shared):
   with self.assertRaisesRegex(ValueError,"önálló másolat"):e.import_one(self.p,self.s,path)
  self.assertEqual(path.stat().st_nlink,1)
  self.assertEqual(path.stat().st_mode,mode)
  self.assertFalse(self.s["assets"])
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
 def usb_fixture(self):
  token=lambda:str(uuid.uuid4()).upper()
  session,attempt,item="usb-"+token(),"attempt-"+token(),token()
  folder=self.p/"work"/session/attempt/item
  folder.mkdir(parents=True)
  source=folder/"IMG_0042.PNG"
  source.write_bytes(png([1,2,3]))
  marker=folder/".studio-usb-v1.json"
  receipt=dict(project=self.p.name,session=session,attempt=attempt,item=item,name=source.name,
               bytes=source.stat().st_size,sha256=base64.b64encode(bytes.fromhex(e.digest(source))).decode(),
               position=1,total=2)
  marker.write_text(json.dumps(receipt))
  return source,marker,receipt
 def test_usb_import_with_ordinary_sd_selection(self):
  usb,marker,_=self.usb_fixture()
  sd=self.base/"DCIM"/"100OLYMP"/"P1010001.PNG"
  sd.parent.mkdir(parents=True)
  sd.write_bytes(png([9,8,7]))
  originals=[f.read_bytes() for f in (usb,marker,sd)]
  e.import_files(self.p,self.s,list(map(str,(usb,sd,usb))))
  self.assertEqual({a["sha256"] for a in self.s["assets"]},{e.digest(usb),e.digest(sd)})
  self.assertEqual([f.read_bytes() for f in (usb,marker,sd)],originals)
 def test_usb_same_size_change_blocks_whole_batch_before_copy(self):
  from unittest.mock import patch
  usb,marker,receipt=self.usb_fixture()
  usb.write_bytes(png([3,2,1]))
  self.assertEqual(usb.stat().st_size,receipt["bytes"])
  first=self.base/"ordinary.png"
  first.write_bytes(usb.read_bytes()) # A duplicate must still pass the USB check.
  with patch.object(e,"import_one") as copy:
   with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_files(self.p,self.s,[str(first),str(usb)])
   copy.assert_not_called()
  self.assertFalse(self.s["assets"])
  self.assertFalse(list((self.p/"sources").iterdir()))
  self.assertEqual(e.load(self.p)["jobs"][-1]["status"],"failed")
  self.assertEqual(json.loads(marker.read_text()),receipt)
 def test_usb_receipt_identity_and_shape(self):
  usb,marker,receipt=self.usb_fixture()
  for field,value in (("project","other"),("session","wrong"),("attempt","wrong"),("item","wrong"),
                      ("name","other.png"),("bytes",receipt["bytes"]+1),("bytes",float(receipt["bytes"])),
                      ("sha256","bad"),("sha256",None),("position",True),("position",0),("total",0)):
   with self.subTest(field=field,value=value):
    marker.write_text(json.dumps({**receipt,field:value}))
    with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_budget(self.p,self.s,[usb])
  encoded=json.dumps(receipt).encode()
  for raw in (b"{}",b"[",b"null",b" "*8192+encoded,b'{"project":"other",'+encoded[1:]):
   marker.write_bytes(raw)
   with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_budget(self.p,self.s,[usb])
 def test_usb_receipt_isolated_and_rechecked_before_copy(self):
  usb,marker,receipt=self.usb_fixture()
  _,hashes=e.import_budget(self.p,self.s,[usb])
  other=e.create(self.base,"Másik")
  with self.assertRaisesRegex(ValueError,"USB-másolat"):
   e.import_budget(e.project(self.base,other["id"]),other,[usb])
  original=marker.with_suffix(".original")
  marker.rename(original)
  with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_one(self.p,self.s,usb,hashes[0])
  marker.symlink_to(original)
  with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_one(self.p,self.s,usb,hashes[0])
  self.assertFalse(self.s["assets"])
  self.assertFalse(list((self.p/"sources").iterdir()))
 def test_usb_linked_media_and_redirected_folder(self):
  usb,_,_=self.usb_fixture()
  (self.base/"copy.png").hardlink_to(usb)
  with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_budget(self.p,self.s,[usb])
  usb,_,_=self.usb_fixture()
  target=self.base/"redirected"
  usb.parent.rename(target)
  usb.parent.symlink_to(target,target_is_directory=True)
  with self.assertRaisesRegex(ValueError,"USB-másolat"):e.import_budget(self.p,self.s,[usb])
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
