"""G10. Only explicit, snapshot-bound actions. Never unlink or empty Trash."""
import os, sys, json, stat, hashlib, re, uuid, fcntl, subprocess, shutil
from contextlib import ExitStack
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import update_studio as jobs
import channel_delivery as delivery
yt=delivery.yt
root=yt.root
trash=Path.home()/'.Trash'
day=r'[0-9]{4}-[0-9]{2}-[0-9]{2}'
class Blocked(Exception): pass
def check(ok,msg='A projekt megváltozott. Frissítsd a listát.'):
    if not ok: raise Blocked(msg)

def nas():
    for line in subprocess.check_output(['/sbin/mount'],text=True).splitlines():
        m=re.fullmatch(r'//(?:[^/]+@)?192\.168\.85\.100/Szimi on (/Volumes/Szimi(?:-\d+)?) \(smbfs,.*',line,re.I)
        if m and Path(m[1]).is_mount():return Path(m[1])
    return None

def probe():
    volume=nas()
    check(volume,'Csatlakoztasd a Szimi NAS-megosztást.')
    parent=volume/'Studio'
    check(parent.resolve()==parent and parent.is_dir() and parent.stat().st_dev==volume.stat().st_dev)
    folder=parent/('Studio-proba-'+uuid.uuid4().hex)
    folder.mkdir()
    src=folder/'proba'
    stage='írás'
    try:
        token=os.urandom(256*1024)
        with src.open('xb') as f:
            f.write(token)
            f.flush();os.fsync(f.fileno())
        stage='visszaolvasás'
        check(src.read_bytes()==token)
        stage='átnevezés'
        src=src.rename(src.with_suffix('.ok'))
        check(src.read_bytes()==token)
        stage='próbafájl eltávolítása'
        src.unlink()
    except OSError as e:
        raise Blocked(f'NAS-próba · {stage} sikertelen ({e.errno}).') from e
    finally:
        try:folder.rmdir()
        except OSError:pass
    return dict(message='NAS-próba sikeres · írás, átnevezés és visszaolvasás rendben.')

def inventory(p):
    check(p.resolve()==p and p.is_dir())
    files={}
    def walk(folder):
        for f in folder.iterdir():
            if f.name=='node_modules' and (folder==p/'Remotion' or folder.parent==p/'work') and (f.is_dir() or f.is_symlink()):
                continue
            s=f.lstat()
            check(s.st_dev==p.stat().st_dev and not f.is_symlink(),'Hivatkozást vagy külön kötetet találtam. A projekt védett.')
            if stat.S_ISDIR(s.st_mode):walk(f)
            else:
                check(stat.S_ISREG(s.st_mode))
                files[str(f.relative_to(p))]=(s.st_size,s.st_mtime_ns,s.st_ino)
    walk(p)
    return files

def paths(p,n):
    return [p/f'Final-v{n}/Haul-v{n}-4K60.mp4',p/f'Final-v{n}/Haul-v{n}-4K60.hu.srt',p/f'YouTube/Szimi-Haul-v{n}-indexkep.jpg']
def describe(p,legacy):
    files=inventory(p)
    n=max([int(m[1]) for f in files if (m:=re.fullmatch(r'Final-v(\d+)/Haul-v\1-4K60\.mp4',f))],default=0) if legacy else 0
    title=p.name+' · Haul' if legacy else json.loads((p/'state.json').read_text())['title']
    cover=paths(p,n)[2] if n else None
    cache=sorted({str(Path(*Path(k).parts[:2])) for k in files if re.match(
        r'Munka/(?:metal|v\d+(?:-parallel)?)-benchmark/' if legacy else r'work/cache4k/',k)})
    stamp=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    return dict(id=('haul:' if legacy else 'local:')+p.name,title=title,folder=str(p),version=n,
        image=str(cover) if cover and cover.is_file() else '',stamp=stamp,cache=cache,
        bytes=sum({v[2]:v[0] for v in files.values()}.values()),clean=sum(v[0] for k,v in files.items() if any(k.startswith(c+'/') for c in cache)),
        state='Helyi projekt' if not n else f'v{n} · 4K60 · YouTube ellenőrzés szükséges',video='',archive='')

