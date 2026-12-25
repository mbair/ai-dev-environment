import unittest,tempfile
from copy import deepcopy
from pathlib import Path
import price_timeline as m
import engine as e
class PriceLink(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();b=Path(self.tmp.name);self.s=e.create(b,"Test");self.p=e.project(b,self.s["id"])
  self.s["revisions"]=[dict(id=1,duration=30)];self.s["activeRevision"]=1
  self.s["receiptRows"]=[dict(id="r",kind="product",name="Fiktív csokoládé",store="Teszt",paid="600",quantity="2",unit="db",evidence=dict(asset="first",scan="s1",raw="Csokoládé",index=0,y=.2,sourceKind="unknown"),verified=True),dict(id="x",kind="coupon",name="Kupon",store="Teszt",paid="100",quantity="1",unit="db",evidence="mock",verified=True)]
  e.save(self.p,self.s)
 def tearDown(self):self.tmp.cleanup()
 def test_confirmed(self):
  row=m.record(self.p,self.s,1,"r",1000,7000,"confirmed")
  self.assertEqual(row["unitPrice"],"300");self.assertTrue(m.current(self.s,1)[0]["verified"])
  self.s["receiptRows"][0]["paid"]="800"
  self.assertFalse(m.current(self.s,1)[0]["verified"])
 def test_guard(self):
  for row,a,b,c in [("x",1000,7000,"confirmed"),("r",1000,2000,"confirmed"),("r",1000,7000,"pending")]:
   with self.assertRaises(ValueError):m.record(self.p,self.s,1,row,a,b,c)
 def test_suggest(self):
  result=m.candidates("Fiktív csokoládé lesz a mintában",self.s["receiptRows"])
  self.assertEqual(result[0]["id"],"r");self.assertTrue(result[0]["requiresConfirmation"])
  self.assertEqual(m.candidates("Fiktív csokoládé",self.s["receiptRows"],"Másik"),[])
 def link(self,rid="r",start=1000):
  return m.record(self.p,self.s,1,rid,start,start+6000,"confirmed")
 def test_forged_card_even_with_matching_history(self):
  self.link()
  for key,value in (("unit","kg"),("name","Mogyoró"),("store","dm"),("unitPrice","301"),("unitPrice",300),
                    ("id","x"),("rowHash",None),("startMs",True),("endMs",30001),("verified",1),
                    ("ambiguous",True),("matches",[]),("stale",True),("requiresConfirmation",True)):
   with self.subTest(key=key):
    s=deepcopy(self.s);s["priceEvents"][0][key]=value
    s["decisions"][-1]["event"]=s["priceEvents"][0].copy()
    self.assertFalse(m.current(s,1)[0]["verified"])
 def test_old_event_and_history(self):
  old=self.link()
  self.link(start=9000)
  self.assertEqual(len(self.s["priceEvents"]),1)
  self.assertTrue(m.current(self.s,1)[0]["verified"])
  self.s["priceEvents"]=[old]
  self.assertFalse(m.current(self.s,1)[0]["verified"])
  self.s["decisions"].pop()
  self.s["activeRevision"]=2
  self.assertFalse(m.current(self.s,1)[0]["verified"])
  self.s["activeRevision"]=1
  old["name"]="Hamisított"
  self.assertNotEqual(old["name"],self.s["decisions"][-1]["event"]["name"])
  self.s["decisions"]=[]
  self.assertFalse(m.current(self.s,1)[0]["verified"])
 def test_duplicate_sources_and_identifiers(self):
  self.link()
  row=self.s["receiptRows"][0]
  for rid,changes in (("z",{}),("z",dict(index=5,y=.20005,scan="s2")),("z",dict(index=6,y=.20005,raw="Cs0k0ládé",scan="s3")),("r",dict(index=3,y=.4)),("z",dict(asset="second"))):
   with self.subTest(rid=rid,changes=changes):
    self.s["receiptRows"].append(dict(row,id=rid,evidence=dict(row["evidence"],**changes)))
    before=deepcopy(self.s)
    with self.assertRaises(ValueError):self.link()
    self.assertEqual(before,self.s)
    self.assertFalse(m.current(self.s,1)[0]["verified"])
    self.s["receiptRows"].pop()
 def test_same_item_distinct_evidence(self):
  self.link()
  row=self.s["receiptRows"][0]
  self.s["receiptRows"].append(dict(row,id="second",evidence=dict(row["evidence"],index=2,y=.4)))
  self.link("second",7000)
  self.s["receiptRows"].append(dict(row,id="third",evidence=dict(row["evidence"],asset="second"),separatePurchaseConfirmed=True))
  self.link("third",13000)
  self.assertEqual([x["verified"] for x in m.current(self.s,1)],[True]*3)
  with self.assertRaises(ValueError):self.link("third",12500)
  overlap=self.s["priceEvents"][-1]
  overlap.update(startMs=12500,id=m._key(1,"third",12500,19000))
  self.s["decisions"][-1]["event"]=overlap.copy()
  self.assertEqual([x["verified"] for x in m.current(self.s,1)],[True,False,False])
 def test_duplicate_events(self):
  self.link()
  self.s["priceEvents"].append(self.s["priceEvents"][0].copy())
  self.assertFalse(any(x["verified"] for x in m.current(self.s,1)))
  with self.assertRaises(ValueError):self.link()
 def test_corrupt_flag_does_not_release_occupied_scene(self):
  row=self.s["receiptRows"][0]
  self.s["receiptRows"].append(dict(row,id="second",evidence=dict(row["evidence"],index=2,y=.4)))
  link=self.link()
  for flag in (None,0,"false"):
   link["verified"]=flag
   with self.assertRaisesRegex(ValueError,"másik árkártya"):self.link("second")
 def test_invalid_receipt_values(self):
  row=self.s["receiptRows"][0]
  for key,value in (("paid","NaN"),("paid","1"),("quantity","0"),("quantity","7"),("unit",""),("name",None),
                    ("verified",1),("evidence","mock"),("evidence",dict(row["evidence"],sourceKind="printedTesco")),
                    ("evidence",dict(row["evidence"],index=True)),("ambiguous",True),("requiresConfirmation",True)):
   with self.subTest(key=key,value=value):
    self.s["receiptRows"][0]=dict(row,**{key:value})
    if key=="paid" and value=="1":self.s["receiptRows"][0]["quantity"]="3"
    with self.assertRaises(ValueError):self.link()
    self.assertFalse(self.s.get("priceEvents"))
 def test_existing_weighted_receipt(self):
  self.s["receiptRows"][0].update(quantity="0.500",unit="kg")
  event=self.link()
  self.assertEqual(event["unitPrice"],"1200")
  event["unitPrice"]="1.2E+3"
  self.s["decisions"][-1]["event"]=event.copy()
  self.assertTrue(m.current(self.s,1)[0]["verified"])
 def test_actual_receipt_record(self):
  import receipts
  path=self.p/"receipt.txt";path.write_text("test")
  digest=e.digest(path)
  self.s["assets"]=[dict(id=digest,path=path.name,sha256=digest,role="receiptCandidate")]
  report=self.p/"scan.json"
  e.atomic(report,[dict(asset=digest,lines=[dict(index=0,text="TESCO-GLOBAL",y=.1),dict(index=1,text="MINTA",y=.2)])])
  self.s["receiptScan"]=dict(path=report.name,sha256=e.digest(report))
  row=receipts.record(self.p,self.s,digest,1,"Minta","Tesco","1,5","0,5","kg","product","confirmed")
  self.link(row["id"])
  self.assertTrue(m.current(self.s,1)[0]["verified"])
  receipts.record(self.p,self.s,digest,1,"Minta","Tesco","2,5","0,5","kg","product","confirmed")
  self.assertFalse(m.current(self.s,1)[0]["verified"])
  receipts.record(self.p,self.s,digest,1,"Minta","Tesco","1,5","0,5","kg","product","confirmed")
  self.assertFalse(m.current(self.s,1)[0]["verified"])
  self.link(row["id"])
  self.assertTrue(m.current(self.s,1)[0]["verified"])
 def test_corrupt_state(self):
  self.link()
  for field in ("receiptRows","decisions","revisions","priceEvents"):
   for malformed in (None, {}, [None]):
    with self.subTest(field=field,malformed=malformed):
     state=dict(self.s,**{field:malformed})
     with self.assertRaisesRegex(ValueError,"Ellenőrizd a blokkot"):m.current(state,1)
  for revision,start,end in ((True,0,5000),(1,False,5000),(1,0,5000.0),(1,0,30001)):
   with self.assertRaises(ValueError):m.record(self.p,self.s,revision,"r",start,end,"confirmed")
  self.s["revisions"].append(dict(id=1,duration=30))
  self.assertFalse(m.current(self.s,1)[0]["verified"])
  with self.assertRaises(ValueError):self.link()
if __name__=="__main__":unittest.main()
