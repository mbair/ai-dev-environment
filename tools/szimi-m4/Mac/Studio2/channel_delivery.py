"""Explicit actions for completed legacy Haul exports only. No trial paths."""
import fcntl, hashlib, json, os, re, stat, sys
from contextlib import ExitStack
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import youtube_studio as yt
from youtube_studio import require

def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else stream_hash(f)

def stream_hash(f):
    h=hashlib.sha256()
    for chunk in iter(lambda:f.read(4<<20),b''):h.update(chunk)
    return h.hexdigest()

def active_metadata(day,version):
    # Open only the two known locations, without following a link in any
    # component. Only an absent draft permits reading the legacy original.
    for parts in (('Meres','Studio2','YouTube-adatlapok',day),('Videok',day,'YouTube')):
        try:
            with ExitStack() as stack:
                flags=os.O_RDONLY|os.O_NOFOLLOW
                directory=os.open(yt.root,flags|os.O_DIRECTORY)
                stack.callback(os.close,directory)
                for part in parts:
                    directory=os.open(part,flags|os.O_DIRECTORY,dir_fd=directory)
                    stack.callback(os.close,directory)
                fd=os.open(f'v{version}.txt',flags|os.O_NONBLOCK,dir_fd=directory)
                stack.callback(os.close,fd)
                info=os.fstat(fd)
                require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=1024*1024,
                        'Az adatlap nem önálló, olvasható szövegfájl.')
                with os.fdopen(fd,'rb',closefd=False) as file:
                    content=file.read(1024*1024+1)
                require(len(content)==info.st_size,'Az adatlap olvasás közben megváltozott.')
                raw=content.decode('utf-8')
                require(raw.strip(),'A kiválasztott változat adatlapja üres.')
                return raw
        except FileNotFoundError:
            continue
        except (OSError,UnicodeError) as exc:
            raise yt.Problem('A kiválasztott adatlap nem olvasható. Ellenőrizd a fájlt.') from exc
    raise yt.Problem('A kiválasztott változat adatlapja hiányzik.')

