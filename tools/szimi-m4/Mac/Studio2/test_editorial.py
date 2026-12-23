import copy, unittest
from editorial import validate,publication_gate
from engine import fingerprint
class EditorialTest(unittest.TestCase):
 def setUp(self):
  self.d=dict(durationMs=90000,format="longHaul",receiptRows=[dict(id="r1",verified=True,store="Próbabolt",kind="product",evidence="synthetic",unit="db",paid="998",quantity="2")],products=[dict(name="Teszttermék",store="Próbabolt",receiptID="r1",unitPrice="499",show=[15000,23000],card=[15000,21000])],ctaMs=[2000,41000,76000],distinctSpokenAppealsMs=[4000,43000,79000],overhead=[],speechReviewed=True,musicReviewed=True)
 def test_valid(self):self.assertEqual(validate(self.d),[])
 def test_middle_cta(self):
  self.d["ctaMs"]=[2000,76000];self.assertTrue(validate(self.d))
 def test_no_fake_overhead(self):
  self.d["overhead"]=[dict(confirmed=True,angle="front",interval=[100,5000])]
  self.assertTrue(validate(self.d))
 def test_price(self):
  for key,val in [("store","Másik"),("kind","coupon"),("paid","1599"),("verified",False)]:
   d=copy.deepcopy(self.d);d["receiptRows"][0][key]=val;self.assertTrue(validate(d))
 def test_declarations(self):
  a=[dict(kind=k,verified=True,sha256="0"*64) for k in ("video","subtitle","thumbnail","metadata")]
  d=dict(kids=False,paid=False,synthetic=False)
  p=dict(artifacts=a,declarations=d,rights=True,target="test-channel")
  self.assertEqual(publication_gate(a,d,True,"test-channel",fingerprint(p)),[])
  self.assertTrue(publication_gate(a,d,True,"other-channel",fingerprint(p)))
  self.assertTrue(publication_gate(a,{**d,"kids":None},True,"test-channel",fingerprint(p)))
if __name__=="__main__":unittest.main()
