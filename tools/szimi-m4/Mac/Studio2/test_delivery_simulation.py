import unittest,tempfile
from pathlib import Path
import engine as e
import delivery_simulation as m
from export_trial import PROFILE
class Simulation(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name)
  self.s=e.create(self.base,"Sim");self.p=e.project(self.base,self.s["id"])
  self.s["revisions"]=[dict(id=1,inputHash="test")];self.s["activeRevision"]=1;e.save(self.p,self.s)
 def tearDown(self):self.temp.cleanup()
 def do(self,action,values,confirmation="confirmed"):
  m.simulate(self.p,self.s,1,action,values,confirmation)
 def test_full_reopen(self):
  with self.assertRaises(ValueError):self.do("private",["no"]*4)
  with self.assertRaises(ValueError):self.do("private",["no","no","no","yes"],"no")
  self.assertIsNone(m.record_for(self.s,1))
  self.do("private",["no","no","no","yes"])
  self.s=e.load(self.p)
  self.do("private",["no","no","no","yes"])
  r=m.record_for(self.s,1);self.assertEqual(r["calls"],["video","thumbnail","caption"])
  self.assertEqual(r["state"]["phase"],"private")
  with self.assertRaises(ValueError):self.do("public",["yes"]*3+["no"])
  self.do("public",["yes"]*4)
  self.assertEqual(r["state"]["phase"],"public");self.assertEqual(r["calls"].count("public"),1)
  with self.assertRaises(ValueError):self.do("public",["yes"]*4)
 def test_export_schema_guard_and_preserved_history(self):
  self.s["brandProposals"]=[dict(revision=1,key="k")]
  prior=dict(revision=1,key="k",videoHash="old")
  self.s["brandMasters"]=[prior]
  revision=self.s["revisions"][0]
  for extra in ({},{"exportSchema":1},{"exportSchema":True},{"exportSchema":"2"},{"exportSchema":2.0},{"exportSchema":3}):
   with self.subTest(extra=extra):
    self.s["brandMasters"]=[{**prior,**extra}]
    with self.assertRaisesRegex(ValueError,"exportprofillal"):self.do("private",["no","no","no","yes"])
    self.assertIsNone(m.record_for(self.s,1))
    self.assertEqual(self.s["brandMasters"],[{**prior,**extra}])
  usable={**prior,"exportSchema":PROFILE["schema"],"videoHash":"current"}
  for history in ([prior,usable],[usable,prior]):
   self.s["brandMasters"]=history
   self.assertEqual(m.selection_binding(self.s,revision)["masterVideoHash"],"current")
   self.assertEqual(prior,dict(revision=1,key="k",videoHash="old"))
  self.s["brandMasters"]=[dict(prior,revision=2),dict(prior,key="another")]
  with self.assertRaisesRegex(ValueError,"közösen ellenőrizve"):self.do("private",["no","no","no","yes"])
 def test_master_hash_binding(self):
  (self.p/"v.mp4").write_bytes(b"mock-file");(self.p/"v.srt").write_bytes(b"mock-srt")
  self.s["brandProposals"]=[dict(revision=1,key="k",props={"duration":3600})];self.s["brandMasters"]=[dict(revision=1,key="k",exportSchema=PROFILE["schema"],video="v.mp4",subtitle="v.srt",videoHash=e.digest(self.p/"v.mp4"),subtitleHash=e.digest(self.p/"v.srt"))]
  with self.assertRaisesRegex(ValueError,"közösen ellenőrizve"):self.do("private",["no","no","no","yes"])
  self.assertIsNone(m.record_for(self.s,1))
  self.s["brandReviews"]=[dict(revision=1,key="k",alphaAuditPassed=True,video="v.mp4",subtitle="v.srt",videoHash=e.digest(self.p/"v.mp4"),subtitleHash=e.digest(self.p/"v.srt"),graphicHashes={"a":"hash"},alphaProfile="profile")]
  self.s["brandMasters"][0].update(alphaAuditPassed=True,reviewVideoHash=e.digest(self.p/"v.mp4"),graphicHashes={"a":"other"},alphaProfile="profile")
  with self.assertRaisesRegex(ValueError,"nem azonosak"):self.do("private",["no","no","no","yes"])
  self.s["brandMasters"][0]["graphicHashes"]={"a":"hash"}
  with self.assertRaisesRegex(ValueError,"adatlapot"):self.do("private",["no","no","no","yes"])
  (self.p/"thumb.jpg").write_bytes(b"mock-image");(self.p/"metadata.txt").write_text("Cím\nLeírás\n\n\n")
  self.s["packages"]=[dict(revision=1,brandKey="k",title="Cím",description="Leírás",chapters="",chosen=0,images=[dict(path="thumb.jpg",sha256=e.digest(self.p/"thumb.jpg"))],metadataPath="metadata.txt",thumbnailPath="thumb.jpg")]
  with self.assertRaisesRegex(ValueError,"fejezet szükséges"):self.do("private",["no","no","no","yes"])
  self.assertIsNone(m.record_for(self.s,1))
  chapters="00:00 Eleje\n00:20 Második\n00:40 Utolsó"
  self.s["packages"][0]["chapters"]=chapters
  (self.p/"metadata.txt").write_text("Cím\nLeírás\n\n"+chapters+"\n")
  self.do("private",["no","no","no","yes"]);(self.p/"v.srt").write_bytes(b"changed")
  with self.assertRaises(ValueError):self.do("public",["yes"]*4)
  self.do("reset",[])
 def test_metadata_change_or_old_record_requires_new_confirmation(self):
  self.s["packages"]=[dict(revision=1,id="draft1")]
  self.do("private",["no","no","no","yes"])
  old=m.record_for(self.s,1);self.assertEqual(old["binding"]["packageID"],"draft1")
  self.s["packages"].append(dict(revision=1,id="draft2"))
  with self.assertRaisesRegex(ValueError,"csomag változott"):self.do("public",["yes"]*4)
  self.assertEqual(old["calls"],["video","thumbnail","caption"])
  self.do("reset",[]);self.assertTrue(old["archived"])
  self.do("private",["no","no","no","yes"])
  current=m.record_for(self.s,1);self.assertEqual(current["binding"]["packageID"],"draft2")
  current.pop("binding")
  with self.assertRaises(ValueError):self.do("public",["yes"]*4)
  self.assertNotIn("public",current["calls"])
 def test_changed_draft_and_reset(self):
  self.do("private",["no","no","no","yes"])
  self.s["revisions"][0]["inputHash"]="changed"
  with self.assertRaises(ValueError):self.do("public",["yes"]*4)
  self.do("reset",[])
  self.assertIsNone(m.record_for(self.s,1))
  self.do("private",["yes","no","no","yes"])
  self.assertEqual(len(self.s["deliverySimulations"]),2)
  self.assertTrue(self.s["deliverySimulations"][0]["archived"])
 def test_public_revalidates_saved_approval_and_exact_remote_caption(self):
  self.do("private",["no","no","no","yes"])
  for field,value in (("rights",False),("kids",True),("paid",0),("synthetic",None),
                      ("captionID","someone-else"),("scheduled",None),("processed","yes"),("captionReady",1)):
   with self.subTest(field=field):
    self.s=e.load(self.p)
    r=m.record_for(self.s,1)
    target=(r if field=="rights" else r["declarations"] if field in ("kids","paid","synthetic") else r["remote"])
    if value is None:del target[field]
    else:target[field]=value
    with self.assertRaises(ValueError):self.do("public",["yes"]*4)
    self.assertEqual(r["calls"],["video","thumbnail","caption"])
  self.s=e.load(self.p)
  self.do("public",["yes"]*4)
  self.assertEqual(m.record_for(self.s,1)["calls"].count("public"),1)
 def test_corrupt_state_cannot_attach_a_different_approval(self):
  self.do("private",["no","no","no","yes"])
  for action,values in (("private",["no","no","no","yes"]),("reconcile",[]),("public",["yes"]*4)):
   self.s=e.load(self.p)
   r=m.record_for(self.s,1)
   r["state"]["key"]=r["remote"]["key"]="foreign"
   with self.assertRaises(ValueError):self.do(action,values)
   self.assertEqual(r["calls"],["video","thumbnail","caption"])
if __name__=="__main__":unittest.main()
