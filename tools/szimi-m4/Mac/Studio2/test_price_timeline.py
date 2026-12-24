import unittest,tempfile
from pathlib import Path
import price_timeline as m
import engine as e
class PriceLink(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();b=Path(self.tmp.name);self.s=e.create(b,"Test");self.p=e.project(b,self.s["id"])
  self.s["revisions"]=[dict(id=1,duration=30)];self.s["activeRevision"]=1
  self.s["receiptRows"]=[dict(id="r",kind="product",name="Fiktív csokoládé",store="Teszt",paid="600",quantity="2",unit="db",evidence="mock",verified=True),dict(id="x",kind="coupon",name="Kupon",store="Teszt",paid="100",quantity="1",unit="db",evidence="mock",verified=True)]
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
if __name__=="__main__":unittest.main()
