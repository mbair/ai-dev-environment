from youtube_studio import *
from unittest.mock import MagicMock
from tempfile import TemporaryDirectory
d={'version':5,'title':'Próba','description':'00:00 Eleje\n00:20 Második\n01:10 Utolsó','kids':False,'synthetic':False,'paid':False}
s,chapters=metadata(d)
assert chapters==[0,20,70]
for desc in ('','00:01 Eleje\n00:20 Második\n00:40 Utolsó','00:00 A\n00:05 B\n00:20 C'):
 try:metadata(dict(d,description=desc))
 except Problem:pass
 else:raise AssertionError
with TemporaryDirectory() as t:
 p=Path(t)
 for n in ('clip.mp4','hu.srt','cover.png'):(p/n).write_bytes(b'test')
 args=(p/'clip.mp4',p/'hu.srt',p/'cover.png',s)
 api=MagicMock()
 api.videos().insert.return_value.next_chunk.return_value=(None,{'id':'abc'})
 api.captions().insert.return_value.execute.return_value={'id':'cap'}
 store=p/'record.json'
 assert deliver(api,store,{},d,args)=='abc'
 state=json.loads(store.read_text())
 assert state['caption']=='cap' and state['thumbnail']
 assert api.videos().insert.call_args.kwargs['body']['status']['privacyStatus']=='private'
 assert deliver(api,store,state,d,args)=='abc' and api.videos().insert.call_count==1
 real=build('youtube','v3',credentials=Credentials(token='offline'),static_discovery=True)
 for name,method in [('videos','insert'),('captions','insert'),('thumbnails','set')]:
  params=getattr(getattr(api,name)(),method).call_args.kwargs
  req=getattr(getattr(real,name)(),method)(**params)
  assert req.uri.startswith('https://')
print('Offline checks OK')
with TemporaryDirectory() as t:
 f=Path(t)/'check.srt'
 cue='1\n00:00:00,000 --> 00:00:01,000\nPróba'
 f.write_text(cue)
 assert validate_srt(f,2)==1
 for bad in ('',cue+'\n\n2\nhibás',cue+'\n\n'+cue,cue.replace('01,000','03,000')):
  f.write_text(bad)
  try:validate_srt(f,2)
  except Problem:pass
  else:raise AssertionError
print('SRT checks OK')
