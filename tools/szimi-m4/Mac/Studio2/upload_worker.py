"""One private transfer per account store. No public action accepted here."""
import fcntl, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlsplit
import youtube_studio as yt

def valid_session(uri):
    if not isinstance(uri,str) or len(uri)>8192 or not uri.isascii() or any(ord(x)<=32 for x in uri): return False
    try:
        u=urlsplit(uri)
        return (u.scheme=='https' and u.netloc in ('www.googleapis.com','youtube.googleapis.com','upload.youtube.com')
                and u.path=='/upload/youtube/v3/videos' and 'upload_id=' in u.query and not u.fragment)
    except ValueError:return False

def atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',delete=False) as f:
        json.dump(data,f);f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

class Stopped(Exception):pass

def command(snapshot):
    token=snapshot.get('transferID')
    if not token:return 'run'
    try:
        data=json.loads((yt.home/'transfer-control.json').read_text())
    except FileNotFoundError:return 'run'
    if data['transferID']!=token:return 'run'
    yt.require(data['command'] in ('pause','run','stop'),'Érvénytelen vezérlés.')
    return data['command']

class Progress:
    def __init__(self,d):
        self.base=dict(day=d['day'],version=d['version'],key=d['key'])
        if d.get('transferID'):self.base['transferID']=d['transferID']
        self.start=None
        self.sent=self.total=self.speed=0
    def report(self,phase,message,active=True):
        atomic(yt.home/'transfer.json',dict(self.base,phase=phase,message=message,active=active,
            sent=self.sent,total=self.total,speed=self.speed,updated=time.time()))
    def checkpoint(self,phase,message):
        action=command(self.base)
        if action=='pause':
            self.start=None;self.speed=0
            self.report('paused','Szüneteltetve · a már átvitt adatok megmaradnak')
            while action=='pause':
                time.sleep(.4)
                action=command(self.base)
            if action=='run':self.report(phase,message)
        if action=='stop':raise Stopped()
    def transfer(self,req,state,store,video):
        self.total=video.stat().st_size
        uri=state.get('studioSession')
        if uri:
            yt.require(valid_session(uri),'Érvénytelen feltöltési munkamenet.')
            req.resumable_uri=uri
            req._in_error_state=True  # SDK probes acknowledged range before sending.
        self.report('video','Videó feltöltése privátként')
        failures=0
        while True:
            if req.resumable_uri:self.checkpoint('video','Videó feltöltése privátként')
            try:
                status,result=req.next_chunk(num_retries=2)
            except (OSError,yt.HttpError) as exc:
                if isinstance(exc,yt.HttpError) and exc.resp.status not in (408,429,500,502,503,504):raise
                if failures>=6 or not valid_session(req.resumable_uri):raise
                state['studioSession']=req.resumable_uri
                atomic(store,state)
                req._in_error_state=True
                delay=min(60,2**(failures+1));failures+=1
                self.speed=0;self.start=None
                self.report('retry',f'Kapcsolat megszakadt · újrapróbálás {delay} mp múlva')
                if 'transferID' in self.base:
                    for _ in range(delay):
                        self.checkpoint('retry','Újrapróbálásra várunk')
                        time.sleep(1)
                else:time.sleep(delay)
                continue
            if result is not None:
                yt.require(isinstance(result.get('id'),str) and result['id'].strip(),'Bizonytalan videóazonosító.')
                self.sent=self.total;self.speed=0
                state.pop('studioSession',None)
                return result
            yt.require(valid_session(req.resumable_uri),'A munkamenet nem folytatható biztonságosan.')
            if not state.get('studioSession'):
                state['studioSession']=req.resumable_uri
                atomic(store,state)
            failures=0
            now=time.monotonic()
            self.sent=int(status.resumable_progress)
            yt.require(0<=self.sent<=self.total,'Hibás bájtszám.')
            if self.start is None:self.start=(now,self.sent)
            elapsed=now-self.start[0]
            self.speed=max(0,int((self.sent-self.start[1])/elapsed)) if elapsed>0 else 0
            self.report('video','Videó feltöltése privátként')

def validate(d):
    yt.require(d.get('action')=='upload' and d.get('consent')=='private' and d.get('rights') is True
        and all(type(d.get(k)) is bool for k in ('kids','paid','synthetic'))
        and re.fullmatch('[a-f0-9]{64}',d.get('key','')) and d.get('channel')
        and re.fullmatch(r'\d{4}-\d\d-\d\d',d.get('day','')) and type(d.get('version')) is int
        and d['version']>0,'Csak külön jóváhagyott privát feltöltés indítható.')

