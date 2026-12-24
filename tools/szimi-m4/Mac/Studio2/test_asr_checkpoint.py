import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import engine as e
import asr_checkpoint as a

class CheckpointTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.base=Path(self.tmp.name);self.p=e.project(self.base,e.create(self.base,"cache")["id"])
  self.src=self.p/"sources"/"source.mov";self.src.write_bytes(b"fixture")
  self.profile=patch.object(a,"profile",return_value={"model":"test1"});self.profile.start()
  self.calls=0
 def tearDown(self):
  self.profile.stop();self.tmp.cleanup()
 def run_asr(self,folder):
  self.calls+=1
  (folder/"transcript.json").write_text(json.dumps({"text":"Teszt","segments":[{"start":0,"end":1,"text":"Teszt"}]}))
  (folder/"mlx.json").write_text(json.dumps({"media_s":2,"model":"large-v3","device":"Device(gpu, 0)"}))
  (folder/"metal.json").write_text(json.dumps({"metal":"fixture"}))
 def use(self,name):
  f=self.p/"revisions"/name;f.mkdir()
  return a.transcribe(self.p,self.src,f,lambda:self.run_asr(f))[1]
 def test_resume_and_model_change(self):
  self.assertFalse(self.use("a"));self.assertTrue(self.use("b"));self.assertEqual(self.calls,1)
  self.profile.stop()
  self.profile=patch.object(a,"profile",return_value={"model":"test2"});self.profile.start()
  self.assertFalse(self.use("c"));self.assertEqual(self.calls,2)
 def test_tamper_and_input_change(self):
  self.assertFalse(self.use("a"))
  cached=next((self.p/"work/asr-cache").glob("*/run-*/transcript.json"));cached.write_text("corrupt")
  self.assertFalse(self.use("b"));self.assertEqual(cached.read_text(),"corrupt")
  self.src.write_bytes(b"changed")
  self.assertFalse(self.use("c"));self.assertEqual(self.calls,3)
 def test_interrupted_no_manifest(self):
  f=self.p/"revisions"/"a";f.mkdir()
  def fail():self.run_asr(f);raise RuntimeError("interrupted")
  with self.assertRaises(RuntimeError):a.transcribe(self.p,self.src,f,fail)
  self.assertFalse(self.use("b"));self.assertEqual(self.calls,2)
 def test_invalid_time(self):
  f=self.p/"revisions"/"a";f.mkdir();self.run_asr(f)
  (f/"transcript.json").write_text(json.dumps({"text":"Teszt","segments":[{"start":0,"end":999,"text":"Teszt"}]}))
  with self.assertRaises(ValueError):a.valid(f)

if __name__=="__main__":unittest.main()
