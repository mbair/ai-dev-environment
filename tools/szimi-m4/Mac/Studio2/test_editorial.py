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
 def test_exact_no_products_confirmation(self):
  self.assertTrue(validate({**self.d,"noProductsConfirmed":True}))
  d={**self.d,"products":[],"receiptRows":[]}
  for value in (None,False,1,"true",{},[True]):
   with self.subTest(value=value):
    self.assertTrue(validate({**d,"noProductsConfirmed":value}))
  d["noProductsConfirmed"]=True
  self.assertEqual(validate(d),[])
  del d["products"]
  self.assertTrue(validate(d))

 def test_price_free_exception_must_be_explicit_and_unpriced(self):
  skip=dict(name="Kivétel",show=[15000,23000],exception="Nincs igazolt ár",exceptionConfirmed=True)
  d={**self.d,"receiptRows":[],"products":[skip]}
  self.assertEqual(validate(d),[])
  for k,v in (("name",""),("show",[]),("exception"," "),("exception",True),("exceptionConfirmed",1),
              ("exceptionConfirmed",False),("unitPrice","0"),("card",[15000,21000]),("receiptID","r1")):
   with self.subTest(field=k,value=v):
    self.assertTrue(validate({**d,"products":[{**skip,k:v}]}))
  self.d["products"][0].update(exception="Nincs blokk",exceptionConfirmed=True)
  self.assertTrue(validate(self.d))

 def test_malformed_records_are_errors_not_exceptions(self):
  for key in ("products","receiptRows","ctaMs","distinctSpokenAppealsMs","overhead"):
   for value in (None,{},False,"szöveg",[None],[[]]):
    with self.subTest(field=key,value=value):
     self.assertTrue(validate({**self.d,key:value}))
  for value in (None,[],False,"","  "," r1"):
   d=copy.deepcopy(self.d)
   d["receiptRows"][0]["id"]=d["products"][0]["receiptID"]=value
   self.assertTrue(validate(d))
   d=copy.deepcopy(self.d)
   d["products"][0]["name"]=value if value!=" r1" else {}
   self.assertTrue(validate(d))
  self.assertTrue(validate({**self.d,"format":None}))

 def test_verified_row_identity_and_uncertainty(self):
  for field,key,value in (
   ("receiptRows","evidence"," "),("receiptRows","evidence",True),("receiptRows","evidence",{"raw":"Tétel"}),
   ("receiptRows","name","Másik áru"),("receiptRows","unit"," "),("receiptRows","kind","deposit"),
   ("products","unit","kg"),("products","ambiguous",True),("receiptRows","requiresConfirmation",True),
   ("products","matches",[{"rowID":"a"},{"rowID":"b"}]),("products","rowID","r2"),("products","rowHash","stale")):
   with self.subTest(field=field,key=key):
    d=copy.deepcopy(self.d)
    d[field][0][key]=value
    self.assertTrue(validate(d))
  self.d["products"][0]["rowHash"]=fingerprint(self.d["receiptRows"][0])
  self.assertEqual(validate(self.d),[])
  self.d["receiptRows"][0]["evidence"]="Másik sor"
  self.assertTrue(validate(self.d))
  for entries in ("receiptRows","products"):
   del self.d[entries][0]["store"]
  self.d["products"][0].pop("rowHash")
  self.assertTrue(validate(self.d))

 def test_exact_decimal_price_and_display_precision(self):
  for paid,qty,unit,valid in [
   ("99.5","2","49.75",True),("100","0.25","400",True),("0","2","0",True),
   ("1","3","0.3333333333333333333333333333",False),("1","8","0.125",False),
   ("9.98e2","2","499",False),("998","2","4_99",False),("998",0,"0",False),
   ("998",True,998,False),("Infinity","2","499",False),("NaN","2","499",False)]:
   with self.subTest(paid=paid,qty=qty,unit=unit):
    d=copy.deepcopy(self.d)
    d["receiptRows"][0].update(paid=paid,quantity=qty)
    d["products"][0]["unitPrice"]=unit
    self.assertEqual(not validate(d),valid)

 def test_two_stores_keep_distinct_evidence(self):
  d=self.d
  row=d["receiptRows"][0]
  ev=dict(asset="first",scan="s1",index=0,raw="Teszttermék",y=.2,sourceKind="printedTesco")
  row.update(store="Tesco",name="Teszttermék",evidence=ev)
  d["products"][0].update(store="Tesco")
  other={**row,"store":"dm","id":"r2","paid":"1100","evidence":{**ev,"asset":"second","sourceKind":"dmAppScreenshot"}}
  d["receiptRows"] += [other,dict(id="kupon",kind="coupon"),dict(id="díj",kind="deposit")]
  d["products"].append(dict(name="Teszttermék",store="dm",receiptID="r2",unitPrice="550",show=[25000,32000],card=[25000,30000]))
  self.assertEqual(validate(d),[])
  other["evidence"]["sourceKind"]="printedTesco"
  self.assertTrue(validate(d))
  other["evidence"]["sourceKind"]="dmAppScreenshot"
  d["products"][1]["receiptID"]="r1"
  self.assertTrue(validate(d))

 def test_overlapping_photos_and_legitimate_repeat_purchases(self):
  row=self.d["receiptRows"][0]
  ev=dict(asset="first",scan="s1",index=0,raw="Teszttermék",y=.2)
  row.update(name="Teszttermék",evidence=ev)
  repeat={**row,"id":"r2","evidence":{**ev,"index":1,"y":.3}}
  self.d["receiptRows"].append(repeat)
  self.assertEqual(validate(self.d),[])
  repeat["evidence"].update(scan="s2",y=.2)
  self.assertTrue(validate(self.d))
  repeat["evidence"].update(raw="Tesztterm3k",y=.20005)
  self.assertTrue(validate(self.d))
  repeat["evidence"]["asset"]="second"
  self.assertTrue(validate(self.d))
  repeat["separatePurchaseConfirmed"]=True
  self.assertEqual(validate(self.d),[])
  repeat["evidence"]=ev
  self.assertTrue(validate(self.d))
 def test_declarations(self):
  a=[dict(kind=k,verified=True,sha256="0"*64) for k in ("video","subtitle","thumbnail","metadata")]
  d=dict(kids=False,paid=False,synthetic=False)
  p=dict(artifacts=a,declarations=d,rights=True,target="test-channel")
  self.assertEqual(publication_gate(a,d,True,"test-channel",fingerprint(p)),[])
  self.assertTrue(publication_gate(a,d,True,"other-channel",fingerprint(p)))
  self.assertTrue(publication_gate(a,{**d,"kids":None},True,"test-channel",fingerprint(p)))
if __name__=="__main__":unittest.main()
