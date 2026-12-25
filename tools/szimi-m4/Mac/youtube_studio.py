"""Local publishing helper. No credentials in project files or command arguments."""
import sys,json,os,re,subprocess as sp,fcntl,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'.local/youtube'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
from keyring.backends.macOS import Keyring
scope=['https://www.googleapis.com/auth/youtube.force-ssl']
service='hu.beautybyszimi.desktop.youtube'
home=Path.home()/'Library/Application Support/Szimi Studio/YouTube'
class Problem(Exception):pass
def require(ok,msg):
 if not ok: raise Problem(msg)
def write(path,data):
 tmp=path.with_suffix('.tmp')
 tmp.write_text(json.dumps(data,ensure_ascii=False))
 tmp.replace(path)
def account(client=None):
 keychain=Keyring()
 if client:
  config=json.loads(Path(client).read_text())
  c=config.get('installed',{})
  require(c.get('auth_uri')=='https://accounts.google.com/o/oauth2/auth' and c.get('token_uri')=='https://oauth2.googleapis.com/token','A Google-tól letöltött asztali OAuth JSON szükséges.')
  flow=InstalledAppFlow.from_client_config(config,scope,autogenerate_code_verifier=True)
  credentials=flow.run_local_server(host='127.0.0.1',port=0,timeout_seconds=300,authorization_prompt_message=None,access_type='offline',prompt='consent select_account',success_message='Visszaterhetsz a Szimi Studioba.')
  require(credentials.refresh_token,'Hiányzó Google-engedély.')
 else:
  raw=keychain.get_password(service,'channel')
  require(raw,'Először csatlakoztasd a csatornát.')
  credentials=Credentials.from_authorized_user_info(json.loads(raw),scope)
 require(credentials.refresh_token and credentials.token_uri=='https://oauth2.googleapis.com/token','Csatlakoztasd újra a csatornát a Google-csatlakozás gombbal.')
 # Verify offline access before replacing a saved session.
 renewed=bool(client or not credentials.valid)
 if renewed:credentials.refresh(Request())
 api=build('youtube','v3',credentials=credentials,static_discovery=True)
 channels=api.channels().list(part='snippet',mine=True).execute()['items']
 require(len(channels)==1,'Pontosan egy YouTube-csatornát válassz.')
 ch=channels[0]
 if renewed:keychain.set_password(service,'channel',credentials.to_json())
 return api,ch['id'],ch['snippet']['title']
def metadata(d):
 title=d['title'].strip();desc=d['description'].strip()
 require(0<len(title)<=100 and 0<len(desc.encode())<=5000 and not re.search('[<>]',title+desc),'Ellenőrizd a címet és a leírást.')
 chapters=[int(m)*60+int(s) for m,s in re.findall(r'(?m)^(\d+):([0-5]\d)[ \t]+\S',desc)]
 require(len(chapters)>=3 and chapters[0]==0 and all(b-a>=10 for a,b in zip(chapters,chapters[1:])),'Legalább három fejezet kell 00:00-tól, legalább 10 másodpercenként.')
 return dict(title=title,description=desc,defaultLanguage='hu',defaultAudioLanguage='hu',categoryId='22'),chapters
def check(p,d):
 snippet,chapters=metadata(d)
 n=d['version'];require(type(n)==int and n>0,'Nincs előzetes.')
 base=p/f'Final-v{n}'/f'Haul-v{n}-4K60'
 video=base.with_suffix('.mp4');srt=base.with_suffix('.hu.srt');img=Path(d['image'])
 issues=[]
 if not video.is_file():issues.append(f'Hiányzik a végleges v{n} videó.')
 if not srt.is_file():issues.append('Hiányzik a végleges magyar SRT.')
 if not img.is_file():issues.append('Válassz indexképet.')
 require(not issues,' '.join(issues))
 require(not video.is_symlink() and not srt.is_symlink() and img.suffix.lower() in ['.png','.jpg','.jpeg'] and img.stat().st_size<=2097152,'Legfeljebb 2 MiB-os JPG vagy PNG kell.')
 props=sp.check_output(['sips','-g','pixelWidth','-g','pixelHeight','-g','format',img],text=True)
 w,h=[int(t) for t in re.findall(r'pixel\w+: (\d+)',props)]
 require(w>=1280 and w*9==16*h and re.search(r'format: (png|jpeg)',props),'16:9 arányú, legalább 1280 × 720-as indexkép szükséges.')
 info=json.loads(sp.check_output([root/'.local/bin/ffprobe','-v','error','-show_streams','-show_format','-of','json',video]))
 duration=float(info['format']['duration'])
 require(any(x.get('width')==3840 and x.get('height')==2160 and x.get('avg_frame_rate')=='60/1' for x in info['streams']) and any(x['codec_type']=='audio' for x in info['streams']),'Ellenőrizd a 4K60 videót és a hangot.')
 require(chapters[-1]+10<=duration,'Túl rövid az utolsó fejezet.')
 validate_srt(srt,duration)
 return video,srt,img,snippet
