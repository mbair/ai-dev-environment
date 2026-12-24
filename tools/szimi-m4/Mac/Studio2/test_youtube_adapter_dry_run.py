import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import youtube_adapter_dry_run as y
class AdapterDryRun(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();p=Path(self.t.name)
  self.files=(p/"local.mp4",p/"local.srt",p/"local.jpg")
  self.files[0].write_bytes(b"synthetic-video")
  self.files[1].write_text("1\n00:00:00,000 --> 00:00:01,000\nPróba\n",encoding="utf-8")
  self.files[2].write_bytes(b"synthetic-image")
  self.d=dict(title="Teszt",description="00:00 Első\n00:10 Második\n00:20 Harmadik",kids=False,paid=False,synthetic=False)
 def tearDown(self):self.t.cleanup()
 def test_full_sdk_request_construction(self):
  with patch.object(y.legacy,"account",side_effect=AssertionError("No account")):
   r=y.exercise(self.files,30,self.d)
  self.assertEqual(r["calls"],["video","thumbnail","caption"])
  self.assertEqual(r["networkRequests"],0);self.assertEqual(r["publicUpdates"],0)
 def test_legacy_rejects_empty_chapters(self):
  with self.assertRaises(y.legacy.Problem):y.exercise(self.files,30,dict(self.d,description="Próba"))
 def test_required_answers_and_time(self):
  with self.assertRaises(ValueError):y.exercise(self.files,30,dict(self.d,kids=None))
  with self.assertRaises(ValueError):y.exercise(self.files,29,self.d)
 def test_no_transport(self):
  with self.assertRaises(AssertionError):y.DeniedHTTP().request("never")
if __name__=="__main__":unittest.main()