def public(p,n):
    check(n>0,'Nincs végleges Studio-feltöltés.')
    api,ch,_=yt.account()
    raw=delivery.active_metadata(p.name,n)
    d=dict(day=p.name,version=n,channel=ch,metadata=raw,imageHash=delivery.digest(paths(p,n)[2]),action='inspect')
    r=delivery.run(d)
    vid=r.get('video','')
    check(re.fullmatch(r'[a-zA-Z0-9_-]{11}',vid),'A feltöltés és a helyi változat egyezése nem igazolt.')
    items=api.videos().list(part='snippet,status,paidProductPlacementDetails',id=vid).execute()['items']
    check(len(items)==1 and items[0]['id']==vid and items[0]['snippet']['channelId']==ch)
    s=items[0]['status']
    check(s.get('privacyStatus')=='public' and s.get('uploadStatus')=='processed' and not s.get('publishAt'),
          'Privát vagy időzített videó · a projekt lezárása zárolva.' if s.get('privacyStatus')=='private' else 'A videó nem igazoltan nyilvános.')
    return vid,raw,items[0].get("paidProductPlacementDetails",{}).get("hasPaidProductPlacement") is True

def copy_verified(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    with src.open('rb') as a,dst.open('xb') as b:
        shutil.copyfileobj(a,b,4*1024*1024)
        b.flush();os.fsync(b.fileno())
    check(delivery.digest(src)==delivery.digest(dst),'Az archív másolat eltér. A helyi projekt megmaradt.')

def write_new(path,data):
    with path.open('x') as out:
        json.dump(data,out,ensure_ascii=False)
        out.flush();os.fsync(out.fileno())

def archive(p,full,n,raw,token):
    volume=nas()
    check(volume,'Csatlakoztasd a Szimi NAS-megosztást.')
    folder=volume/'Studio'/'Archivum'
    check(folder.resolve()==folder)
    folder.mkdir(parents=True,exist_ok=True)
    check(folder.stat().st_dev==volume.stat().st_dev)
    target=folder/(p.name+'-'+token)
    tmp=folder/(target.name+'.partial')
    tmp.mkdir()
    files=inventory(p) if full else [str(f.relative_to(p)) for f in paths(p,n)]
    check(shutil.disk_usage(volume).free>sum((p/f).stat().st_size for f in files),'Nincs elég szabad hely a NAS-on.')
    for name in files:
        check(tmp.stat().st_dev==volume.stat().st_dev and (p/name).resolve()==p/name and (tmp/'Projekt'/name).resolve()==tmp/'Projekt'/name)
        copy_verified(p/name,tmp/'Projekt'/name)
    if full:check(set(inventory(tmp/'Projekt'))==set(files),'A NAS fájllistája eltér.')
    if raw is not None:
        write_new(tmp/'Adatlap.json',raw)
        check(json.loads((tmp/'Adatlap.json').read_text())==raw)
    check(nas()==volume and not target.exists())
    tmp.rename(target)
    return target

def validate_local(p,d,row):
    state=json.loads((p/'state.json').read_text())
    check(state['id']==p.name and state.get('schema')==1 and state.get('title')==d.get('title')==row['title'])
    check(not any((p/k).exists() for k in ('YouTube','04-Elozetes')) and not list(p.glob('Final-v*')))
    check(trash.resolve()==trash and trash.is_dir() and trash.stat().st_dev==p.stat().st_dev)

def discard_many(base,d,stack):
    items=d['items']
    check(d.get('confirm')=='batch' and isinstance(items,list) and items,'Hiányos kijelölés.')
    plans={}
    for entry in items:
        ident=entry['id']
        check(re.fullmatch('local:'+day+r'(?:-[a-f0-9]{8})?',ident),'Csak helyi munkaprojekteket jelölhetsz ki.')
        p=base/ident.split(':')[1]
        check(p not in plans and p.resolve()==p and p.is_dir())
        if (p/'.lock').exists():
            fd=os.open(p/'.lock',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            stack.callback(os.close,fd)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        row=describe(p,False)
        validate_local(p,entry,row)
        check(row['stamp']==entry['stamp'])
        plans[p]=row['stamp']
    # Preserve each directory name, then commit the group in one same-volume rename.
    stage=base/('Szimi-projektek-'+uuid.uuid4().hex)
    stage.mkdir(mode=0o700)
    moved=[]
    try:
        for p,stamp in plans.items():
            check(describe(p,False)['stamp']==stamp)
            p.rename(stage/p.name)
            moved.append(p)
        stage.rename(trash/stage.name)
    except Exception:
        for p in reversed(moved):
            try:
                if not os.path.lexists(p):(stage/p.name).rename(p)
            except OSError:pass
        try:stage.rmdir()
        except OSError:raise Blocked('A visszaállítás félbemaradt. Megőrzött mappa: '+str(stage))
        raise
    return dict(message=f'{len(moved)} helyi projekt a Kukába került. A hely a Kuka ürítésekor szabadul fel.')

def execute(base,p,legacy,d,library):
    row=describe(p,legacy)
    op=d['op']
    check(row['stamp']==d['stamp'] and d.get('confirm')==op and op in ('discard','clean','backup','close','final','full'))
    token=uuid.uuid4().hex
    closing=op in ('close','full','final')
    n=row['version']
    raw=None
    if closing:
        check(legacy and n and d.get('policy') in ('haul','sponsor'))
        check(d['policy']=='haul' or op=='full','Megbízásnál teljes archívum szükséges.')
        vid,raw,paid=public(p,n)
        check(not paid or op=='full','Fizetett promóciónál csak teljes NAS-archívummal zárhatsz.')
        check(vid==d.get('video'))
    if op=='discard':
        check(not legacy and not n and p.parent==base,'Csak helyi munkaprojektet lehet így eltávolítani.')
        validate_local(p,d,row)
        dest=trash/('Szimi-'+p.name+'-'+token)
        check(describe(p,False)['stamp']==d['stamp'])
        p.rename(dest)
        return 'A helyi projekt a Kukába került. A hely a Kuka ürítésekor szabadul fel.'
    if op=='clean':check(row['clean']>0)
    if op in ('backup','full','final'):
        if op=='backup' and n:raw=delivery.active_metadata(p.name,n)
        target=archive(p,op!='final',n,raw,token)
        check(describe(p,legacy)['stamp']==row['stamp'])
        if op=='backup':return 'Ellenőrzött NAS-másolat · '+str(target)
        row['archive']=str(target)
    if closing:
        folder=library/(p.name+'-'+token)
        check(folder.resolve()==folder)
        folder.mkdir(parents=True)
        for f in paths(p,n)[1:]:copy_verified(f,folder/f.name)
        (folder/'Adatlap.txt').write_text(raw)
        check((folder/'Adatlap.txt').read_text()==raw)
        row.update(id='closed:'+token,video=vid,state='Lezárt · v'+str(n),folder=str(folder),
                   image=str(folder/paths(p,n)[2].name),clean=0,cache=[],bytes=sum(x.stat().st_size for x in folder.iterdir()))
        write_new(folder/'record.pending',row)
        check(public(p,n)==(vid,raw,paid))
        if row['archive']:
            check(nas()==target.parents[2] and target.is_dir())
            for f in (inventory(p) if op=='full' else [str(x.relative_to(p)) for x in paths(p,n)]):
                check(delivery.digest(p/f)==delivery.digest(target/'Projekt'/f),'A NAS-másolat megváltozott. A helyi projekt megmaradt.')
    check(describe(p,legacy)['stamp']==d['stamp'])
    check(trash.resolve()==trash and trash.is_dir() and trash.stat().st_dev==p.stat().st_dev)
    dest=trash/('Szimi-'+p.name+'-'+token)
    if closing:
        check(not dest.exists() and not dest.is_symlink())
        p.rename(dest)
        try:(folder/'record.pending').rename(folder/'record.json')
        except OSError:
            if not p.exists():dest.rename(p)
            raise
    else:
        dest.mkdir()
        for k in row['cache']:
            source=p/k
            check(source.resolve()==source and source.is_dir())
            source.rename(dest/source.name)
    return 'A kijelölt anyag a Kukába került. A hely a Kuka ürítésekor szabadul fel.'

def main(base,d):
    library=base.parent/'Lezart'
    op=d['op']
    if op=='probe':return probe()
    if op=='list':
        rows=[];skipped=0
        for parent,legacy in [(root/'Videok',True),(base,False)]:
            if not parent.is_dir():continue
            for p in sorted(parent.iterdir(),reverse=True):
                if not re.fullmatch(day if legacy else day+r'(?:-[a-f0-9]{8})?',p.name):continue
                try:rows.append(describe(p,legacy))
                except Exception:skipped+=1
        for f in sorted(library.glob('*/record.json')):
            try:
                check(f.resolve()==f)
                r=json.loads(f.read_text())
                check(r['folder']==str(f.parent) and r['id'].startswith('closed:') and Path(r['image']).parent==f.parent)
                rows.append(r)
            except Exception:skipped+=1
        return dict(rows=rows,online=bool(nas()),message=f'{skipped} projektet nem sikerült beolvasni.' if skipped else '')
    if op!='batch':
        kind,name=d['id'].split(':')
        legacy=kind=='haul'
        check(kind in ('local','haul') and re.fullmatch(day if legacy else day+r'(?:-[a-f0-9]{8})?',name))
        p=(root/'Videok' if legacy else base)/name
        if op=='check':
            r=describe(p,legacy)
            check(legacy and r['stamp']==d['stamp'])
            video,_,paid=public(p,r['version'])
            return dict(video=video,paid=paid,message='Nyilvános videó · a változat egyezik.')
    with ExitStack() as stack:
        stack.enter_context(jobs.worker_guard(base))
        jobs.check_jobs(base)
        yt.home.mkdir(parents=True,exist_ok=True)
        lock=stack.enter_context((yt.home/'transfer.lock').open('a'))
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if op!='batch' and not legacy:
            check(p.resolve()==p and p.is_dir())
            if (p/'.lock').exists():
                project_lock=stack.enter_context((p/'.lock').open('rb'))
                fcntl.flock(project_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        release=stack.enter_context((yt.home/'lock').open('a'))
        fcntl.flock(release,fcntl.LOCK_EX|fcntl.LOCK_NB)
        snap=yt.home/'transfer.json'
        check(not snap.exists() or json.loads(snap.read_text()).get('active') is False,'Feltöltés van folyamatban.')
        if op=='batch':return discard_many(base,d,stack)
        return dict(message=execute(base,p,legacy,d,library))

if __name__=='__main__':
    os.umask(0o022)
    try:out=main(Path(sys.argv[1]),json.load(sys.stdin))
    except Blocked as e:out=dict(error=str(e))
    except BlockingIOError:out=dict(error='Folyamatban lévő feladat. Próbáld újra később.')
    except OSError as e:out=dict(error=f'Fájlművelet sikertelen ({e.errno}). Ellenőrizd a tárhelyet és a hozzáférést.')
    except Exception:out=dict(error='Az ellenőrzés sikertelen. Ellenőrizd a projektet, a kapcsolatot és a futó feladatokat.')
    print(json.dumps(out))
