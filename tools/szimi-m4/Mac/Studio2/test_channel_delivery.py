import json,tempfile,unittest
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
  api.videos().list.return_value.execute.return_value=dict(items=[dict(id='abc',snippet=dict(channelId='ch'),status=self.status)])
  api.captions().list.return_value.execute.return_value=dict(items=[dict(id='hu',snippet=dict(language='hu',status='serving'))])
  api.videos().update.return_value.execute.return_value=dict(status=dict(privacyStatus='public'))
  mock=patch.multiple(c.yt,home=root/'home',root=root,account=MagicMock(return_value=(api,'ch','demo')),check=MagicMock(return_value=(video,srt,img,{})))
  mock.start();self.addCleanup(mock.stop)
  self.video=video
  self.original=img.parent/'v5.txt'
  self.draft=root/'Meres/Studio2/YouTube-adatlapok/2026-12-23/v5.txt'
  self.draft.parent.mkdir(parents=True)
  self.d=dict(channel='ch',day='2026-12-23',version=5,metadata='A\nB',imageHash=c.digest(img),action='inspect')
  self.d.update(key=c.run(self.d)['key'],action='upload',consent='private',rights=True,kids=False,paid=False,synthetic=False)
 def test_draft_private_payload_and_reset(self):
  raw='Új cím 🎄\nLeírás\n\n00:00 Eleje\n00:10 Közepe\n01:00 Vége\n\nSzimi\n#haul'
  self.draft.write_text(raw)
  d=dict(self.d,metadata=raw)
  files=c.yt.check.return_value[:3]
  c.yt.check.side_effect=lambda p,data:(*files,c.yt.metadata(data)[0])
  with self.assertRaises(c.yt.Problem):c.run(self.d) # Old screen.
  with self.assertRaises(c.yt.Problem):c.run(d) # Old approval.
  c.yt.account.assert_not_called()
  d['key']=c.run(dict(d,action='inspect'))['key']
  self.assertNotEqual(d['key'],self.d['key'])
  self.assertEqual(c.run(d)['video'],'abc')
  body=self.api.videos().insert.call_args.kwargs['body']
  self.assertEqual(body['status']['privacyStatus'],'private')
  self.assertEqual(body['snippet']['title'],'Új cím 🎄')
  self.assertEqual(body['snippet']['description'],raw.split('\n',1)[1])
  self.assertEqual(self.original.read_text(),'A\nB')
  self.assertTrue(c.run(dict(d,action='status'))['ready'])
  self.draft.write_text(self.original.read_text())
  c.yt.check.side_effect=None
  mismatch=c.run(dict(self.d,action='inspect'))
  self.assertNotIn('video',mismatch)
  self.assertNotIn('key',mismatch)
  self.assertIn('helyi szerkesztés',mismatch['message'])
  for op in ('status','publish'):
   with self.assertRaises(c.yt.Problem):
    c.run(dict(self.d,action=op,video='abc',consent='public',ads=True,midroll=True,copyright=True,suitable=True,playback=True))
  self.api.videos().insert.assert_called_once()
  self.api.videos().update.assert_not_called()
 def test_isolated_drafts_and_missing_original(self):
  d=dict(self.d,action='inspect')
  other=self.draft.with_name('v4.txt')
  other.write_text('Másik változat\nLeírás')
  other_day=self.draft.parent.parent/'2026-12-22/v5.txt'
  other_day.parent.mkdir()
  other_day.write_text('Másik nap\nLeírás')
  self.assertEqual(c.run(dict(d,metadataPath=str(other)))['key'],d['key'])
  self.original.rename(self.original.with_suffix('.bak'))
  with self.assertRaises(c.yt.Problem):c.run(dict(d,metadataPath=str(other),metadata=other.read_text()))
  self.draft.write_text('Új adatlap\nAlma')
  self.assertIn('key',c.run(dict(d,metadata=self.draft.read_text())))
  c.yt.account.assert_not_called()
 def test_invalid_draft_cannot_fall_back_to_original(self):
  d=dict(self.d,action='inspect')
  for contents in (b'',b'\xff'):
   self.draft.write_bytes(contents)
   with self.assertRaises(c.yt.Problem):c.run(d)
  self.draft.rename(self.draft.with_suffix('.bak'))
  for i,target in enumerate((self.original,self.draft.with_name('missing.txt'))):
   self.draft.symlink_to(target)
   with self.assertRaises(c.yt.Problem):c.run(d)
   self.draft.rename(self.draft.with_suffix(f'.link{i}'))
  self.draft.parent.rename(self.draft.parent.with_name('old'))
  self.draft.parent.symlink_to(self.original.parent,target_is_directory=True)
  with self.assertRaises(c.yt.Problem):c.run(d)
  c.yt.account.assert_not_called()
 def test_unusable_draft_blocks_inspection(self):
  d=dict(self.d,action='inspect')
  self.draft.hardlink_to(self.original)
  with self.assertRaises(c.yt.Problem):c.run(d)
  self.draft.rename(self.draft.with_suffix('.hardlink'))
  self.draft.write_bytes(b'a'*(1024*1024+1))
  with self.assertRaises(c.yt.Problem):c.run(dict(d,metadata=self.draft.read_text()))
  c.yt.account.assert_not_called()
 def test_draft_changes_during_check(self):
  def change(p,data):
   self.draft.write_text('Cím\nMegváltozott')
   return c.yt.check.return_value
  c.yt.check.side_effect=change
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  c.yt.account.assert_not_called()
  self.api.videos().insert.assert_not_called()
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
  self.assertEqual(c.run(dict(self.d,action='inspect')),dict(message=c.UNKNOWN_VIDEO))
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.api.videos().insert.assert_called_once()
  c.yt.account.assert_called_once()
 def test_caption_lost_response_never_replayed(self):
  def lost():
   receipt=json.loads(next(c.yt.home.glob('*.json')).read_text())
   self.assertTrue(receipt['studioCaptionAttempt'])
   self.assertEqual(receipt['id'],'abc')
   self.assertNotIn('caption',receipt)
   raise TimeoutError
  self.api.captions().insert.return_value.execute.side_effect=lost
  with self.assertRaises(TimeoutError):c.run(self.d)
  c.yt.account.reset_mock()
  for tracks in ([],[dict(id='hu',snippet=dict(language='hu',name='Magyar',status='serving'))]):
   self.api.captions().list.return_value.execute.return_value=dict(items=tracks)
   self.assertEqual(c.run(dict(self.d,action='inspect')),dict(message=c.UNKNOWN_CAPTION))
   for action in ('upload','status','publish'):
    with self.assertRaisesRegex(c.yt.Problem,'felirat feltöltése bizonytalan'):c.run(dict(self.d,action=action))
  c.yt.account.assert_not_called()
  self.api.videos().insert.assert_called_once()
  self.api.captions().insert.assert_called_once()
  self.api.videos().update.assert_not_called()
 def test_interrupted_caption_commit(self):
  original=c.yt.write
  def interrupted(path,state):
   if state.get('caption'):raise OSError('simulated disk failure')
   original(path,state)
  with patch.object(c.yt,'write',side_effect=interrupted):
   with self.assertRaises(OSError):c.run(self.d)
  self.assertEqual(c.run(dict(self.d,action='inspect')),dict(message=c.UNKNOWN_CAPTION))
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.api.captions().insert.return_value.execute.assert_called_once()
  self.api.videos().insert.assert_called_once()
 def test_caption_guard_must_be_saved_before_execute(self):
  original=c.yt.write
  def interrupted(path,state):
   if state.get('studioCaptionAttempt'):raise OSError('simulated disk failure')
   original(path,state)
  with patch.object(c.yt,'write',side_effect=interrupted):
   with self.assertRaises(OSError):c.run(self.d)
  self.api.captions().insert.return_value.execute.assert_not_called()
  self.api.captions().list.return_value.execute.return_value=dict(items=[])
  self.assertEqual(c.run(self.d)['video'],'abc')
  self.api.captions().insert.return_value.execute.assert_called_once()
  self.api.videos().insert.assert_called_once()
 def test_empty_video_id_blocks_subsequent_writes(self):
  self.api.videos().insert.return_value.next_chunk.return_value=None,dict(id='')
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.api.videos().insert.assert_called_once()
  self.api.thumbnails().set.assert_not_called()
  self.api.captions().insert.assert_not_called()
 def test_damaged_and_legacy_receipts(self):
  c.run(self.d)
  store=next(c.yt.home.glob('*.json'))
  complete=json.loads(store.read_text())
  complete.pop('studioCaptionAttempt')
  store.write_text(json.dumps(complete))
  self.assertEqual(c.run(dict(self.d,action='inspect'))['video'],'abc')
  self.assertTrue(c.run(dict(self.d,action='status'))['ready'])
  c.yt.account.reset_mock()
  del complete['caption']
  store.write_text(json.dumps(complete))
  self.assertEqual(c.run(dict(self.d,action='inspect')),dict(message=c.UNKNOWN_CAPTION))
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  for broken in ('{}','null','[','[]',json.dumps(dict(complete,started=False)),json.dumps(dict(complete,id=''))):
   store.write_text(broken)
   for action in ('inspect','upload'):
    with self.assertRaisesRegex(c.yt.Problem,'előzmény sérült'):c.run(dict(self.d,action=action))
   self.assertEqual(store.read_text(),broken)
  c.yt.account.assert_not_called()
  self.api.videos().insert.assert_called_once()
 def test_resume_before_thumbnail_checks_video_and_tracks(self):
  self.api.thumbnails().set.return_value.execute.side_effect=[TimeoutError(),{}]
  with self.assertRaises(TimeoutError):c.run(self.d)
  remote=self.api.videos().list.return_value.execute.return_value['items'][0]
  remote['id']='other'
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  remote['id']='abc'
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  self.api.captions().insert.assert_not_called()
  self.api.captions().list.return_value.execute.return_value=dict(items=[])
  self.assertEqual(c.run(self.d)['video'],'abc')
  self.api.videos().insert.assert_called_once()
  self.api.captions().insert.assert_called_once()
 def test_resume_and_publish(self):
  # Building an SDK request failed before execute(). No remote caption yet.
  insert=self.api.captions().insert
  insert.side_effect=[OSError(),insert.return_value]
  with self.assertRaises(OSError):c.run(self.d)
  with self.assertRaises(c.yt.Problem):c.run(self.d)
  tracks=self.api.captions().list.return_value.execute.return_value
  self.api.captions().list.return_value.execute.return_value=dict(items=[])
  self.assertEqual(c.run(self.d)['video'],'abc')
  insert.return_value.execute.assert_called_once()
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
 def test_control(self):
  w=c.worker
  w.yt.home.mkdir(parents=True,exist_ok=True)
  p=w.Progress(dict(self.d,transferID='abc'))
  def send(action,token='abc'):
   w.atomic(w.yt.home/'transfer-control.json',dict(transferID=token,command=action))
  send('stop','old')
  p.checkpoint('video','ok')
  send('pause')
  def resume(_):
   self.assertEqual(json.loads((w.yt.home/'transfer.json').read_text())['phase'],'paused')
   send('run')
  with patch.object(w.time,'sleep',resume):p.checkpoint('video','ok')
  self.assertEqual(json.loads((w.yt.home/'transfer.json').read_text())['phase'],'video')
  send('stop')
  with self.assertRaises(w.Stopped):p.checkpoint('video','ok')
 def test_release_controls(self):
  import time
  c.run(self.d)
  schedule=dict(self.public_request(),action='schedule',consent='scheduled',when=int(time.time())+3600)
  undo=dict(self.d,action='retract',video='abc',consent='private-again')
  for bad in (dict(schedule,when=1),dict(schedule,ads=False),dict(schedule,consent='public'),undo):
   with self.assertRaises(c.yt.Problem):c.run(bad)
  update=self.api.videos().update
  update.assert_not_called()
  def apply():
   body=update.call_args.kwargs['body']
   self.status.pop('publishAt',None)
   self.status.update(body['status'])
   return body
  update.return_value.execute.side_effect=apply
  c.run(schedule)
  status=c.run(dict(self.d,action='status'))
  self.assertEqual(status['scheduled'],c.yt.future_date(schedule['when']))
  self.assertFalse(status['ready'])
  self.assertEqual(status['visibility'],'private')
  for bad in (schedule,dict(undo,video='other'),dict(undo,consent='public')):
   with self.assertRaises(c.yt.Problem):c.run(bad)
  update.assert_called_once()
  c.run(undo)
  self.assertNotIn('publishAt',self.status)
  self.status['privacyStatus']='public'
  update.return_value.execute.side_effect=lambda:None
  with self.assertRaises(c.yt.Problem):c.run(undo)
  update.return_value.execute.side_effect=apply
  c.run(undo)
  self.assertEqual(self.status['privacyStatus'],'private')
 def public_request(self):
  return dict(self.d,action='publish',video='abc',consent='public',ads=True,midroll=True,copyright=True,suitable=True,playback=True)
 def test_ambiguous_publish_is_not_replayed_after_stale_private_status(self):
  c.run(self.d)
  store=next(c.yt.home.glob('*.json'))
  def lost():
   self.assertIs(json.loads(store.read_text()).get('studioPublishAttempt'),True)
   raise TimeoutError
  self.api.videos().update.return_value.execute.side_effect=lost
  with self.assertRaises(TimeoutError):c.run(self.public_request())
  # A separately reloaded receipt must protect against eventual consistency.
  self.assertFalse(c.run(dict(self.d,action='status'))['ready'])
  with self.assertRaises(c.yt.Problem):c.run(self.public_request())
  self.status['privacyStatus']='public'
  remote=c.run(dict(self.d,action='status'))
  self.assertIn('public',remote['message'])
  self.assertFalse(remote['ready'])
  self.api.videos().update.return_value.execute.assert_called_once()
  self.api.videos().insert.assert_called_once()
 def test_successful_publish_is_single_use_even_if_read_still_says_private(self):
  c.run(self.d)
  self.assertIn('public',c.run(self.public_request())['message'])
  with self.assertRaises(c.yt.Problem):c.run(self.public_request())
  self.assertFalse(c.run(dict(self.d,action='status'))['ready'])
  self.api.videos().update.assert_called_once()
 def test_publish_marker_must_be_saved_before_execute(self):
  c.run(self.d)
  with patch.object(c.yt,'write',side_effect=OSError('disk')):
   with self.assertRaises(OSError):c.run(self.public_request())
  self.api.videos().update.return_value.execute.assert_not_called()
  c.run(self.public_request())
  self.api.videos().update.return_value.execute.assert_called_once()
 def test_publish_rechecks_receipt_under_shared_lock(self):
  c.run(self.d)
  store=next(c.yt.home.glob('*.json'))
  completed=json.loads(store.read_text())
  def race(*args):
   store.write_text(json.dumps(dict(completed,studioPublishAttempt=True)))
   return self.api,'ch','demo'
  c.yt.account.side_effect=race
  with self.assertRaises(c.yt.Problem):c.run(self.public_request())
  self.api.videos().update.assert_not_called()
 def test_mismatched_remote_video_is_not_ready_or_publishable(self):
  c.run(self.d)
  self.api.videos().list.return_value.execute.return_value['items'][0]['id']='different'
  for d in (dict(self.d,action='status'),self.public_request()):
   with self.assertRaises(c.yt.Problem):c.run(d)
  self.api.videos().update.assert_not_called()
 def test_malformed_publish_receipt_rejected(self):
  c.run(self.d)
  store=next(c.yt.home.glob('*.json'))
  completed=json.loads(store.read_text())
  for flag in (1,False,'yes',None):
   store.write_text(json.dumps(dict(completed,studioPublishAttempt=flag)))
   with self.assertRaisesRegex(c.yt.Problem,'előzmény sérült'):c.run(self.public_request())
  self.api.videos().update.assert_not_called()
 def test_receipt_caption_cannot_change_while_waiting_for_publish_lock(self):
  c.run(self.d)
  store=next(c.yt.home.glob('*.json'))
  completed=json.loads(store.read_text())
  def race(*args):
   store.write_text(json.dumps(dict(completed,caption='other')))
   self.api.captions().list.return_value.execute.return_value['items'][0]['id']='other'
   return self.api,'ch','demo'
  c.yt.account.side_effect=race
  with self.assertRaises(c.yt.Problem):c.run(self.public_request())
  self.api.videos().update.assert_not_called()
 def test_second_click_while_publish_in_flight_cannot_send(self):
  c.run(self.d)
  def in_flight():
   with self.assertRaises(BlockingIOError):c.run(self.public_request())
   return dict(status=dict(privacyStatus='public'))
  self.api.videos().update.return_value.execute.side_effect=in_flight
  c.run(self.public_request())
  self.api.videos().update.assert_called_once()
  self.api.videos().update.return_value.execute.assert_called_once()
 def test_shared_helper_without_studio_key_keeps_legacy_receipt(self):
  c.run(self.d)
  store=next(c.yt.home.glob('*.json'))
  legacy={k:v for k,v in json.loads(store.read_text()).items() if not k.startswith('studio')}
  store.write_text(json.dumps(legacy))
  d=dict(project='Videok/2026-12-23',version=5,action='publish',approved=True,confirmedID='abc',channel='ch')
  self.assertIn('public',c.yt.main(d))
  self.api.videos().update.return_value.execute.assert_called_once()
  self.assertEqual(json.loads(store.read_text()),legacy)
 def test_transfer_private_only(self):
  for change in (dict(action='publish'),dict(consent='public'),dict(rights=False),dict(kids=0),dict(key='')):
   with self.assertRaises(c.yt.Problem):c.worker.enqueue(dict(self.d,**change))
  self.api.videos().insert.assert_not_called()
 def test_worker_progress_and_complete(self):
  req=self.api.videos().insert.return_value
  req.resumable_uri='https://www.googleapis.com/upload/youtube/v3/videos?upload_id=test'
  req.next_chunk.side_effect=[(MagicMock(resumable_progress=2),None),(MagicMock(resumable_progress=8),None),(None,dict(id='abc'))]
  path=c.yt.home/'transfer.json'
  reports=[]
  save=c.worker.atomic
  def record(file,data):
   save(file,data)
   if file==path:reports.append(json.loads(file.read_text()))
  c.yt.home.mkdir(exist_ok=True)
  with (c.yt.home/'transfer.lock').open('a') as lock,patch.object(c.worker,'atomic',side_effect=record),patch.object(c.worker.time,'monotonic',side_effect=[1,3]):
   c.worker.work(self.d,lock.fileno(),c.run)
  self.assertEqual([x['phase'] for x in reports],['video','video','video','thumbnail','caption','processing','done'])
  self.assertEqual(reports[2]['speed'],3)
  self.assertEqual(reports[2]['sent'],8)
  self.assertNotIn('upload_id',str(reports))
  self.assertFalse(reports[-1]['active'])
  self.api.videos().update.assert_not_called()
 def test_restart_requires_same_channel_and_bytes(self):
  req=self.api.videos().insert.return_value
  url='https://www.googleapis.com/upload/youtube/v3/videos?upload_id=offline'
  req.resumable_uri=url
  req.next_chunk.side_effect=[(MagicMock(resumable_progress=3),None),RuntimeError('interrupt')]
  with self.assertRaises(RuntimeError):c.run(self.d,c.worker.Progress(self.d))
  self.assertTrue(c.run(dict(self.d,action='inspect'))['resume'])
  with self.assertRaises(c.yt.Problem):c.run(dict(self.d,channel='other'),c.worker.Progress(self.d))
  with self.assertRaises(c.yt.Problem):c.run(dict(self.d,paid=True),c.worker.Progress(self.d))
  req.resumable_uri=None
  req.next_chunk.side_effect=[(None,dict(id='abc'))]
  self.assertEqual(c.run(self.d,c.worker.Progress(self.d))['video'],'abc')
  self.assertEqual(req.resumable_uri,url)
  self.assertTrue(req._in_error_state)
  self.api.videos().update.assert_not_called()
 def test_retry_queries_server(self):
  req=self.api.videos().insert.return_value
  req.resumable_uri='https://www.googleapis.com/upload/youtube/v3/videos?upload_id=offline'
  req.next_chunk.side_effect=[TimeoutError(),(None,dict(id='abc'))]
  with patch.object(c.worker.time,'sleep') as sleep:
   c.run(self.d,c.worker.Progress(self.d))
  sleep.assert_called_once_with(2)
  self.assertTrue(req._in_error_state)
  self.api.videos().insert.assert_called_once()
 def test_invalid_upload_destination(self):
  for u in ['http://www.googleapis.com','https://www.googleapis.com@other.invalid','https://www.googleapis.com.evil.invalid','https://localhost','https://www.googleapis.com:444']:
   self.assertFalse(c.worker.valid_session(u+'/upload/youtube/v3/videos?upload_id=x'))
 def test_double_click_excluded(self):
  c.yt.home.mkdir(exist_ok=True)
  with (c.yt.home/'transfer.lock').open('a') as lock:
   c.fcntl.flock(lock,c.fcntl.LOCK_EX)
   with self.assertRaises(BlockingIOError):c.worker.enqueue(self.d)
  self.api.videos().insert.assert_not_called()
 def test_recover_only_original_active_session(self):
  import time
  w=c.worker
  req=self.api.videos().insert.return_value
  req.resumable_uri='https://www.googleapis.com/upload/youtube/v3/videos?upload_id=test'
  req.next_chunk.side_effect=[(MagicMock(resumable_progress=2),None),RuntimeError()]
  with self.assertRaises(RuntimeError):c.run(self.d,w.Progress(self.d))
  w.atomic(c.yt.home/'transfer-consent.json',{k:v for k,v in self.d.items() if k!='metadata'})
  with patch.object(w,'enqueue') as enqueue:
   w.recover(c.active_metadata,c.receipt)
   enqueue.assert_called_once_with(dict(self.d,resumeOnly=True))
   enqueue.reset_mock()
   with patch.object(w.time,'time',return_value=time.time()+90000):w.recover(c.active_metadata,c.receipt)
   w.Progress(self.d).report('done','done',False)
   w.recover(c.active_metadata,c.receipt)
   enqueue.assert_not_called()
  with self.assertRaises(c.yt.Problem):c.run(dict(self.d,version=6,resumeOnly=True),w.Progress(self.d))
 def test_no_session_no_automatic_insert(self):
  with self.assertRaises(c.yt.Problem):c.run(dict(self.d,resumeOnly=True),c.worker.Progress(self.d))
  self.api.videos().insert.assert_not_called()
if __name__=='__main__':unittest.main()
