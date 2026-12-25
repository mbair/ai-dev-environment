import unittest,tempfile
from pathlib import Path
import engine as e
import receipts
import price_suggest as m
def row(i,name,store,kind="product"):
 return dict(id=i,name=name,store=store,paid="100",quantity="1",unit="db",kind=kind,verified=True,evidence={"raw":"test"})
def srt(caption):
 return "1\n00:00:02,000 --> 00:00:04,000\n"+caption+"\n"
class Suggestions(unittest.TestCase):
 def setUp(self):
  self.r=dict(id=1,duration=15)
 def test_clear_name_with_inflection(self):
  x=m.propose({"receiptRows":[row("a","Pampers Sensitive","dm")]},self.r,srt("A dm-ben vettem Pampers Sensitive törlőkendőt."))
  self.assertEqual(len(x),1);self.assertEqual(x[0]["preferred"],"a");self.assertEqual(x[0]["storeHint"],"dm")
  self.assertEqual(x[0]["endMs"]-x[0]["startMs"],5000)
 def test_cross_store_ambiguity(self):
  x=m.propose({"receiptRows":[row("a","Pampers Sensitive","dm"),row("b","Pampers Sensitive","Tesco")]},self.r,srt("A dm-ben vettem Pampers Sensitive törlőkendőt."))
  self.assertEqual(len(x[0]["matches"]),2);self.assertIsNone(x[0]["preferred"])
 def test_exclude_coupon_and_unverified(self):
  bad=row("b","Pampers Sensitive","dm");bad["verified"]=False
  self.assertEqual(m.propose({"receiptRows":[row("a","Pampers Sensitive","dm","coupon"),bad]},self.r,srt("Pampers Sensitive")),[])
 def test_short_generic(self):
  self.assertEqual(m.propose({"receiptRows":[row("a","tej","Tesco")]},self.r,srt("tejet vettem")),[])
 def test_draft_after_receipt_approval_suggests_only(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=e.create(Path(tmp),"Test");p=e.project(Path(tmp),s["id"])
   subtitle=p/"sample.srt";subtitle.write_text(srt("Ropogós zöldalma"))
   self.r["artifacts"]=[dict(kind="draftSubtitle",path=subtitle.name,sha256=e.digest(subtitle),verified=True)]
   item=row("a","Ropogós zöldalma","Tesco")
   s.update(activeRevision=1,revisions=[self.r],receiptRows=[dict(item,verified=False)])
   e.suggest_new_revision(p,s,None)
   self.assertFalse(s.get("priceSuggestions"))
   s["receiptRows"]=[item]
   e.suggest_new_revision(p,s,1)
   self.assertFalse(s.get("priceSuggestions"))
   e.suggest_new_revision(p,s,None)
   proposal,=e.load(p)["priceSuggestions"]
   self.assertEqual(proposal["items"][0]["preferred"],"a")
   self.assertFalse(s.get("priceEvents"))
   self.assertFalse(s["approvals"])
 def test_suggestions_recomputed_after_correction_and_reversal(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=e.create(Path(tmp),"Test");p=e.project(Path(tmp),s["id"])
   subtitle=p/"sample.srt";subtitle.write_text(srt("Pampers Sensitive"))
   self.r["artifacts"]=[dict(kind="draftSubtitle",path=subtitle.name,sha256=e.digest(subtitle),verified=True)]
   photo=p/"sample.png";photo.write_bytes(b"synthetic receipt")
   asset=e.digest(photo)
   report=p/"report.json"
   e.atomic(report,[dict(asset=asset,lines=[dict(index=0,text="Pampers",y=.2)])])
   s.update(activeRevision=1,revisions=[self.r],assets=[dict(id=asset,path=photo.name,sha256=asset,role="receiptCandidate")],
            receiptScan=dict(path=report.name,sha256=e.digest(report)))
   for paid in ("100","200","100"):
    receipts.record(p,s,asset,0,"Pampers Sensitive","dm",paid,"1","db","product","confirmed")
    m.prepare(p,s,1)
    s=e.load(p)
    proposal,=s["priceSuggestions"]
    self.assertIs(proposal["stale"],False)
    self.assertEqual(proposal["items"][0]["matches"][0]["paid"],paid)
    self.assertFalse(s.get("priceEvents"))
    count=len(s["jobs"])
    m.prepare(p,s,1)
    self.assertEqual(len(s["jobs"]),count)
if __name__=="__main__":unittest.main()
