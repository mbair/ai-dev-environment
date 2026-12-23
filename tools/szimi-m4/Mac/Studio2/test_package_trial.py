import unittest
from package_trial import check_fields
class PackageTest(unittest.TestCase):
 def test_valid(self):
  check_fields("Cím","Szöveg","",9)
  check_fields("Cím","Szöveg","0:00 Kezdés\n0:20 Másik\n0:40 Vége",55)
 def test_invalid(self):
  for title,desc,chapters,dur in [("","a","",9),("a","x"*4501,"",9),("a","a","0:02 Első\n0:20 Második\n0:40 Harmadik",55),("a","a","0:00 A\n0:04 B\n0:30 C",55),("a","a","0:00 A\n0:20 B\n0:70 C",100)]:
   with self.assertRaises(ValueError):check_fields(title,desc,chapters,dur)
if __name__=="__main__":unittest.main()
