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
if __name__=="__main__":unittest.main()