def validate_srt(srt,duration):
 text=srt.read_text(encoding='utf-8-sig').strip()
 blocks=re.split(r'\n[ \t]*\n+',text)
 end=0
 stamp=r'(\d\d):([0-5]\d):([0-5]\d),(\d{3})'
 def sec(h,m,s,x):return int(h)*3600+int(m)*60+int(s)+int(x)/1000
 for i,block in enumerate(blocks,1):
  lines=block.splitlines()
  m=re.fullmatch(stamp+' --> '+stamp,lines[1]) if len(lines)>2 else None
  require(m and lines[0].strip().isdigit() and block.count('-->')==1 and any(x.strip() for x in lines[2:]),f'Hibás SRT blokk ({i}).')
  t=m.groups()
  begin,stop=sec(*t[:4]),sec(*t[4:])
  require(end<=begin<stop<=duration+.05,f'Hibás felirat-időzítés ({i}).')
  end=stop
 return len(blocks)
def preview(p,d):
 _,chapters=metadata(d)
 v=d['version']
 require(type(v)==int and v>0,'Nincs előzetes.')
 base=p/'04-Elozetes'/f'Szimi-Haul-v{v}'
 movie=base.with_suffix('.mp4')
 require(movie.is_file(),'Nincs ilyen előzetes.')
 duration=float(sp.check_output([root/'.local/bin/ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',movie]))
 require(chapters[-1]+10<=duration,'A fejezetek túlnyúlnak az előzetesen.')
 count=validate_srt(base.with_suffix('.hu.srt'),duration)
 return f'Előzetes • {duration:.1f} mp • {len(chapters)} fejezet • {count} feliratblokk. A szöveg és az időzítések formátuma rendben.'