def enqueue(d):
    validate(d)
    os.umask(0o077)
    yt.home.mkdir(parents=True,exist_ok=True)
    with (yt.home/'transfer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if d.get('resumeOnly'):
            current=json.loads((yt.home/'transfer.json').read_text())
            yt.require(current.get('active') is True and current.get('key')==d['key'],'A feladat már lezárult.')
        atomic(yt.home/'transfer-consent.json',{k:d[k] for k in ('day','version','key','channel','imageHash','action','consent','rights','kids','paid','synthetic')})
        import uuid
        d=dict(d,transferID=uuid.uuid4().hex)
        progress=Progress(d)
        progress.report('check','Fájlok és csatorna ellenőrzése')
        try:
            with tempfile.TemporaryFile(dir=yt.home) as payload:
                payload.write(json.dumps(d).encode());payload.seek(0)
                subprocess.Popen(['/usr/bin/caffeinate','-i',sys.executable,'-I',str(Path(__file__).with_name('channel_delivery.py')),'--private-worker',str(lock.fileno())],
                    pass_fds=(lock.fileno(),),stdin=payload,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        except Exception:
            progress.report('error','Nem sikerült elindítani a háttérfeltöltést.',False)
            raise
    return dict(message='Privát háttérfeltöltés elindítva.')

def work(d,fd,run):
    validate(d)
    yt.require(os.path.samestat(os.fstat(fd),(yt.home/'transfer.lock').stat()),'Érvénytelen zárolás.')
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    p=Progress(d)
    try:
        result=run(d,p)
        vid=result['video']
        p.report('processing','YouTube-feldolgozás és magyar felirat ellenőrzése')
        api,ch,_=yt.account()
        yt.require(ch==d['channel'],'Eltérő csatorna.')
        for attempt in range(24):
            if attempt:time.sleep(min(120,15*attempt))
            items=api.videos().list(part='snippet,status',id=vid).execute(num_retries=2)['items']
            if not items:continue
            item=items[0];s=item['status']
            yt.require(item['id']==vid and item['snippet']['channelId']==ch and s['privacyStatus']=='private'
                       and 'publishAt' not in s,'Ellenőrizd a videó láthatóságát a YouTube Studióban.')
            yt.require(s['uploadStatus'] not in ('failed','rejected','deleted'),'A YouTube nem dolgozta fel a videót.')
            if s['uploadStatus']!='processed':continue
            tracks=api.captions().list(part='snippet',videoId=vid).execute(num_retries=2)['items']
            if any(t['id']==result['caption'] and t['snippet'].get('language')=='hu' and not t['snippet'].get('isDraft') and t['snippet']['status']=='serving' for t in tracks):
                p.report('done','Privát videó és magyar felirat kész. Ellenőrizd a 4K-t és a hirdetéseket.',False)
                return
        p.report('pending','A privát csomag átment. Frissítsd a YouTube-állapotot később.',False)
    except Stopped:
        p.report('stopped','Feltöltés leállítva. Nincs automatikus folytatás. A már elküldött anyag privát marad.',False)
    except yt.Problem as exc:p.report('error',str(exc),False)
    except Exception:
        p.report('error','Megszakadt az ellenőrzés vagy az átvitel. Ellenőrizd újra a csomagot a folytatáshoz.',False)

def recover(metadata,receipt):
    """Restart only a previously approved active transfer with a known session."""
    status=yt.home/'transfer.json'
    if not status.is_file():return
    snap=json.loads(status.read_text())
    if snap.get('active') is not True or snap.get('phase') not in ('video','retry','check'):return
    if command(snap)!='run':return
    if not 0<=time.time()-snap['updated']<86400:return
    d=json.loads((yt.home/'transfer-consent.json').read_text())
    validate(d)
    if any(snap[k]!=d[k] for k in ('day','version','key')):return
    p=yt.root/'Videok'/d['day']
    import hashlib
    store=yt.home/(hashlib.sha256((d['channel']+str(p)+'/v'+str(d['version'])).encode()).hexdigest()+'.json')
    state=receipt(store)
    if state.get('studioKey')!=d['key'] or state.get('id') or not valid_session(state.get('studioSession')):return
    d['metadata']=metadata(d['day'],d['version'])
    d['resumeOnly']=True
    enqueue(d)
