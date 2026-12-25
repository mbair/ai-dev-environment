import unittest
from review_brand import plan,formatted_price,cues,intersects
import engine as e
class ReviewBrand(unittest.TestCase):
 def setUp(self):
  self.r={"id":1,"duration":65}
  self.s={"receiptRows":[],"priceEvents":[]}
  self.text="1\n00:00:01,000 --> 00:00:03,000\nKezdés\n\n2\n00:00:20,000 --> 00:00:22,000\nTermék\n\n3\n00:00:42,000 --> 00:00:44,000\nIratkozz fel!"
 def test_preroll_candidate(self):
  from review_brand import preroll_candidate
  setup=[(0,2000,"A kamera megy?"),(3000,5000,"Igen, villog."),(8000,10000,"Sziasztok, üdvözlök mindenkit!")]
  self.assertEqual(preroll_candidate(setup)["endMs"],7650)
  self.assertIsNone(preroll_candidate(setup[1:]))
  self.assertIsNone(preroll_candidate([setup[0],(2000,3000,"Akcióban volt a termék."),*setup[1:]]))
  self.assertIsNone(preroll_candidate([*setup[:-1],(46000,48000,"Sziasztok!")]))
 def test_without_prices(self):
  p=plan(self.s,self.r,self.text)
  self.assertEqual(p["priceCount"],0);self.assertEqual(p["props"]["overhead"],[])
  self.assertTrue(p["technicalOnly"]);self.assertEqual(p["ctaCount"],3)
 def test_verified_price_mapping(self):
  row={"id":"a","verified":True,"name":"Teszt","store":"TESZT","paid":"101","quantity":"2","unit":"db","kind":"product","evidence":dict(asset="photo",index=0,raw="Teszt",y=.2,scan="scan")}
  self.s["receiptRows"]=[row]
  self.s.update(revisions=[self.r],activeRevision=1)
  self.s["priceEvents"]=[dict(id=e.fingerprint(dict(revision=1,row="a",start=20000,end=26000)),revision=1,rowID="a",rowHash=e.fingerprint(row),name="Teszt",store="TESZT",unit="db",unitPrice="50.50",verified=True,startMs=20000,endMs=26000)]
  self.s["decisions"]=[dict(kind="priceLink",event=self.s["priceEvents"][0].copy())]
  p=plan(self.s,self.r,self.text)["props"];c=p["prices"][0]
  self.assertEqual(c["from"],1500);self.assertEqual(c["price"],"50,50 Ft")
  self.assertFalse(any(intersects((f,f+360),(c["from"],c["from"]+c["duration"])) for f in p["ctas"]))
  event=self.s["priceEvents"][0]
  for key,bad in (("unit","kg"),("name","Másik"),("store","Másik"),("unitPrice","100")):
   self.s["priceEvents"]=[dict(event,**{key:bad})]
   result=plan(self.s,self.r,self.text)
   self.assertEqual(result["props"]["prices"],[])
   self.assertTrue(any("Ellenőrizd a blokkot" in x for x in result["warnings"]))
  self.s["priceEvents"]=[event]
  row["paid"]="102";self.assertEqual(plan(self.s,self.r,self.text)["priceCount"],0)
 def test_real_teaser_from_evidence(self):
  from brand_trial import teaser_srt
  self.text+="\n\n4\n00:00:48,000 --> 00:00:52,000\n20 000 Ft-ért szerettem volna bevásárolni."
  p=plan(self.s,self.r,self.text)
  props=p["props"];self.assertTrue(props["teaser"]);self.assertEqual(props["hookStartFrame"],2880);self.assertEqual(props["duration"],(65+4+5+6)*60)
  srt,cross=teaser_srt(self.text,48000,4000,5000)
  self.assertEqual(cross,0);self.assertIn("00:00:00,000 --> 00:00:04,000",srt);self.assertIn("00:00:57,000 --> 00:01:01,000",srt)
 def test_plan_uses_exact_timeline_not_container_duration(self):
  self.r.update(duration=65.031,plan={"asset":"a","spans":[[0,30001],[35000,69982]]})
  self.assertEqual(plan(self.s,self.r,self.text)["props"]["bodyFrames"],3899)
 def test_invalid(self):
  with self.assertRaises(ValueError):plan(self.s,self.r,"1\n00:00:15,000 --> 00:00:20,000\nMinta")
  with self.assertRaises(ValueError):formatted_price("1.234")
  with self.assertRaises(ValueError):cues("1\n00:00:02,000 --> 00:00:01,000\nMinta")
if __name__=="__main__":unittest.main()