def future_date(value):
 from datetime import datetime,timezone
 import time
 require(type(value) is int and time.time()+60<value<253402300799,'Az időpont legalább egy perccel későbbi legyen.')
 return datetime.fromtimestamp(value,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def deliver(api,store,state,d,files,progress=None):
 video,srt,img,snippet=files
 body=dict(snippet=snippet,status=dict(privacyStatus='private',selfDeclaredMadeForKids=d['kids'],containsSyntheticMedia=d['synthetic'],license='youtube'),paidProductPlacementDetails={'hasPaidProductPlacement':d['paid']})
 signature=hashlib.sha256(json.dumps([body,[(str(f),f.stat().st_size,f.stat().st_mtime_ns) for f in files[:3]]],sort_keys=True).encode()).hexdigest()
 require(state.get('signature',signature)==signature,'Megváltozott a csomag. Ellenőrizd a korábbi feltöltést.')
 if not state.get('id'):
  require(not state.get('started') or (progress is not None and state.get('studioSession')),'A korábbi feltöltés eredménye bizonytalan. Ellenőrizd a csatornát az ismétlés előtt.')
  if progress:progress.checkpoint("check","Feltöltés előkészítése")
  req=api.videos().insert(part='snippet,status,paidProductPlacementDetails',body=body,media_body=MediaFileUpload(str(video),mimetype='video/mp4',chunksize=8388608,resumable=True))
  state.update(started=True,signature=signature);write(store,state)
  result=None
  if progress is not None:
   result=progress.transfer(req,state,store,video)
  else:
   while result is None:_,result=req.next_chunk(num_retries=5)
  state['id']=result['id'];write(store,state)
 vid=state['id']
 if not state.get('thumbnail'):
  if progress:progress.checkpoint("thumbnail","Indexkép feltöltése");progress.report("thumbnail","Indexkép feltöltése")
  api.thumbnails().set(videoId=vid,media_body=MediaFileUpload(str(img))).execute(num_retries=3)
  state['thumbnail']=True;write(store,state)
 if not state.get('caption'):
  if progress:progress.checkpoint("caption","Magyar felirat feltöltése");progress.report("caption","Magyar felirat feltöltése")
  track=api.captions().insert(part='snippet',body={'snippet':dict(videoId=vid,language='hu',name='Magyar',isDraft=False)},media_body=MediaFileUpload(str(srt),mimetype='application/octet-stream')).execute()
  state['caption']=track['id'];write(store,state)
 return vid
def main(d):
 os.umask(0o077)
 op=d['action']
 p=(root/d['project']).resolve()
 require(p.parent==root/'Videok' and p.is_dir(),'Hibás projekt.')
 if op=='preview':return preview(p,d)
 if op=='check':
  check(p,d);return 'A fájlok és a fejezetek technikai ellenőrzése sikerült.'
 home.mkdir(parents=True,exist_ok=True)
 with (home/'lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  return locked_action(d,p,op)

def locked_action(d,p,op):
 api,ch,name=account(d['client'] if op=='connect' else None)
 if op in ('connect','account'):return 'Csatlakoztatva • '+name+' • '+ch
 if op=='references':
  from thumbnail_refs import collect
  return f'Referenciaindexképek letöltve • {collect(api,ch)} db'
 require(d['channel']==ch,'A kiválasztott csatorna megváltozott.')
 store=home/(hashlib.sha256((ch+str(p)+"/v"+str(d["version"])).encode()).hexdigest()+'.json')
 state=json.loads(store.read_text()) if store.exists() else {}
 if 'studioKey' in d:
  require(state.get('studioKey')==d['studioKey'] and state.get('id')==d['video'] and state.get('thumbnail') is True
          and state.get('caption')==d.get('studioCaption'),'Eltérő Studio 2 csomag, videó vagy felirat.')
  attempted='studioPublishAttempt' in state
  warning='A közzétételt már elindítottad. Ellenőrizd a láthatóságot a YouTube Studióban. Az ismétlés letiltva.'
  if op in ('publish','schedule'):require(not attempted,warning)
 if op=='upload':
  require(d.get('approved') is True and all(type(d.get(k))==bool for k in ['kids','paid','synthetic']),'Ellenőrizd a nyilatkozatokat.')
  vid=deliver(api,store,state,d,check(p,d))
  return 'Feltöltve • '+vid+' • Ellenőrizd a feldolgozást.'
 if op in ('retract','schedule'):require('studioKey' in d and d.get('confirmedID')==state.get('id'),'Hiányzó Studio-azonosító.')
 require(op in ['status','publish','schedule','retract'] and state.get('caption'),'Még nincs teljes feltöltés.')
 vid=state['id']
 items=api.videos().list(part='snippet,status',id=vid).execute()['items']
 require(len(items)==1,'A videó nem található a csatornán.')
 item=items[0]
 require(item['snippet']['channelId']==ch,'Eltérő csatorna.')
 if 'studioKey' in d:
  require(item.get('id')==vid,'A YouTube másik videót adott vissza.')
  current=item['status']
  d['remoteVisibility']=current.get('privacyStatus')
  d['remoteDate']=current.get('publishAt')
  if op=='retract':
   require(d.get('privateAgain') is True and (current.get('privacyStatus') in ('public','unlisted') or current.get('publishAt')),'Nincs visszavonható közzététel.')
   fields={k:current[k] for k in ('license','embeddable','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia') if k in current}
   api.videos().update(part='status',body={'id':vid,'status':dict(fields,privacyStatus='private')}).execute()
   after=api.videos().list(part='snippet,status',id=vid).execute()['items']
   require(len(after)==1 and after[0]['id']==vid and after[0]['snippet']['channelId']==ch and after[0]['status'].get('privacyStatus')=='private' and 'publishAt' not in after[0]['status'],'A visszavonás még nem igazolt. Ellenőrizd a YouTube Studióban.')
   state.pop('studioPublishAttempt',None)
   state.pop('studioSchedule',None)
   write(store,state)
   return 'Privát · nincs időzítés.'
  if op=='status' and attempted and not current.get('publishAt') and current.get('privacyStatus')!='public':return warning
 track=api.captions().list(part='snippet',videoId=vid).execute()['items']
 ok=any(x['id']==state['caption'] and x['snippet'].get('language')=='hu' and not x['snippet'].get('isDraft',False) and x['snippet']['status']=='serving' for x in track)
 status=item['status']
 if op=='status' and status.get('publishAt'):return f'{vid} • A videó már időzítve van.'
 if op=='status':return f"{vid} • {status['privacyStatus']} • {status['uploadStatus']} • magyar felirat "+('kész' if ok else 'ellenőrizendő')
 require(d['confirmedID']==vid and d['approved'] and ok and status['uploadStatus']=='processed' and status['privacyStatus']=='private' and 'publishAt' not in status,'Csak ellenőrzött, feldolgozott privát videó tehető közzé.')
 writable={k:status[k] for k in ['license','embeddable','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia'] if k in status}
 if op=='schedule':
  writable.update(privacyStatus='private',publishAt=future_date(d.get('when')))
  state['studioSchedule']=writable['publishAt']
 else:writable['privacyStatus']='public'
 request=api.videos().update(part='status',body={'id':vid,'status':writable})
 if 'studioKey' in d:
  # Under the shared lock, spend the one-time approval before sending the
  # request. A lost response or stale private read must never authorize replay.
  state['studioPublishAttempt']=True
  write(store,state)
  with store.open('rb') as guard:os.fsync(guard.fileno())
  fd=os.open(store.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 if op=='schedule':future_date(d['when'])
 result=request.execute()
 if op=='schedule':
  from datetime import datetime
  require(result.get('id')==vid and result['status'].get('privacyStatus')=='private' and result['status'].get('publishAt') and datetime.fromisoformat(result['status']['publishAt'].replace('Z','+00:00')).timestamp()==d['when'],'Az időzítést ellenőrizd a YouTube Studióban.')
  return 'Időzítve · '+result['status']['publishAt']
 return 'Láthatóság • '+result['status']['privacyStatus']+' • '+vid
if __name__=='__main__':
 try:print(main(json.load(sys.stdin)))
 except RefreshError:print('A Google nem frissítette a hozzáférést. Próbáld újra, majd szükség esetén használd a Google-csatlakozás gombot.');sys.exit(1)
 except HttpError as e:print('YouTube API hiba',e.resp.status,'• Ellenőrizd az engedélyeket és a feltöltés állapotát.');sys.exit(1)
 except Problem as e:print(e);sys.exit(1)
 except Exception as e:print('Nem sikerült a művelet • '+type(e).__name__);sys.exit(1)