def perform(d):
    op=d['action']
    require(op in ('account','inspect','upload','status','publish'),'Ismeretlen művelet.')
    if op=='account':
        _,channel,name=yt.account()
        return dict(channel=channel,name=name,message='Google-kapcsolat ellenőrizve.')
    day=d['day'];n=d['version']
    require(re.fullmatch(r'\d{4}-\d\d-\d\d',day) and type(n) is int and n>0,'Hibás verzió.')
    p=yt.root/'Videok'/day
    img=p/f'YouTube/Szimi-Haul-v{n}-indexkep.jpg'
    for f in (p,img,p/f'Final-v{n}'):
        require(f.resolve()==f and f.exists(),'A kiválasztott végleges csomag hiányos.')
    # Compare exactly what the Mac displayed, then use the same newline
    # convention as the existing uploader, including for Windows exports.
    raw=active_metadata(day,n)
    require(d['channel'] and d['metadata']==raw and d['imageHash']==digest(img),'Az adatlap vagy a kép változott. Nyisd meg újra.')
    title,_,desc=raw.replace('\r\n','\n').replace('\r','\n').partition('\n')
    # The uploader understands minute:second timestamps only. Never mark
    # additional visible hour or indented timestamps as checked by that parser.
    require(not re.search(r'(?m)^(?:[ \t]+[0-9]+:[0-9]{2}|[ \t]*[0-9]+:[0-9]{2}:[0-9]{2})[ \t]+\S',desc),
            'Minden időpont a sor elejére kerüljön, perc és másodperc formában (például 62:03).')
    data=dict(project='Videok/'+day,version=n,title=title,description=desc,image=str(img))
    files=yt.check(p,data)
    key=hashlib.sha256(json.dumps([day,n,d['channel'],title,desc,[digest(f) for f in files[:3]]]).encode()).hexdigest()
    # A local edit can finish while the large 4K file is being hashed.
    require(active_metadata(day,n)==raw,'Az adatlap időközben változott. Ellenőrizd újra.')
    if op!='inspect':require(key==d.get('key'),'Változott a csomag. Ellenőrizd újra.')
    ch=d['channel']
    store=yt.home/(hashlib.sha256((ch+str(p)+'/v'+str(n)).encode()).hexdigest()+'.json')
    state=json.loads(store.read_text()) if store.exists() else {}
    if op=='inspect':
        # A local receipt helps resume a review. Only a separate remote status
        # check can confirm that the video is private and ready.
        if (state.get('started') or state.get('id')) and state.get('studioKey')!=key:
            return dict(message='Ehhez a változathoz már tartozik egy másik feltöltés. A helyi szerkesztés nem módosítja a YouTube-on lévő videót. Ellenőrizd a YouTube Studióban.')
        if state.get('studioKey')==key and state.get('id') and state.get('caption') and state.get('thumbnail'):
            return dict(key=key,video=state['id'],ready=False,message='Korábbi feltöltést találtam. Ellenőrizd a YouTube-állapotot.')
        return dict(key=key,message='A 4K60 videó, az SRT, a kép és a fejezetek ellenőrizve.')
    if op=='upload':
        require(d.get('consent')=='private' and d.get('rights') is True,'Hiányzik a privát jóváhagyás.')
        for k in ('kids','paid','synthetic'):
            require(type(d.get(k)) is bool,'Mindhárom nyilatkozat szükséges.')
            data[k]=d[k]
        require(not state.get('caption'),'Már feltöltve. Kérj állapotfrissítést.')
        require(state.get('studioKey',key)==key,'Másik csomaghoz tartozó feltöltés.')
        require(not state.get('started') or state.get('studioKey')==key,'Korábbi feltöltés. Ellenőrizd az eredeti Studióban.')
        state['studioKey']=key
        api,actual,_=yt.account()
        require(ch==actual,'A csatorna megváltozott.')
        if state.get('id'):
            remote=api.videos().list(part='snippet,status',id=state['id']).execute()['items']
            require(len(remote)==1 and remote[0]['snippet']['channelId']==ch
                    and remote[0]['status']['privacyStatus']=='private' and 'publishAt' not in remote[0]['status'],
                    'A folytatáshoz az eredeti privát videó szükséges.')
            if state.get('thumbnail'):
                tracks=api.captions().list(part='snippet',videoId=state['id']).execute()['items']
                require(not any(t['snippet'].get('language')=='hu' and t['snippet'].get('trackKind')!='ASR' for t in tracks),
                        'Már van magyar felirat. Az ismétlés előtt ellenőrizd a YouTube Studióban.')
        require(active_metadata(day,n)==raw,'Az adatlap időközben változott. Ellenőrizd újra.')
        vid=yt.deliver(api,store,state,data,files)
        return dict(video=vid,message='Privát feltöltés kész. Ellenőrizd a feldolgozást.')
    vid=state.get('id')
    require(vid and state.get('caption') and state.get('thumbnail') and state.get('studioKey')==key,'Még nincs teljes Studio 2 feltöltés ehhez a csomaghoz.')
    data.update(channel=ch,action=op,studioKey=key,video=vid)
    if op=='publish':
        require(d.get('consent')=='public' and d.get('video')==vid and all(d.get(k) is True for k in ('playback','copyright','suitable','ads','midroll')),'Hiányos közzétételi ellenőrzés.')
        data.update(confirmedID=vid,approved=True)
    # Legacy main acquires the shared lock and rechecks the account and remote video.
    message=yt.main(data)
    return dict(video=vid,ready=message==f'{vid} • private • processed • magyar felirat kész',message=message)

def run(d):
    os.umask(0o077)
    if d['action'] in ('status','publish','inspect'):return perform(d)
    yt.home.mkdir(parents=True,exist_ok=True)
    with (yt.home/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return perform(d)

if __name__=='__main__':
    try:out=run(json.load(sys.stdin))
    except yt.Problem as exc:out=dict(message=str(exc))
    except yt.RefreshError:out=dict(message='A Google-engedély megújítása szükséges az eredeti Studióban.')
    except yt.HttpError as exc:out=dict(message=f'YouTube API hiba ({exc.resp.status}). Ellenőrizd a csatornát és a kvótát.')
    except BlockingIOError:out=dict(message='Másik YouTube-művelet fut.')
    except Exception as exc:out=dict(message='Az ellenőrzés megállt. Ellenőrizd a kapcsolatot és a fájlokat. ('+type(exc).__name__+')')
    print(json.dumps(out))
