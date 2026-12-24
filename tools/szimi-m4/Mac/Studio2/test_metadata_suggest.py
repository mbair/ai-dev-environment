import unittest
import metadata_suggest as m
import engine as e
class Metadata(unittest.TestCase):
 def test_no_invented_claims(self):
  p=m.propose({"title":"Teszt"}, {"id":1,"duration":60})
  self.assertEqual(p["title"],"Teszt");self.assertEqual(p["description"],"");self.assertEqual(p["chapters"],"")
 def test_evidence(self):
  r={"id":1,"duration":65};rows=[dict(id=str(i),name=n,store="Teszt",verified=True) for i,n in enumerate(("Tej","Kenyér"))]
  s={"title":"Haul","receiptRows":rows,"priceEvents":[dict(revision=1,rowID=x["id"],rowHash=e.fingerprint(x),verified=True,name=x["name"],store=x["store"],startMs=(i+1)*20000) for i,x in enumerate(rows)]}
  p=m.propose(s,r);self.assertEqual(p["chapters"],"0:00 Bevezetés\n0:20 Tej\n0:40 Kenyér")
  self.assertEqual(len(p["titleAlternatives"]),3)
  b=dict(duration=4500,introFrames=300,hookFrames=300,teaser=True)
  self.assertEqual(m.propose(s,r,b)["chapters"],"0:00 Bevezetés\n0:30 Tej\n0:50 Kenyér")
  rows[0]["name"]="Módosult";self.assertNotIn("Tej",m.propose(s,r)["description"])
if __name__=="__main__":unittest.main()
