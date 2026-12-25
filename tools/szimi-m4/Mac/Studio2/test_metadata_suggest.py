import unittest
import metadata_suggest as m
import engine as e
class Metadata(unittest.TestCase):
 def test_no_invented_claims(self):
  p=m.propose({"title":"Teszt"}, {"id":1,"duration":60})
  self.assertEqual(p["title"],"Teszt");self.assertEqual(p["description"],"");self.assertEqual(p["chapters"],"")
 def test_evidence(self):
  r={"id":1,"duration":65}
  rows=[dict(id=str(i),name=n,store="Teszt",verified=True,kind="product",paid="100",quantity="1",unit="db",
             evidence=dict(asset="photo",index=i,y=.2+i*.1,raw=n,scan="scan")) for i,n in enumerate(("Tej","Kenyér"))]
  s=dict(title="Haul",receiptRows=rows,priceEvents=[],decisions=[],activeRevision=1,revisions=[r])
  for i,row in enumerate(rows):
   start=(i+1)*20000
   event=dict(id=e.fingerprint(dict(revision=1,row=row["id"],start=start,end=start+5000)),
              revision=1,rowID=row["id"],rowHash=e.fingerprint(row),verified=True,name=row["name"],
              store=row["store"],unit=row["unit"],unitPrice="100",startMs=start,endMs=start+5000)
   s["priceEvents"].append(event)
   s["decisions"].append(dict(kind="priceLink",event=event.copy()))
  p=m.propose(s,r);self.assertEqual(p["chapters"],"0:00 Bevezetés\n0:20 Tej\n0:40 Kenyér")
  self.assertEqual(len(p["titleAlternatives"]),3)
  b=dict(duration=4500,introFrames=300,hookFrames=300,teaser=True)
  self.assertEqual(m.propose(s,r,b)["chapters"],"0:00 Bevezetés\n0:30 Tej\n0:50 Kenyér")
  rows[0]["name"]="Módosult";self.assertNotIn("Tej",m.propose(s,r)["description"])
if __name__=="__main__":unittest.main()
