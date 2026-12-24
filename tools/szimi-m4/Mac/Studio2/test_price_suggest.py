import unittest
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
if __name__=="__main__":unittest.main()
