import tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import channel_delivery as c

class ChannelDelivery(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  root=Path(tmp.name).resolve()
  p=root/'Videok/2026-12-23';folder=p/'Final-v5';folder.mkdir(parents=True)
  video=folder/'test.mp4';srt=folder/'test.srt';img=p/'YouTube/Szimi-Haul-v5-indexkep.jpg'
  img.parent.mkdir()
  for f in (video,srt,img):f.write_bytes(b'local fixture')
  (img.parent/'v5.txt').write_text('A\nB')
  self.api=api=MagicMock()
  api.videos().insert.return_value.next_chunk.return_value=None,dict(id='abc')
  api.captions().insert.return_value.execute.return_value=dict(id='hu')
  self.status=dict(privacyStatus='private',uploadStatus='processed')
  api.videos().list.return_value.execute.return_value=dict(items=[dict(snippet=dict(channelId='ch'),status=self.status)])
  api.captions().list.return_value.execute.return_value=dict(items=[dict(id='hu',snippet=dict(language='hu',status='serving'))])
  api.videos().update.return_value.execute.return_value=dict(status=dict(privacyStatus='public'))
  mock=patch.multiple(c.yt,home=root/'home',root=root,account=MagicMock(return_value=(api,'ch','demo')),check=MagicMock(return_value=(video,srt,img,{})))
  mock.start();self.addCleanup(mock.stop)
  self.video=video
  self.d=dict(channel='ch',day='2026-12-23',version=5,metadata='A\nB',imageHash=c.digest(img),action='inspect')
  self.d.update(key=c.run(self.d)['key'],action='upload',consent='private',rights=True,kids=False,paid=False,synthetic=False)
 def test_inspect_windows_metadata(self):
  raw='Cím\r\nBevezetés\r\n00:00 Eleje\r\n00:15 Közepe\r\n01:23 Vége'
  (self.video.parent.parent/'YouTube/v5.txt').write_bytes(raw.encode())
  d=dict(self.d,action='inspect',metadata=raw)
  self.assertIn('key',c.run(d))
  self.assertEqual(c.yt.check.call_args.args[1]['description'],raw.split('\r\n',1)[1].replace('\r\n','\n'))
  with self.assertRaises(c.yt.Problem):c.run(dict(d,metadata=raw+'!'))
  c.yt.account.assert_not_called()
 def test_never_skip_displayed_chapter(self):
  for extra in ('1:02:03 Később',' 00:45 Utolsó'):
   raw='Videó\n00:00 A\n00:10 B\n00:20 C\n'+extra
   (self.video.parent.parent/'YouTube/v5.txt').write_text(raw)
   with self.assertRaises(c.yt.Problem):c.run(dict(self.d,action='inspect',metadata=raw))
 def test_inspect_previous_delivery_requires_new_status(self):
  d=dict(self.d,action='inspect')
  self.assertNotIn('video',c.run(d))
  c.run(self.d)
  c.yt.account.reset_mock()
  result=c.run(d)
  self.assertEqual(result['video'],'abc')
  self.assertFalse(result['ready'])
  self.video.write_bytes(b'changed content')
  self.assertNotIn('video',c.run(d))
  c.yt.account.assert_not_called()
  self.api.videos().insert.assert_called_once()
  self.api.videos().update.assert_not_called()
 def test_permissions(self):
  for change in (dict(rights=False),dict(kids=None),dict(consent='public'),dict(key='other'),dict(channel='other')):
   with self.assertRaises(c.yt.Problem):c.run(dict(self.d,**change))
  c.yt.account.return_value=(self.api,'wrong','demo')
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.video.write_bytes(b'changed')
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.api.videos().insert.assert_not_called()
 def test_unknown(self):
  self.api.videos().insert.return_value.next_chunk.side_effect=TimeoutError
  with self.assertRaises(TimeoutError):c.run(self.d)
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.api.videos().insert.assert_called_once()
 def test_resume_and_publish(self):
  self.api.captions().insert.return_value.execute.side_effect=[OSError(),dict(id='hu')]
  with self.assertRaises(OSError):c.run(self.d)
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  tracks=self.api.captions().list.return_value.execute.return_value
  self.api.captions().list.return_value.execute.return_value=dict(items=[])
  self.assertEqual(c.run(self.d)['video'],'abc')
  self.api.captions().list.return_value.execute.return_value=tracks
  self.api.videos().insert.assert_called_once()
  self.api.thumbnails().set.assert_called_once()
  self.assertTrue(c.run(dict(self.d,action='status'))['ready'])
  d=dict(self.d,action='publish',video='abc',consent='public',ads=True,midroll=True,copyright=True,suitable=True,playback=True)
  for change in (dict(ads=False),dict(video='wrong'),dict(consent='private')):
   with self.assertRaises(c.yt.Problem):c.run(dict(d,**change))
  self.status['publishAt']='tomorrow'
  with self.assertRaises(c.yt.Problem):c.run(d)
  self.api.videos().update.assert_not_called()
  self.status.pop('publishAt')
  c.run(d)
  self.api.videos().update.assert_called_once()
if __name__=='__main__':unittest.main()
