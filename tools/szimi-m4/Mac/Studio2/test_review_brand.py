import unittest
from review_brand import plan,formatted_price,cues,intersects
import engine as e
class ReviewBrand(unittest.TestCase):
 def setUp(self):
  self.r={"id":1,"duration":65}
  self.s={"receiptRows":[],"priceEvents":[]}
  self.text="1\n00:00:01,000 --> 00:00:03,000\nKezdés\n\n2\n00:00:20,000 --> 00:00:22,000\nTermék\n\n3\n00:00:42,000 --> 00:00:44,000\nIratkozz fel!"
 def test_without_prices(self):
  p=plan(self.s,self.r,self.text)
  self.assertEqual(p["priceCount"],0);self.assertEqual(p["props"]["overhead"],[])
  self.assertTrue(p["technicalOnly"]);self.assertEqual(p["ctaCount"],3)
 def test_verified_price_mapping(self):
  row={"id":"a","verified":True,"name":"Teszt","store":"TESZT","paid":"101","quantity":"2","unit":"db","kind":"product"}
  self.s["receiptRows"]=[row]
  self.s["priceEvents"]=[dict(revision=1,rowID="a",rowHash=e.fingerprint(row),name="Teszt",store="TESZT",unit="db",unitPrice="50.50",verified=True,startMs=20000,endMs=26000)]
  p=plan(self.s,self.r,self.text)["props"];c=p["prices"][0]
  self.assertEqual(c["from"],1500);self.assertEqual(c["price"],"50,50 Ft")
  self.assertFalse(any(intersects((f,f+360),(c["from"],c["from"]+c["duration"])) for f in p["ctas"]))
  row["paid"]="102";self.assertEqual(plan(self.s,self.r,self.text)["priceCount"],0)
 def test_invalid(self):
  with self.assertRaises(ValueError):plan(self.s,self.r,"1\n00:00:15,000 --> 00:00:20,000\nMinta")
  with self.assertRaises(ValueError):formatted_price("1.234")
  with self.assertRaises(ValueError):cues("1\n00:00:02,000 --> 00:00:01,000\nMinta")
if __name__=="__main__":unittest.main()
