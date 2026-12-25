import unittest, copy
import engine as e
import delivery_trial as d
class Fake:
 def __init__(self):self.calls=[];self.remote=None;self.cap=None;self.fail=None
 def channel(self):return "test-channel"
 def create_private(self,package,key):
  self.calls.append("create");self.remote=dict(id="mock-video",channel=self.channel(),privacy="private",processed=True,captionReady=True,scheduled=False,key=key)
  if self.fail=="create":raise d.Uncertain("timeout")
  return self.remote["id"]
 def status(self,vid):return dict(self.remote)
 def thumbnail(self,*args):
  self.calls.append("thumbnail")
  if self.fail=="thumbnail":raise RuntimeError("quota")
 def caption(self,*args):
  self.calls.append("caption");self.cap="mock-caption"
  if self.fail=="caption":raise d.Uncertain("timeout")
  return self.cap
 def make_public(self,vid):
  self.calls.append("public");self.remote["privacy"]="public"
  if self.fail=="public":raise d.Uncertain("timeout")
 def find_by_key(self,key):return self.remote if self.remote and self.remote["key"]==key else None
 def find_caption(self,*args):return self.cap
class DeliveryTests(unittest.TestCase):
 def setUp(self):
  self.client=Fake();self.state={};self.saved=[]
  self.package={"technicalOnly":False,"artifacts":[dict(kind=k,verified=True,sha256="a"*64) for k in ("video","subtitle","thumbnail","metadata")]}
  # Explicit mock fixture only. Nothing here is an actual publication approval.
  self.dec={"kids":False,"paid":False,"synthetic":False};self.target="test-channel"
  self.approval=e.fingerprint(d.approved_payload(self.package,self.dec,True,self.target))
 def save(self,s):self.saved.append(copy.deepcopy(s))
 def upload(self,approval=None):return d.upload(self.state,self.package,self.dec,True,self.target,self.approval if approval is None else approval,self.client,self.save)
 def test_approval(self):
  with self.assertRaises(ValueError):self.upload("wrong")
  self.assertEqual(self.client.calls,[])
  self.package["technicalOnly"]=True
  with self.assertRaises(ValueError):self.upload()
 def test_private(self):
  self.upload();self.upload();self.assertEqual(self.client.calls,["create","thumbnail","caption"]);self.assertEqual(self.state["phase"],"private")
 def test_uncertain_create(self):
  self.client.fail="create"
  with self.assertRaises(d.Uncertain):self.upload()
  with self.assertRaises(d.Uncertain):self.upload()
  self.assertEqual(self.client.calls,["create"])
  d.reconcile(self.state,self.client,self.save);self.upload();self.assertEqual(self.client.calls.count("create"),1)
 def test_uncertain_caption(self):
  self.client.fail="caption"
  with self.assertRaises(d.Uncertain):self.upload()
  with self.assertRaises(d.Uncertain):self.upload()
  d.reconcile(self.state,self.client,self.save);self.upload()
  self.assertEqual(self.client.calls,["create","thumbnail","caption"])
 def test_public_separate(self):
  self.upload();checks=dict(quality4K=True,rights=True,monetization=True,adSuitability=True)
  with self.assertRaises(ValueError):d.publish(self.state,self.target,"wrong",checks,self.client,self.save)
  x=e.fingerprint(dict(key=self.state["key"],video=self.state["video"],target=self.target,manual=checks))
  d.publish(self.state,self.target,x,checks,self.client,self.save)
  self.assertEqual(self.state["phase"],"public");self.assertEqual(self.client.calls[-1],"public")
 def test_thumbnail_retry_does_not_duplicate_video(self):
  self.client.fail="thumbnail"
  with self.assertRaises(RuntimeError):self.upload()
  self.assertEqual(self.state["phase"],"video")
  self.client.fail=None;self.upload()
  self.assertEqual(self.client.calls,["create","thumbnail","thumbnail","caption"])
 def test_channel_loss_and_wrong_package_reconciliation(self):
  self.client.fail="create"
  with self.assertRaises(d.Uncertain):self.upload()
  original=self.client.channel;self.client.channel=lambda:"other"
  with self.assertRaises(ValueError):d.reconcile(self.state,self.client,self.save)
  self.client.channel=original
  self.client.remote["key"]="other"
  with self.assertRaises(d.Uncertain):d.reconcile(self.state,self.client,self.save)
  self.assertEqual(self.client.calls,["create"])
 def test_public_uncertainty_never_reuploads(self):
  self.upload();checks=dict(quality4K=True,rights=True,monetization=True,adSuitability=True)
  x=e.fingerprint(dict(key=self.state["key"],video=self.state["video"],target=self.target,manual=checks))
  self.client.fail="public"
  with self.assertRaises(d.Uncertain):d.publish(self.state,self.target,x,checks,self.client,self.save)
  self.assertEqual(self.state["phase"],"publishing")
  with self.assertRaises(d.Uncertain):self.upload()
  d.reconcile(self.state,self.client,self.save)
  self.assertEqual(self.state["phase"],"public")
  self.assertEqual(self.client.calls,["create","thumbnail","caption","public"])
 def test_auth_failure_before_any_write(self):
  self.client.channel=lambda:(_ for _ in ()).throw(RuntimeError("expired"))
  with self.assertRaises(RuntimeError):self.upload()
  self.assertFalse(self.saved);self.assertFalse(self.client.calls)
 def test_changed_package(self):
  self.upload();self.package["artifacts"][0]["sha256"]="b"*64
  new=e.fingerprint(d.approved_payload(self.package,self.dec,True,self.target))
  with self.assertRaises(ValueError):self.upload(new)
  self.assertEqual(self.client.calls.count("create"),1)
if __name__=="__main__":unittest.main()
