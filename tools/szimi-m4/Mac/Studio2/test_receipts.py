import unittest,tempfile
from pathlib import Path
import engine as e
import receipts as r
class ReceiptTests(unittest.TestCase):
 def test_ocr(self):
  raw="0.1\t0.2\t0.018\t0.9\tMinta termék\n0.8\t0.201\t0.018\t0.8\t1000 Ft\n0.2\t0.4\t0.01\t0.9\tKupon"
  a=r.rows(raw);self.assertEqual(len(a),2);self.assertEqual(a[0]["text"],"Minta termék 1000 Ft");self.assertFalse(a[0]["verified"])
 def test_suggestions(self):
  raw=[dict(text="TESCO-GLOBAL"),dict(text="2,000 db * 799,00 Ft /db"),dict(text="HABTEJSZÍN 1 598 B00"),dict(text="KLUBKÁRTYA KEDVEZMÉNY 500 B00")]
  result=r.suggestions(raw)
  self.assertEqual(result[2]["suggestion"]["printedTotal"],"1598")
  self.assertEqual(result[2]["suggestion"]["quantity"],"2.000")
  self.assertNotIn("suggestion",result[3])
  self.assertNotIn("suggestion",r.suggestions([dict(text="HAB 100 B00")])[0])
 def test_headerless_receipt_has_candidates_without_store_or_approval(self):
  raw=["0,725 kg x 900,00 Ft /Kg","Körte 653 C0O","3,000 db * 500 Ft /db","Minta 1 500 B00","Víz 109 A00"]
  result=r.suggestions([dict(text=x,verified=False) for x in raw])
  self.assertEqual(result[1]["suggestion"],dict(name="Körte",printedTotal="653",quantity="0.725",unit="kg"))
  self.assertEqual(result[3]["suggestion"]["quantity"],"3.000")
  self.assertEqual(result[4]["suggestion"]["quantity"],"1")
  self.assertTrue(all(x["sourceKind"]=="unknown" and not x["suggestedStore"] and not x["verified"] for x in result))
 def test_crop_rejects_weak_evidence_and_app_listings(self):
  qty="2 db * 400 Ft/db";row="Minta 800 C00";other="Kifli 111 A00"
  for case in ([qty,row],[row,other],[qty,row,other,"dm Ügyfélfiók"],[qty,row,other,"Termék értékelése"],
               [qty,"Minta 599 C00",other],["2 db * 400 Ft/kg",row,other],[qty,"Minta","800 C00",other]):
   self.assertFalse(any("suggestion" in x for x in r.suggestions([dict(text=x) for x in case])))
 def test_crop_excludes_totals_discounts_and_ambiguous_quantities(self):
  raw=["2 db * 400 Ft/db","Minta 800 C00","Kifli 111 A00","Kupon 10 A00","BETÉTDÍJ 40 E00",
       "Összesen 951 A00","Részösszeg 720 B00","Visszav. 40 E00","Akció 123 B00","Kedvezmény 400 B00",
       "Minta - 400 B00","3,15 kg * 5X Ft/kg","Hagyma 160 C00","2 db * 500 Ft/db","Lencse 990 B00"]
  results=r.suggestions([dict(text=x) for x in raw])
  self.assertEqual([i for i,line in enumerate(results) if line.get("suggestion")],[1,2])
 def test_dm_app_price_not_a_verified_payment(self):
  raw=[dict(text="Dátum 2026. 12. 22."),dict(text="Minta tejpép"),dict(text="Termék értékelése"),dict(text="1 399 Ft"),dict(text="dm Ügyfélfiók")]
  result=r.suggestions(raw)
  self.assertTrue(all(x["sourceKind"]=="dmAppScreenshot" and x["suggestedStore"]=="dm" for x in result))
  self.assertFalse(any("suggestion" in x or x.get("verified") for x in result))
  self.assertEqual(r.source_kind([dict(text="dm Ügyfélfiók")]),"unknown")
 def test_money(self):
  self.assertEqual(str(r.money("2,5")),"2.5")
  for x in ["-3","1 000","NaN","1e3","Ft 500"]:
   with self.assertRaises(ValueError):r.money(x)
 def test_record(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);s=e.create(base,"Teszt");p=e.project(base,s["id"])
   file=p/"sources"/"test.png";file.write_bytes(b"synthetic")
   h=e.digest(file);s["assets"]=[dict(id=h,role="receiptCandidate",sha256=h,path="sources/test.png")]
   report=p/"work"/"receipts.json";e.atomic(report,[dict(asset=h,lines=[dict(index=0,y=.5,text="Kitalált áru")])])
   s["receiptScan"]=dict(path="work/receipts.json",sha256=e.digest(report));e.save(p,s)
   with self.assertRaises(ValueError):r.record(p,s,h,0,"Minta","Tesztbolt","300","2","db","product","pending")
   row=r.record(p,s,h,0,"Minta","Tesztbolt","300","2","db","product","confirmed")
   self.assertTrue(row["verified"]);self.assertEqual(row["paid"],"300")
   r.record(p,s,h,0,"Minta","Tesztbolt","200","2","db","product","confirmed")
   self.assertEqual(len(s["receiptRows"]),1);self.assertEqual(len(s["decisions"]),2)
 def test_rescan_and_duplicate(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);s=e.create(base,"Teszt");p=e.project(base,s["id"])
   for i in ("a","b"):
    f=p/"sources"/(i+".png");f.write_bytes(i.encode())
    h=e.digest(f);s["assets"].append(dict(id=h,role="receiptCandidate",sha256=h,path="sources/"+i+".png"))
   a,b=[x["id"] for x in s["assets"]]
   report=p/"work"/"receipts.json"
   lines=[dict(index=0,y=.5,text="Kitalált áru")]
   e.atomic(report,[dict(asset=a,lines=lines)])
   s["receiptScan"]=dict(path="work/receipts.json",sha256=e.digest(report));e.save(p,s)
   x=r.record(p,s,a,0,"Minta","Tesztbolt","300","2","db","product","confirmed")
   # Add second photo; report hash changes even though first line is unchanged.
   e.atomic(report,[dict(asset=a,lines=lines),dict(asset=b,lines=lines)])
   s["receiptScan"]["sha256"]=e.digest(report);e.save(p,s)
   y=r.record(p,s,a,0,"Minta","Tesztbolt","300","2","db","product","confirmed")
   self.assertEqual(x["id"],y["id"]);self.assertEqual(len(s["receiptRows"]),1)
   with self.assertRaises(ValueError):r.record(p,s,b,0,"Minta","Tesztbolt","300","2","db","product","confirmed")
   z=r.record(p,s,b,0,"Minta","Tesztbolt","300","2","db","product","confirmed-separate")
   self.assertEqual(len(s["receiptRows"]),2);self.assertTrue(z["separatePurchaseConfirmed"])
 def test_partial_retry(self):
  from unittest.mock import patch
  from types import SimpleNamespace
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);s=e.create(base,"Teszt");p=e.project(base,s["id"])
   for name in ("one","two","three","four"):
    f=p/name;f.write_text(name)
    s["assets"].append(dict(id=e.digest(f),path=name,sha256=e.digest(f),role="receiptCandidate"))
   result=SimpleNamespace(stdout=b"0.1\t0.2\t0.018\t0.9\tMinta\n")
   import subprocess,json
   failures=[subprocess.CalledProcessError(-5,"vision"),subprocess.TimeoutExpired("vision",100),SimpleNamespace(stdout=b"")]
   with patch.object(e,"command",side_effect=failures+[result]):
    with self.assertRaisesRegex(ValueError,"3 olvasatlan"):r.scan(p,s,False)
   self.assertEqual(s["jobs"][-1]["status"],"failed")
   docs=json.loads((p/s["receiptScan"]["path"]).read_text())
   self.assertEqual([len(x["lines"]) for x in docs],[0,0,0,1])
   with patch.object(e,"command",return_value=result) as cmd:
    r.scan(p,s,False)
    self.assertEqual(cmd.call_count,3)
    self.assertEqual(s["jobs"][-1]["status"],"succeeded")
    r.scan(p,s,False)
    self.assertEqual(cmd.call_count,3)
 def test_resume_and_repair(self):
  from unittest.mock import patch
  from types import SimpleNamespace
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);s=e.create(base,"Teszt");p=e.project(base,s["id"])
   for name in ("one","two"):
    f=p/name;f.write_text(name)
    s["assets"].append(dict(id=e.digest(f),path=name,sha256=e.digest(f),role="receiptCandidate"))
   result=SimpleNamespace(stdout=b"0.1\t0.2\t0.018\t0.9\tMinta\n")
   with patch.object(e,"command",side_effect=[result,OSError("stop")]):
    with self.assertRaises(OSError):r.scan(p,s,False)
   with patch.object(e,"command",return_value=result) as cmd:
    r.scan(p,s,False)
    self.assertEqual(cmd.call_count,1)
    s["receiptScan"].pop("version")
    r.scan(p,s,False)
    self.assertEqual(s["receiptScan"]["version"],r.REPORT_VERSION)
    (p/s["receiptScan"]["path"]).write_text("broken")
    r.scan(p,s,False)
    self.assertEqual(cmd.call_count,1)
    self.assertEqual(e.digest(p/s["receiptScan"]["path"]),s["receiptScan"]["sha256"])
    r.scan(p,s,True)
    self.assertEqual(cmd.call_count,3)
    (p/"one").write_text("changed")
    with self.assertRaises(ValueError):r.scan(p,s,False)
    self.assertFalse(s.get("receiptRows"))
