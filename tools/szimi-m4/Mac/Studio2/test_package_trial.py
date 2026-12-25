import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import engine as e
import package_trial as m
from package_trial import check_fields
class PackageTest(unittest.TestCase):
 def test_valid(self):
  check_fields("Cím","Szöveg","",9)
  check_fields("Cím","Szöveg","0:00 Kezdés\n0:20 Másik\n0:40 Vége",55)
 def test_invalid(self):
  for title,desc,chapters,dur in [("","a","",9),("a","x"*4501,"",9),("a","a","0:02 Első\n0:20 Második\n0:40 Harmadik",55),("a","a","0:00 A\n0:04 B\n0:30 C",55),("a","a","0:00 A\n0:20 B\n0:70 C",100)]:
   with self.assertRaises(ValueError):check_fields(title,desc,chapters,dur)
 def test_alignment_preserves_manual_copy(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);s=e.create(base,"Teszt");p=e.project(base,s["id"])
   a={"technicalPreview":{"sha256":"v"},"draftSubtitle":{"sha256":"s"}};r=dict(id=1,duration=65);s["revisions"]=[r];s["activeRevision"]=1
   old=dict(id="old",revision=1,title="Kézi cím",description="Kézi leírás",chapters="0:00 Bevezetés",sourceHashes={k:v["sha256"] for k,v in a.items()},metadataPath="old.txt",thumbnailPath="old.jpg")
   s["packages"]=[old];brand=dict(duration=4500,introFrames=300,hookFrames=300,teaser=True)
   with patch.object(m,"artifacts",return_value=a),patch.object(m,"brand_context",return_value=("brand",brand)):
    m.align_brand(p,s,1);m.align_brand(p,s,1)
   self.assertEqual(len(s["packages"]),2);new=s["packages"][-1];self.assertEqual(new["title"],old["title"]);self.assertEqual(new["description"],old["description"]);self.assertEqual(new["previousChapters"],old["chapters"]);self.assertNotIn("metadataPath",new);self.assertEqual(old["metadataPath"],"old.txt")
if __name__=="__main__":unittest.main()