class RescannedPriceTests(unittest.TestCase):
 def setUp(self):
  from unittest.mock import patch
  import price_timeline,review_brand
  self.prices=price_timeline
  self.plan=review_brand.plan
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.s=e.create(Path(tmp.name),"Teszt")
  self.p=e.project(Path(tmp.name),self.s["id"])
  self.rev=dict(id=1,duration=65)
  self.s.update(activeRevision=1,revisions=[self.rev])
  source=self.p/"sources"/"sample.png";source.write_bytes(b"synthetic receipt")
  self.asset=e.digest(source)
  self.s["assets"]=[dict(id=self.asset,path="sources/sample.png",sha256=self.asset,role="receiptCandidate")]
  mock=patch.object(e,"command")
  self.ocr=mock.start()
  self.addCleanup(mock.stop)
 def scan(self,*lines):
  self.ocr.return_value.stdout="".join(f"0.1\t{y}\t0.01\t0.99\t{text}\n" for y,text in lines).encode()
  r.scan(self.p,self.s)
 def record(self,index,store):
  return r.record(self.p,self.s,self.asset,index,"Próba",store,"350","1","db","product","confirmed")
 def link(self,row,start):
  return self.prices.record(self.p,self.s,1,row["id"],start,start+6000,"confirmed")
 def cards(self):
  text="1\n00:00:01,000 --> 00:00:03,000\nKezdés\n\n2\n00:00:20,000 --> 00:00:22,000\nPróba"
  return self.plan(e.load(self.p),self.rev,text)["props"]["prices"]
 def test_store_conflict_after_reread(self):
  self.scan((.3,"Próba"))
  old=self.record(0,"dm");self.link(old,20000)
  self.assertEqual(len(self.cards()),1)
  self.s["brandProposals"]=[dict(revision=1)];self.s["priceSuggestions"]=[dict(revision=1)]
  self.scan((.1,"TESCO-GLOBAL"),(.3,"Próba"))
  self.assertEqual(self.cards(),[])
  self.assertIs(e.load(self.p)["priceEvents"][0]["verified"],False)
  self.assertIs(self.s["decisions"][-1]["event"]["verified"],True)
  self.assertIn("üzlet",self.s["jobs"][-1]["detail"])
  self.assertTrue(self.s["brandProposals"][0]["stale"])
  self.assertTrue(self.s["priceSuggestions"][0]["stale"])
  original=next(d for d in self.s["decisions"] if d["kind"]=="receiptVerification")
  self.assertIs(original["after"]["verified"],True)
  with self.assertRaises(ValueError):self.link(old,20000)
  with self.assertRaisesRegex(ValueError,"Tesco"):self.record(1,"dm")
  fixed=self.record(1,"Tesco")
  self.assertEqual(self.cards(),[])
  self.link(fixed,20000)
  self.assertEqual([x["detail"] for x in self.cards()],["Tesco · / db"])
 def test_old_approval_against_cached_scan(self):
  self.scan((.3,"Próba"))
  row=self.record(0,"Tesco");self.link(row,20000)
  # Recreate an older project in which the dm header was detected after
  # verification and the cached scan was accepted without a cross-check.
  previous=e.load(self.p)
  self.scan((.1,"dm Ügyfélfiók"),(.2,"Termék értékelése"),(.3,"Próba"))
  self.s["receiptRows"]=previous["receiptRows"]
  e.save(self.p,self.s)
  self.ocr.reset_mock()
  r.scan(self.p,self.s,False)
  self.ocr.assert_not_called()
  self.assertEqual(self.cards(),[])
  self.scan((.3,"Próba"))
  self.assertEqual(self.cards(),[])
 def test_recognized_store_is_not_overridable_by_unrelated_store(self):
  self.scan((.1,"dm Ügyfélfiók"),(.2,"Termék értékelése"),(.3,"Próba"))
  with self.assertRaisesRegex(ValueError,"dm"):self.record(2,"Tesco")
  self.assertFalse(self.s.get("receiptRows"))
  self.link(self.record(2,"DM"),20000)
  self.assertEqual(len(self.cards()),1)
 def test_ocr_spelling_and_index_drift_is_not_another_purchase(self):
  self.scan((.3,"PR0BA"))
  first=self.record(0,"Tesco")
  self.link(first,20000)
  self.scan((.1,"TESCO-GLOBAL"),(.30005,"PRÓBA"))
  corrected=self.record(1,"Tesco")
  self.link(corrected,30000)
  self.assertEqual(len(self.cards()),1)
  self.assertEqual(len(self.s["receiptRows"]),1)
  self.assertEqual(corrected["id"],first["id"])
 def test_two_real_lines_and_matching_store_survive_reread(self):
  self.scan((.3,"PRÓBA"),(.4,"PRÓBA"))
  self.link(self.record(0,"Tesco"),20000);self.link(self.record(1,"Tesco"),30000)
  self.scan((.1,"TESCO-GLOBAL"),(.3,"PRÓBA"),(.4,"PRÓBA"))
  self.assertEqual(len(self.cards()),2)
 def test_correcting_one_row_only_invalidates_its_links_in_all_versions(self):
  self.scan((.3,"PRÓBA"),(.4,"PRÓBA"))
  row=self.record(0,"Tesco")
  self.link(row,20000);self.link(self.record(1,"Tesco"),30000)
  self.s["revisions"].append(dict(id=2,duration=65))
  self.s["activeRevision"]=2
  self.prices.record(self.p,self.s,2,row["id"],10000,16000,"confirmed")
  self.s["activeRevision"]=1
  def flags():return [x["verified"] for x in e.load(self.p)["priceEvents"]]
  self.record(0,"Tesco")
  self.assertEqual(flags(),[True,True,True])
  self.record(0,"dm")
  self.assertEqual(flags(),[False,True,False])
  self.record(0,"Tesco")
  self.assertEqual(flags(),[False,True,False])
  self.link(row,20000)
  self.assertEqual(flags(),[True,False,True])
  self.assertEqual(len(self.cards()),2)
 def test_corrected_coupon_frees_its_scene_without_reviving_old_price(self):
  self.scan((.3,"Próba"),(.4,"Másik tétel"))
  first=self.record(0,"Tesco")
  second=r.record(self.p,self.s,self.asset,1,"Másik tétel","Tesco","400","1","db","product","confirmed")
  self.link(first,20000)
  with self.assertRaisesRegex(ValueError,"másik árkártya"):self.link(second,20000)
  r.record(self.p,self.s,self.asset,0,"Kupon","Tesco","350","1","db","coupon","confirmed")
  self.link(second,20000)
  self.assertEqual([x["name"] for x in self.cards()],["Másik tétel"])
  self.assertEqual([x["verified"] for x in self.prices.current(e.load(self.p),1)],[False,True])
  self.record(0,"Tesco")
  with self.assertRaisesRegex(ValueError,"másik árkártya"):self.link(first,20000)
  self.link(first,30000)
  self.assertEqual(len(self.cards()),2)
if __name__=="__main__":unittest.main()
