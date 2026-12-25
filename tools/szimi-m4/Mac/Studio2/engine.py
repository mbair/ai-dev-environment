"""Local Studio 2 worker. No network, no shell commands from project data."""
from __future__ import annotations
import argparse, base64, contextlib, datetime, fcntl, hashlib, json, math, os, re, shutil, stat, subprocess, sys, tempfile, time, unicodedata, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / ".local/bin"
VIDEO = {".mov", ".mp4", ".m4v", ".mts"}
PHOTO = {".jpg", ".jpeg", ".png", ".heic", ".heif"}
ID = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:-[a-f0-9]{8})?")
ACTIVE = {"queued", "running"}
SCHEMA = 1

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(p):
    with p.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()
def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def atomic(p, value):
    with tempfile.NamedTemporaryFile(dir=p.parent, mode="w", encoding="utf-8", prefix=".state-", delete=False) as f:
        json.dump(value, f, ensure_ascii=False, indent=2); f.flush(); os.fsync(f.fileno())
    os.replace(f.name, p)
    fd = os.open(p.parent, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)

def project(base, ident):
    if not ID.fullmatch(ident): raise ValueError("Érvénytelen projektazonosító")
    datetime.date.fromisoformat(ident[:10])
    base = base.resolve(strict=True)
    p = base / ident
    if p.is_symlink() or p.resolve().parent != base: raise ValueError("Nem megengedett projektútvonal")
    return p

def child(p, relative):
    r = p / relative
    if not r.resolve().is_relative_to(p.resolve()) or any(x.is_symlink() for x in [r, *r.parents] if x != p and x.is_relative_to(p)):
        raise ValueError("Nem megengedett fájlútvonal")
    return r

@contextlib.contextmanager
def lock(p):
    with child(p, ".lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield

def load(p):
    s = json.loads(child(p, "state.json").read_text())
    if s.get("schema") != SCHEMA or s.get("id") != p.name or not isinstance(s.get("assets"), list) or not isinstance(s.get("jobs"), list) or not isinstance(s.get("revisions"), list):
        raise ValueError("Ismeretlen vagy hibás projektállapot")
    return s

def save(p, s):
    path = child(p, "state.json")
    if path.exists(): atomic(child(p, "state.previous.json"), load(p))
    atomic(path, s)

def create(base, title):
    base.mkdir(parents=True, exist_ok=True)
    ident = datetime.date.today().isoformat() + "-" + uuid.uuid4().hex[:8]
    p = project(base, ident); p.mkdir(mode=0o700)
    for name in ("sources", "work", "revisions"): (p/name).mkdir()
    s = dict(schema=SCHEMA, id=ident, title=title.strip()[:120] or "Új videó", created=now(), assets=[], jobs=[], revisions=[], activeRevision=None, decisions=[], approvals=[], deliveries=[])
    save(p,s); return s

def command(args, **kw):
    return subprocess.run([str(x) for x in args], check=True, **kw)

def probe(p):
    return json.loads(command([BIN/"ffprobe","-v","error","-show_format","-show_streams","-of","json",p],capture_output=True).stdout)

def check_media(p, info):
    duration = float(info.get("format",{}).get("duration",0))
    if duration <= 0 or not any(x["codec_type"]=="video" for x in info["streams"]): raise ValueError("Nem lejátszható videó")
    for pos in (0, max(0,duration-.5)):
        command([BIN/"ffmpeg","-nostdin","-v","error","-ss",str(pos),"-i",p,"-map","0:v:0","-frames:v","1","-f","null","-"],capture_output=True)
    return duration

def storage_check(p, required):
    free=shutil.disk_usage(p).free
    if free<required:
        raise ValueError(f"Kevés a szabad hely: kb. {required/1e9:.2f} GB szükséges, {free/1e9:.2f} GB érhető el. Nem törlök fájlt.")
    return free

def source_info(source):
    src=Path(source)
    if src.is_symlink() or not src.is_file():raise ValueError("A forrás nem érhető el vagy nem normál fájl")
    ext=src.suffix.lower()
    if ext not in VIDEO|PHOTO:raise ValueError("Nem támogatott fájlformátum")
    size=src.stat().st_size
    if size<=0:raise ValueError("Üres forrás")
    return src,ext,size

def _absolute_source(src):
    # The worker's project root is already resolved. macOS aliases these
    # two system directories even when all descendants are ordinary files.
    raw=src.absolute()
    if sys.platform=="darwin" and raw.parts[1] in ("tmp","var"):
        raw=Path("/private").joinpath(*raw.parts[1:])
    return raw

def import_source(p,source):
    """Verify USBStaging's local receipt both at preflight and before copying.
    This proves continuity of the Mac copy, not a phone-supplied checksum."""
    src,ext,size=source_info(source)
    def staged(path):
        # Reserve only Studio's project subtree. An ordinary SD card may have
        # arbitrary directory names, even a dated work/usb-photos folder.
        if not path.is_relative_to(p.parent):return False
        parts=path.relative_to(p.parent).parts
        return (len(parts)>=3 and ID.fullmatch(parts[0]) and parts[1].lower()=="work"
                and parts[2].lower().startswith("usb-"))
    raw=_absolute_source(src)
    if not staged(raw) and not staged(src.resolve()):
        return src,ext,size,digest(src)
    try:
        work,session,attempt,item,name=raw.relative_to(p).parts
        if work!="work" or name.startswith("."):raise ValueError
        for component,prefix in ((session,"usb-"),(attempt,"attempt-"),(item,"")):
            if not component.startswith(prefix):raise ValueError
            token=component[len(prefix):]
            if str(uuid.UUID(token))!=token.lower():raise ValueError

        # Open each component relative to its checked parent. Never follow a
        # replaced folder, hard link, pipe or redirected receipt.
        flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
        with contextlib.ExitStack() as stack:
            directory=os.open(p,flags|os.O_DIRECTORY)
            stack.callback(os.close,directory)
            for component in (work,session,attempt,item):
                directory=os.open(component,flags|os.O_DIRECTORY,dir_fd=directory)
                stack.callback(os.close,directory)
            def regular(filename,limit):
                fd=os.open(filename,flags,dir_fd=directory)
                stack.callback(os.close,fd)
                info=os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or not 0<info.st_size<=limit:raise ValueError
                return stack.enter_context(os.fdopen(fd,"rb",closefd=False))
            def unique_fields(pairs):
                result=dict(pairs)
                if len(result)!=len(pairs):raise ValueError
                return result
            data=regular(".studio-usb-v1.json",8192).read(8193)
            if len(data)>8192:raise ValueError
            receipt=json.loads(data,object_pairs_hook=unique_fields)
            if not isinstance(receipt,dict):raise ValueError
            position,total=receipt.get("position"),receipt.get("total")
            if type(position)!=int or type(total)!=int or not 0<position<=total<=sys.maxsize:raise ValueError
            identity=dict(project=p.name,session=session,attempt=attempt,item=item,name=name,bytes=size)
            if type(receipt.get("bytes"))!=int or any(receipt.get(k)!=v for k,v in identity.items()):raise ValueError
            media=regular(name,size)
            if os.fstat(media.fileno()).st_size!=size:raise ValueError
            h=hashlib.file_digest(media,"sha256")
            # Swift JSONEncoder serializes the 32 digest bytes as base64.
            if receipt.get("sha256")!=base64.b64encode(h.digest()).decode("ascii"):raise ValueError
            return src,ext,size,h.hexdigest()
    except (OSError,ValueError,RecursionError) as exc:
        raise ValueError("Az USB-másolat vagy az ellenőrző adatai megváltoztak. Másold át újra az eszközről.") from exc

def verified_duplicate(p,s,h,size):
    for a in s["assets"]:
        if a["sha256"]!=h:continue
        existing=child(p,a["path"])
        if (a.get("verified") is not True or a.get("id")!=h or not existing.is_file()
                or existing.stat().st_nlink!=1 or existing.stat().st_size!=size or digest(existing)!=h):
            raise ValueError("A korábban importált helyi másolat hiányzik vagy sérült. Az eredetit és a hibás másolatot megőrzöm; ellenőrizd a tárhelyet.")
        return True
    return False

def import_budget(p,s,paths,report=None):
    """Conservative whole-selection check before the first copy. No reservation
    or deletion: per-file checks still protect against concurrent disk use."""
    seen=set();total=0;duration=0.;source_hashes=[]
    for i,source in enumerate(paths):
        if report:report(i,len(paths))
        src,ext,size,h=import_source(p,source)
        source_hashes.append(h)
        if verified_duplicate(p,s,h,size) or h in seen:continue
        seen.add(h);total+=size
        if ext in VIDEO:
            info=probe(src);seconds=float(info.get("format",{}).get("duration",0))
            if not math.isfinite(seconds) or seconds<=0 or not any(x["codec_type"]=="video" for x in info["streams"]):
                raise ValueError("Nem lejátszható videó")
            duration+=seconds
    # Reserve for the local copy, repeated preview and HEVC segments/master.
    # All selected camera durations are counted conservatively, not silently
    # treated as overlapping. This is an estimate, not guaranteed final size.
    working=max(total,math.ceil(duration*3*(5_000_000+45_000_000)/8))
    required=total+working+2_000_000_000 if total else 0
    free=storage_check(p,required) if required else shutil.disk_usage(p).free
    return dict(copyBytes=total,workingBytes=working,reserveBytes=2_000_000_000 if total else 0,requiredBytes=required,availableBytes=free,uniqueNew=len(seen)),source_hashes

def _studio_source(p,src,h,size):
    """Only original media locations qualify for cloning. A display name is
    advisory, never part of a path or a substitute for checking the bytes."""
    path=_absolute_source(src)
    ordinary=(None,src.name)
    if path.resolve(strict=True)!=path or path.stat().st_nlink!=1:return ordinary
    legacy=ROOT/"Videok"
    if path.is_relative_to(legacy):
        parts=path.relative_to(legacy).parts
        if parts[1:-1] in (("01-Szembol",),("01-Olympus",),("02-Felulrol",),("03-Blokkok",),("03-Blokkok","dm")):
            return path,src.name
        return ordinary
    sibling=path.parent.parent
    if sibling.parent!=p.parent or sibling==p or path.parent.name!="sources":return ordinary
    try:
        if project(p.parent,sibling.name)!=sibling:return ordinary
    except ValueError:return ordinary
    if path.name!=h+path.suffix.lower():return path,src.name
    try:
        manifest=child(sibling,"state.json")
        if not manifest.is_file() or manifest.stat().st_nlink!=1:return path,src.name
        matches=[a for a in load(sibling)["assets"] if a.get("path")=="sources/"+path.name]
        if len(matches)==1:
            row=matches[0]
            name=row.get("name")
            if (row.get("verified") is True and row.get("sha256")==row.get("id")==h
                    and type(row.get("size")) is int and row["size"]==size
                    and isinstance(name,str) and name.isprintable() and len(name.encode())<=255
                    and name==name.strip() and not name.startswith(".") and not any(c in name for c in "/\\:")
                    and Path(name).suffix.lower()==path.suffix.lower()):
                return path,name
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):
        pass # Keep the actual file name if descriptive metadata cannot be trusted.
    return path,src.name

def _clonefile(src,dst):
    """Darwin clonefile creates a new, independent inode or fails exclusively."""
    if sys.platform!="darwin" or src.stat().st_dev!=dst.parent.stat().st_dev:return False
    import ctypes
    try:
        clone=ctypes.CDLL(None).clonefile
    except (OSError,AttributeError):
        return False
    clone.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint32)
    clone.restype=ctypes.c_int
    # sys/clonefile.h: CLONE_NOOWNERCOPY | CLONE_NOFOLLOW_ANY.
    return clone(os.fsencode(src),os.fsencode(dst),0x0002|0x0008)==0

def _copy_for_import(src,clone_source,tmp):
    if clone_source is not None and _clonefile(clone_source,tmp):
        # Never chmod, publish or otherwise trust a shared inode.
        with tmp.open("rb") as out:
            info=os.fstat(out.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or os.path.samestat(info,src.stat()):
                raise ValueError("Az importált fájl nem önálló másolat.")
            os.fchmod(out.fileno(),0o600)
            os.fsync(out.fileno())
        return
    # A failed clone cannot cause a previous file to be truncated.
    with tmp.open("xb") as out, src.open("rb") as inp:
        os.fchmod(out.fileno(),0o600)
        shutil.copyfileobj(inp,out,4*1024*1024); out.flush(); os.fsync(out.fileno())

def _install_copy(tmp,dst):
    # Atomic, exclusive rename on APFS. A crash cannot leave a second link
    # to the published file and prevent a later import from resuming.
    if sys.platform=="darwin":
        import ctypes,errno
        rename=ctypes.CDLL(None,use_errno=True).renamex_np
        rename.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint)
        rename.restype=ctypes.c_int
        if rename(os.fsencode(tmp),os.fsencode(dst),0x00000004)==0:return # RENAME_EXCL
        error=ctypes.get_errno()
        if error not in (errno.ENOTSUP,errno.ENOSYS,errno.EINVAL):
            raise OSError(error,os.strerror(error),dst)
    # Portable fallback links only the verified staging copy, never the source.
    os.link(tmp,dst,follow_symlinks=False)
    tmp.unlink()

def _input_key(project_id,source):
    # Match the submitted Swift URL.path, including its original /var or /tmp
    # prefix. Paths in the project journal are not needed for reconciliation.
    path=unicodedata.normalize("NFC",os.fspath(source))
    return hashlib.sha256((project_id+"\0"+path).encode("utf-8")).hexdigest()

def import_one(p, s, source, expected_hash=None, *, job=None):
    src,ext,size,h=import_source(p,source)
    if expected_hash is not None and h!=expected_hash:raise ValueError("A forrás megváltozott a tárhelyellenőrzés óta.")
    def commit():
        # Write the verified asset and its receipt together, even on a partial
        # batch. Identical bytes from different paths get separate receipts.
        if job is not None:
            job["importedInputs"][_input_key(s["id"],source)]=h
        save(p,s)
    if verified_duplicate(p,s,h,size):
        if job is not None:commit()
        return
    storage_check(p,size*2+2_000_000_000)
    local=f"sources/{h}{ext}"; dst=child(p,local)
    clone_source,display_name=_studio_source(p,src,h,size)
    if not dst.exists():
        # Both copy methods create a new file in this private, empty directory.
        with tempfile.TemporaryDirectory(dir=dst.parent,prefix=".import-") as stage:
            tmp=Path(stage)/("source"+ext)
            _copy_for_import(src,clone_source,tmp)
            if tmp.stat().st_size!=size or digest(tmp)!=h or digest(src)!=h: raise ValueError("Megváltozott forrás vagy másolási hiba")
            if ext in VIDEO:
                info=probe(tmp); check_media(tmp,info)
            else:
                meta=command(["/usr/bin/sips","-g","pixelWidth","-g","pixelHeight",tmp],capture_output=True).stdout.decode(errors="replace")
                if not all(re.search(rf"{k}:\s*[1-9]\d*",meta) for k in ("pixelWidth","pixelHeight")): raise ValueError("A kép nem olvasható")
            _install_copy(tmp,dst)
    if not dst.is_file() or dst.stat().st_nlink!=1 or digest(dst)!=h:raise ValueError("Sérült vagy megosztott helyi másolat")
    info=probe(dst) if ext in VIDEO else {}
    duration=check_media(dst,info) if ext in VIDEO else 0
    tags=info.get("format",{}).get("tags",{})
    device=tags.get("com.apple.quicktime.model",tags.get("model","Ismeretlen"))
    from source_catalog import capture_date,groups
    if ext in VIDEO:
        # A previous pairing is evidence for the old set of clips only.
        # Keep its files and journal, but revoke the current selection.
        s["activeRevision"]=None
        s.pop("analysis",None)
        s.pop("audioAB",None)
    s["assets"].append(dict(id=h,sha256=h,path=local,name=display_name,size=size,role="video" if ext in VIDEO else "receiptCandidate",device=device,captureDate=capture_date(tags),duration=duration,media=info.get("streams",[]),verified=True))
    s["sourceGroups"]=groups(s["assets"])
    commit()

def finish(p,s,j,status,detail):
    j.update(status=status,detail=detail,updated=now()); save(p,s)

def progress(p,s,j,detail,done,total):
    j.update(detail=detail,done=done,total=total,updated=now()); save(p,s)

def recover_jobs(p,s):
    """Call only inside the exclusive project lock. Never replay a job."""
    changed=False
    for j in s["jobs"]:
        if j["status"] in ACTIVE:
            j.update(status="interrupted",detail="A korábbi munkamenet megszakadt. Az eredeti és a már elkészült ellenőrzött fájlok megmaradtak.",updated=now())
            changed=True
    if changed:save(p,s)
    return changed

def task(p,s,kind,inputs,fn):
    key=fingerprint(inputs)
    recover_jobs(p,s)
    for j in s["jobs"]:
        if j["kind"]==kind and j["inputHash"]==key and j["status"]=="succeeded":
            outputs=j.get("outputs")
            if outputs is not None and all(child(p,x["path"]).is_file() and digest(child(p,x["path"]))==x["sha256"] for x in outputs): return
    j=dict(id=uuid.uuid4().hex,projectID=s["id"],kind=kind,inputHash=key,status="running",detail="Előkészítés",done=0,total=1,updated=now())
    if kind=="import":
        ordered="\n".join(_input_key(s["id"],path) for path in inputs["paths"])
        j.update(selectionHash=hashlib.sha256(ordered.encode("utf-8")).hexdigest(),importedInputs={})
    if kind in {"export-trial","approved-export-trial","brand-master-trial"} and "request" in inputs:
        j["exportRevision"]=inputs["request"]["revision"]
        j["exportFingerprint"]=fingerprint(inputs["request"])
        profile=inputs["request"].get("profile")
        if isinstance(profile,dict) and type(profile.get("schema")) is int:
            j["exportSchema"]=profile["schema"]
    s["jobs"].append(j); save(p,s)
    try:
        msg=fn(j)
        j.setdefault("outputs",[])
        finish(p,s,j,"succeeded",msg)
    except Exception as e:
        finish(p,s,j,"failed",(str(e) or f"Váratlan feldolgozási hiba: {type(e).__name__}. A korábbi változat megmaradt.")[:800]); raise

def import_files(p,s,paths):
    # Repeated selection is always reverified; no reliance on source paths alone.
    def run(j):
        budget,hashes=import_budget(p,s,paths,report=lambda i,n:progress(p,s,j,f"Előkészítés és tárhelyellenőrzés ({i+1}/{n})",i,n*2))
        j["storageBudget"]=budget
        for i,path in enumerate(paths):
            progress(p,s,j,f"Másolás és ellenőrzés ({i+1}/{len(paths)})",len(paths)+i,len(paths)*2)
            import_one(p,s,path,hashes[i],job=j)
        j["outputs"]=[{"path":a["path"],"sha256":a["sha256"]} for a in s["assets"]]
        progress(p,s,j,"Helyi másolatok ellenőrizve",len(paths)*2,len(paths)*2)
        return "Biztonságosan leválaszthatod az importált forrást."
    task(p,s,"import",dict(paths=paths,request=uuid.uuid4().hex),run)

def process(p,s):
    """Run inside the project lock, on the last completed local import only."""
    latest=next((j for j in reversed(s["jobs"]) if j["kind"]=="import"),None)
    if not s["assets"] or not latest:
        raise ValueError("Előbb importáld a kijelölt felvételeket.")
    if latest["status"]!="succeeded":
        raise ValueError("Az importálás félbemaradt. A Felvételek lapon fejezd be a másolást.")
    if any(a.get("verified") is not True for a in s["assets"]):
        raise ValueError("Van még ellenőrizetlen fájl. Ellenőrizd a felvételeket.")

    videos=[a for a in s["assets"] if a["role"]=="video"]
    needs_video=bool(videos) and s["activeRevision"] is None
    if any(a["role"]=="receiptCandidate" for a in s["assets"]):
        import receipts
        try:
            receipts.scan(p,s,explicit=False)
        except (ValueError,OSError,subprocess.CalledProcessError) as exc:
            # Keep partial reports and the failed OCR entry. When there is no
            # independent video task to run, propagate the failure to the UI.
            if not needs_video:raise
            print("A blokk OCR külön ellenőrzést igényel: "+str(exc)[:300],file=sys.stderr)
    if not needs_video:return

    single=len(videos)==1
    audible=sum(any(t.get("codec_type")=="audio" for t in a.get("media",[])) for a in videos)
    if audible<min(2,len(videos)):
        def explain(job):
            if not audible:
                raise ValueError("Nincs hangsáv a videókon. Adj hozzá hangos felvételt a magyar felirathoz.")
            raise ValueError("Csak egy felvételen van hang. A szinkronhoz két hangos videó kell. Válaszd ki a hangos felvételt az önálló előzeteshez.")
        return task(p,s,"draft" if single else "analysis",{"missingAudio":[a["id"] for a in videos]},explain)
    with (p.parent/".model.lock").open("a") as model_lock:
        fcntl.flock(model_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if single:draft(p,s)
        else:analyze(p,s)

def ranges(segments,duration):
    # Keep speech plus breathing room; only long interior silence is a cut candidate.
    d=int(duration*1000)
    intervals=[]
    for seg in sorted(segments,key=lambda item:item["start"]):
        a=max(0,int(seg["start"]*1000)-350); b=min(d,int(seg["end"]*1000)+450)
        if b<=a: continue
        if intervals and a-intervals[-1][1]<2200: intervals[-1][1]=max(b,intervals[-1][1])
        else: intervals.append([a,b])
    if not intervals: raise ValueError("Nem találtam magyar beszédet.")
    # Keep intro/outro and avoid excessive clipping near edges.
    intervals[0][0]=0; intervals[-1][1]=d
    return intervals

def pause_candidates(segments,duration,spans):
    """Only interior ASR gaps with context on both sides, in preview time."""
    speech=ranges(segments,duration)
    gaps=[(a[1],b[0]) for a,b in zip(speech,speech[1:])]
    result=[]
    offset=0
    for start,end in spans:
        for lo,hi in gaps:
            if start<lo<hi<end:
                result.append(dict(startMs=offset+lo-start,endMs=offset+hi-start))
        offset+=end-start
    return result

def timestamp(ms):
    h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); sec,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{sec:02},{ms:03}"

def caption_entries(segments, spans, excluded=()):
    out=[]; offset=0
    for a,b in spans:
        for idx,seg in enumerate(segments):
            if any(round(seg["start"]*1000)<y and round(seg["end"]*1000)>x for x,y in excluded): continue
            start=max(a,round(seg["start"]*1000)); end=min(b,round(seg["end"]*1000))
            if end<=start or not seg["text"].strip(): continue
            start=offset+start-a; end=offset+end-a
            if out: start=max(start,out[-1][1])
            if end>start: out.append((start,end,seg["text"].strip(),idx))
        offset+=b-a
    return out

def captions(segments, spans, excluded=()):
    return "\n\n".join(f"{i}\n{timestamp(a)} --> {timestamp(b)}\n{t}" for i,(a,b,t,_) in enumerate(caption_entries(segments,spans,excluded),1))+"\n"

def encode(p,source,spans,out,profile,progress_cb=lambda i,n:None,audio_source=None):
    pieces=[]
    width,height,fps=(1280,720,30) if profile=="review" else (3840,2160,60)
    codec=["-c:v","h264_videotoolbox","-b:v","5M"] if profile=="review" else ["-c:v","hevc_videotoolbox","-b:v","45M","-tag:v","hvc1"]
    for i,(a,b) in enumerate(spans):
        progress_cb(i,len(spans)); piece=out.parent/f"part-{i:04d}.mp4"
        alternate=["-ss",str(a/1000),"-i",audio_source] if audio_source is not None else []
        amap="1:a:0" if audio_source is not None else "0:a:0"
        command([BIN/"ffmpeg","-nostdin","-v","error","-n","-ss",str(a/1000),"-i",source,*alternate,"-t",str((b-a)/1000),
            "-map","0:v:0","-map",amap,"-vf",f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p",
            *codec,"-allow_sw","0","-c:a","aac","-ar","48000","-ac","2","-b:a","192k","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-movflags","+faststart",piece],capture_output=True)
        check_media(piece,probe(piece)); pieces.append(piece)
    playlist=out.parent/"concat.txt"; playlist.write_text("".join(f"file '{x.name}'\n" for x in pieces))
    command([BIN/"ffmpeg","-nostdin","-v","error","-n","-f","concat","-safe","1","-i",playlist,"-c","copy","-movflags","+faststart",out],capture_output=True)
    info=probe(out); check_media(out,info)
    command([BIN/"ffmpeg","-nostdin","-v","error","-xerror","-i",out,"-f","null","-"],capture_output=True)
    return info

def selected_source(s, requested=None, require_audio=True):
    vids=[a for a in s["assets"] if a["role"]=="video"]
    if requested is None and len(vids)==1:requested=vids[0]["id"]
    asset=next((a for a in vids if a["id"]==requested and a.get("verified") is True),None)
    if asset is None: raise ValueError("Válassz ellenőrzött kamerafelvételt a technikai próbához.")
    if require_audio and not any(t["codec_type"]=="audio" for t in asset.get("media",[])): raise ValueError("A kiválasztott kamerán nincs hangsáv.")
    return asset


def draft(p,s,requested=None,audio_id=None,sync_confirmation=None):
    asset=selected_source(s,requested,require_audio=not audio_id); source=child(p,asset["path"])
    if digest(source)!=asset["sha256"]: raise ValueError("A forrás ellenőrzőösszege eltér.")
    pair=None
    if audio_id:
        if sync_confirmation!="confirmed" or audio_id==asset["id"]:raise ValueError("A két kamera összevetését külön jóvá kell hagyni.")
        from audio_sync import select_pair
        pair=select_pair(p,s,asset["id"],audio_id)
        ab=s.get("audioAB")
        if not ab or ab.get("analysis")!=s["analysis"]["path"] or ab["picture"]!=asset["id"] or ab["audio"]!=audio_id or len(ab.get("paths",[]))!=2 or len(ab.get("stats",[]))!=2:raise ValueError("Előbb készítsd el az A/B mintákat.")
        for path,stat in zip(ab["paths"],ab["stats"]):
            if digest(child(p,path))!=stat["sha256"]:raise ValueError("Megváltozott A/B hangminta.")
    def run(j):
        rev=max([r["id"] for r in s["revisions"]]+[0])+1
        if requested is not None:
            s["decisions"].append(dict(kind="singleSourceTrial",asset=asset["id"],revision=rev,time=now()))
        folder=child(p,f"revisions/v{rev}-{j['id'][:8]}"); folder.mkdir()
        alternate=None;aligned=None;bounds=None
        if pair:
            from audio_sync import aligned_audio
            audio,ratio,offset,bounds=pair
            alternate=folder/"aligned-main.wav"
            h=aligned_audio(child(p,audio["path"]),alternate,ratio,offset,bounds)
            aligned=dict(asset=audio["id"],path=str(alternate.relative_to(p)),sha256=h,ratio=ratio,offset=offset,coverage=list(bounds),sourceHash=audio["sha256"])
            s["decisions"].append(dict(kind="mainAudioConfirmation",picture=asset["id"],audio=audio_id,revision=rev,time=now()))
        progress(p,s,j,"Magyar beszédfelismerés · helyi MLX",0,4)
        env=dict(os.environ,PATH=str(BIN)+":/usr/bin:/bin:/opt/homebrew/bin")
        from asr_checkpoint import transcribe
        def run_mlx():
            try:
                command([sys.executable,ROOT/"Mac/mlx_job.py",alternate or source,folder],env=env,capture_output=True)
            except subprocess.CalledProcessError as exc:
                detail=(exc.stderr or b"").decode(errors="replace")
                if "No Metal device" in detail: raise RuntimeError("A Metal GPU ebben a környezetben nem elérhető. Indítsd a Studio natív alkalmazásából.") from exc
                raise RuntimeError("A magyar átírás nem sikerült: "+detail[-500:]) from exc
        begin_asr=time.monotonic()
        r,asr_hit=transcribe(p,alternate or source,folder,run_mlx,aligned["sha256"] if aligned else asset["sha256"])
        j["asrCheckpoint"]={"reused":asr_hit,"seconds":round(time.monotonic()-begin_asr,3)}
        spans=[[0,int(asset["duration"]*1000)]]
        if bounds:
            from audio_sync import restrict
            spans=restrict(spans,bounds)
        plan=dict(schema=1,asset=asset["id"],timebase=1000,spans=spans,kind="technical",excluded=[])
        plan["pauses"]=pause_candidates(r["segments"],asset["duration"],spans)
        if aligned:plan["alignedAudio"]=aligned
        atomic(folder/"plan.json",plan)
        progress(p,s,j,"Ellenőrzött magyar átirat újrahasználva" if asr_hit else "Magyar átirat elkészült",1,4)
        progress(p,s,j,"Beszéd és kép vágási próbája",2,4)
        mp4=folder/"technical-preview.mp4"; srt=folder/"technical-preview.hu.srt"
        start=time.monotonic()
        from picture_timeline import preview
        info=preview(p,s,plan,mp4,audio_source=alternate,report=lambda done,total,hits:progress(p,s,j,f"720p képszakaszok: {done}/{total} · {hits} újrahasználva",2,4))
        j["previewCheckpoint"]=json.loads((folder/"preview-cache.json").read_text())
        srt.write_text(captions(r["segments"],spans),encoding="utf-8")
        progress(p,s,j,"Dekódolás és ellenőrzőösszeg kész",3,4)
        artifacts=[]
        for kind,path in [("technicalPreview",mp4),("draftSubtitle",srt)]:
            artifacts.append(dict(kind=kind,path=str(path.relative_to(p)),size=path.stat().st_size,sha256=digest(path),verified=True))
        s["revisions"].append(dict(id=rev,parent=s["activeRevision"],plan=plan,inputHash=fingerprint(plan),artifacts=artifacts,renderSeconds=round(time.monotonic()-start,2),duration=float(info["format"]["duration"]),canonicalFPS=60,contentApproved=False,transcript=str((folder/"transcript.json").relative_to(p))))
        s["activeRevision"]=rev
        j["outputs"]=artifacts
        progress(p,s,j,"Technikai vágási próba elkészült",4,4)
        return "Megnézhető. Arculat, árak, nyitány és tartalmi ellenőrzés még hiányzik; nem publikálható."
    task(p,s,"draft",{"assets":[a["id"] for a in s["assets"]],"singleSource":asset["id"],"audioSource":audio_id,"engine":4,"parent":s["activeRevision"]},run)

def merged_ranges(ranges):
    result=[]
    for a,b in sorted(ranges):
        if result and a<=result[-1][1]:result[-1][1]=max(result[-1][1],b)
        else:result.append([a,b])
    return result

def exclusion(spans, start, end):
    """Project the selected output interval to source time, then subtract
    those source ranges from EVERY occurrence, including repeated montages."""
    if any(type(a) is not int or type(b) is not int or not 0<=a<b for a,b in spans):
        raise ValueError("Érvénytelen forrásidővonal.")
    total=sum(b-a for a,b in spans)
    if type(start) is not int or type(end) is not int or not 0<=start<end<=total:
        raise ValueError("A kivágás határai nem megfelelőek.")
    offset=0;removed=[]
    for a,b in spans:
        n=b-a;lo=max(0,start-offset);hi=min(n,end-offset)
        if lo<hi:removed.append([a+lo,a+hi])
        offset+=n
    removed=merged_ranges(removed);kept=[]
    for a,b in spans:
        pos=a
        for lo,hi in removed:
            if hi<=pos or lo>=b:continue
            if pos<lo:kept.append([pos,min(lo,b)])
            pos=max(pos,min(hi,b))
            if pos>=b:break
        if pos<b:kept.append([pos,b])
    if sum(b-a for a,b in kept)<1000:
        raise ValueError("A kivágás minden előfordulása után maradjon legalább 1 másodperc.")
    return kept,removed

def edit(p,s,revision,start,end):
    parent=next((r for r in s["revisions"] if r["id"]==revision),None)
    if not parent or s["activeRevision"]!=revision: raise ValueError("A kijelölt változat már nem aktív")
    plan=parent["plan"]; spans,removed=exclusion(plan["spans"],start,end)
    newplan={**plan,"spans":spans,"excluded":merged_ranges(plan["excluded"]+removed)}
    if "pauses" in plan:
        # Project only intact suggestions into the shortened preview.
        newplan["pauses"]=[]
        for candidate in plan["pauses"]:
            lo,hi=candidate["startMs"],candidate["endMs"]
            if hi<=start:newplan["pauses"].append(candidate)
            elif lo>=end and sum(b-a for a,b in removed)==end-start:
                newplan["pauses"].append(dict(startMs=lo-end+start,endMs=hi-end+start))
        if sum(b-a for a,b in plan["spans"])-sum(b-a for a,b in spans)!=end-start:
            newplan["pauses"]=[]
    if "pictureSwitches" in plan:
        from picture_timeline import retained_switches
        newplan["pictureSwitches"]=retained_switches(plan,spans)
    revise_picture(p,s,parent,newplan,"edit",removed)

def switch_picture(p,s,revision,camera,start,end,confirmation):
    from picture_timeline import make_switch
    if confirmation!="confirmed":raise ValueError("A képi szinkront előbb ellenőrizd.")
    parent=next((r for r in s["revisions"] if r["id"]==revision and s["activeRevision"]==revision),None)
    if not parent:raise ValueError("A kijelölt változat már nem aktív")
    if sum(b-a for a,b in parent["plan"]["spans"])>90000:raise ValueError("Csak rövid technikai próba.")
    plan=make_switch(p,s,parent["plan"],camera,start,end)
    if plan==parent["plan"]:raise ValueError("Nincs változás a képi idővonalon.")
    revise_picture(p,s,parent,plan,"picture-switch",{"camera":camera,"start":start,"end":end})

def rebuild_timeline(p,s,revision):
    parent=next((r for r in s["revisions"] if r["id"]==revision and s["activeRevision"]==revision),None)
    if not parent:raise ValueError("A kiválasztott verzió már nem aktív.")
    # No content changes; old media remains available. Re-encode the single audio timeline
    # to avoid gaps introduced by legacy independently encoded AAC cuts.
    revise_picture(p,s,parent,parent["plan"],"rebuild-timeline",{"reason":"canonical-60fps"})

def revise_picture(p,s,parent,newplan,kind,detail):
    revision=parent["id"];plan=parent["plan"];spans=newplan["spans"]
    asset=next(a for a in s["assets"] if a["id"]==plan["asset"])
    source=child(p,asset["path"])
    if digest(source)!=asset["sha256"]: raise ValueError("A forrás megváltozott")
    transcript_path=parent.get("transcript") or str(Path(parent["artifacts"][0]["path"]).parent/"transcript.json")
    from audio_sync import validate_aligned
    alternate=validate_aligned(p,s,plan)
    prior=child(p,transcript_path)
    transcript=json.loads(prior.read_text())
    def run(j):
        rev=max(r["id"] for r in s["revisions"])+1
        folder=child(p,f"revisions/v{rev}-{j['id'][:8]}");folder.mkdir()
        atomic(folder/"plan.json",newplan)
        progress(p,s,j,"Kamerakép váltása · a hang változatlan" if kind=="picture-switch" else "Kivágás alkalmazása az eredeti képhez és hanghoz",0,3)
        mp4=folder/"technical-preview.mp4"; srt=folder/"technical-preview.hu.srt"
        begin=time.monotonic()
        if kind in {"edit","picture-switch","rebuild-timeline"}:
            from picture_timeline import preview
            prior_audio=None
            if kind=="picture-switch":
                original=next(x for x in parent["artifacts"] if x["kind"]=="technicalPreview" and x.get("verified"))
                prior_audio=child(p,original["path"])
                if digest(prior_audio)!=original["sha256"]:raise ValueError("A jóváhagyott hangot tartalmazó előzetes megváltozott.")
            info=preview(p,s,newplan,mp4,audio_source=alternate,prior_audio=prior_audio)
        else:info=encode(p,source,spans,mp4,"review",audio_source=alternate)
        progress(p,s,j,"Felirattartományok frissítése",1,3)
        if kind in {"picture-switch","rebuild-timeline"}:
            previous_sub=next(x for x in parent["artifacts"] if x["kind"]=="draftSubtitle" and x.get("verified"))
            f=child(p,previous_sub["path"])
            if digest(f)!=previous_sub["sha256"]:raise ValueError("Megváltozott a felirat.")
            shutil.copyfile(f,srt)
        else:srt.write_text(captions(transcript["segments"],spans,newplan["excluded"]),encoding="utf-8")
        artifacts=[dict(kind=k,path=str(f.relative_to(p)),size=f.stat().st_size,sha256=digest(f),verified=True) for k,f in [("technicalPreview",mp4),("draftSubtitle",srt)]]
        s["revisions"].append(dict(id=rev,parent=revision,plan=newplan,inputHash=fingerprint(newplan),artifacts=artifacts,renderSeconds=round(time.monotonic()-begin,2),duration=float(info["format"]["duration"]),canonicalFPS=60,contentApproved=False,transcript=transcript_path))
        s["activeRevision"]=rev
        j["outputs"]=artifacts
        s["decisions"].append(dict(kind="exclude" if kind=="edit" else kind,revision=revision,result=rev,source=detail,time=now()))
        progress(p,s,j,"Új változat ellenőrizve · a korábbi megmaradt",3,3)
        return "Új változat elkészült; ellenőrizd a kép és hang folytonosságát és a feliratot."
    task(p,s,kind,{"parent":revision,"plan":newplan},run)

def correct(p,s,revision,start,end,text):
    parent=next((r for r in s["revisions"] if r["id"]==revision),None)
    if not parent or s["activeRevision"]!=revision: raise ValueError("A kijelölt változat már nem aktív")
    text=" ".join(text.split())
    if not text or len(text)>1200 or "-->" in text: raise ValueError("Érvénytelen feliratszöveg")
    plan=parent["plan"]
    transcript=json.loads(child(p,parent["transcript"]).read_text())
    matches=[idx for a,b,_,idx in caption_entries(transcript["segments"],plan["spans"],plan.get("excluded",[])) if a==start and b==end]
    if len(matches)!=1: raise ValueError("A pontos mondat nem azonosítható. Válaszd ki újra.")
    i=matches[0]
    v=next(a for a in parent["artifacts"] if a["kind"]=="technicalPreview" and a["verified"])
    if digest(child(p,v["path"]))!=v["sha256"]: raise ValueError("A videó ellenőrzőösszege eltér.")
    def run(j):
        rev=max(r["id"] for r in s["revisions"])+1
        folder=child(p,f"revisions/v{rev}-{j['id'][:8]}");folder.mkdir()
        transcript["segments"][i]["text"]=text
        atomic(folder/"transcript.json",transcript)
        atomic(folder/"plan.json",plan)
        srt=folder/"technical-preview.hu.srt"
        srt.write_text(captions(transcript["segments"],plan["spans"],plan.get("excluded",[])),encoding="utf-8")
        artifacts=[v,dict(kind="draftSubtitle",path=str(srt.relative_to(p)),size=srt.stat().st_size,sha256=digest(srt),verified=True)]
        s["revisions"].append(dict(id=rev,parent=revision,plan=plan,inputHash=fingerprint({"plan":plan,"transcript":digest(folder/"transcript.json")}),artifacts=artifacts,renderSeconds=0,duration=parent["duration"],canonicalFPS=parent.get("canonicalFPS"),contentApproved=False,transcript=str((folder/"transcript.json").relative_to(p))))
        s["activeRevision"]=rev
        s["decisions"].append(dict(kind="captionCorrection",revision=revision,result=rev,sourceSegment=i,time=now()))
        j["outputs"]=artifacts
        progress(p,s,j,"Felirat javítva új változatban",1,1)
        return "A kép és hang változatlan. A kézi feliratjavítás megmarad a későbbi vágásoknál."
    task(p,s,"correct",{"parent":revision,"start":start,"end":end,"text":text},run)


def restore(p,s,revision):
    if any(j["status"] in ACTIVE for j in s["jobs"]): raise ValueError("Először várd meg a futó munkát.")
    if not any(r["id"]==revision for r in s["revisions"]): raise ValueError("Ismeretlen változat")
    s["activeRevision"]=revision
    s["decisions"].append(dict(kind="restore",revision=revision,time=now()))
    save(p,s)


def benchmark(p,s):
    vids=[a for a in s["assets"] if a["role"]=="video"]
    if len(vids)!=1: raise ValueError("A rövid hardverpróbához egyetlen forrásvideó szükséges")
    asset=vids[0];source=child(p,asset["path"])
    if digest(source)!=asset["sha256"]:raise ValueError("Megváltozott forrás")
    stream=next(x for x in asset["media"] if x["codec_type"]=="video")
    if stream.get("color_transfer") in {"smpte2084","arib-std-b67"}:raise ValueError("HDR forrás: külön színkonverziós ellenőrzés szükséges")
    def run(j):
        folder=child(p,f"work/benchmark-{j['id']}");folder.mkdir()
        progress(p,s,j,"Legfeljebb 5 mp · HEVC VideoToolbox 4K60",0,2)
        out=folder/"benchmark-only.mp4"
        begin=time.monotonic()
        result=encode(p,source,[[0,min(5000,round(asset["duration"]*1000))]],out,"benchmark")
        elapsed=time.monotonic()-begin
        v=next(x for x in result["streams"] if x["codec_type"]=="video")
        a=next(x for x in result["streams"] if x["codec_type"]=="audio")
        if (v["width"],v["height"],v["codec_name"],v["codec_tag_string"],v["avg_frame_rate"])!=(3840,2160,"hevc","hvc1","60/1"):raise ValueError("Nem megfelelő 4K60 kimenet")
        if abs(float(v["duration"])-float(a["duration"]))>0.05:raise ValueError("Hang és kép hossza eltér")
        measured=dict(seconds=round(elapsed,3),frames=int(v["nb_frames"]),fps=round(int(v["nb_frames"])/elapsed,2),size=out.stat().st_size,sha256=digest(out),hardware="VideoToolbox (allow_sw=0)",sourceResolution=[stream["width"],stream["height"]])
        atomic(folder/"measure.json",measured)
        j["outputs"]=[{"path":str(out.relative_to(p)),"sha256":measured["sha256"]},{"path":str((folder/"measure.json").relative_to(p)),"sha256":digest(folder/"measure.json")}]
        progress(p,s,j,"A rövid 4K60 próba dekódolása sikerült",2,2)
        return f"4K60 próba: {measured['frames']} képkocka, {measured['seconds']} mp, {measured['fps']} fps. Nem végleges export."
    task(p,s,"benchmark",{"asset":asset["id"],"profile":"4k60-test-v1"},run)


def analyze(p,s):
    from multicam import sound,align,levels
    from picture_quality import compare
    vids=[a for a in s["assets"] if a["role"]=="video" and any(t["codec_type"]=="audio" for t in a["media"])]
    if len(vids)<2:raise ValueError("A kamera-összehasonlításhoz két hangos videó szükséges")
    def run(j):
        folder=child(p,f"work/analysis-{j['id']}");folder.mkdir()
        sounds={}
        for i,a in enumerate(vids):
            progress(p,s,j,f"Hangforrás vizsgálata {i+1}/{len(vids)}",i,len(vids)+1)
            path=child(p,a["path"])
            if digest(path)!=a["sha256"]:raise ValueError("Megváltozott forrás")
            sounds[a["id"]]=sound(BIN/"ffmpeg",path)
        comparisons=[]; visual=[]; visual_warnings=[]
        for i,a in enumerate(vids):
            for b in vids[i+1:]:
                result=align(sounds[a["id"]],sounds[b["id"]])
                result.update(first=a["id"],second=b["id"])
                comparisons.append(result)
                if result.get("strongCorrelation"):
                    progress(p,s,j,"Azonos jelenetek képminőségének vizsgálata",len(vids),len(vids)+1)
                    try:
                        evidence=compare(BIN/"ffmpeg",a,b,child(p,a["path"]),child(p,b["path"]),result)
                        if evidence:visual.append(evidence)
                    except (ValueError,OSError,subprocess.SubprocessError) as exc:
                        visual_warnings.append(f"{a['id']} / {b['id']}: {type(exc).__name__}")
        from source_catalog import coverage
        group_coverage=coverage(vids,s.get("sourceGroups",[]),comparisons)
        report=dict(sync=comparisons,groupCoverage=group_coverage,visual=visual,visualWarnings=visual_warnings,sources=[dict(id=a["id"],levels=levels(sounds[a["id"]])) for a in vids],verified=False)
        atomic(folder/"analysis.json",report)
        j["outputs"]=[{"path":str((folder/"analysis.json").relative_to(p)),"sha256":digest(folder/"analysis.json")}]
        s["analysis"]={"path":str((folder/"analysis.json").relative_to(p)),"strongPairs":sum(bool(x.get("strongCorrelation")) for x in comparisons),"pairs":len(comparisons),"pictureEvidence":[{k:x[k] for k in ("first","second","suggestedPicture")} for x in visual],"pictureWarnings":len(visual_warnings),"groupCoverage":group_coverage}
        progress(p,s,j,"Kamerák összevetése elkészült",len(vids)+1,len(vids)+1)
        return f"{s['analysis']['strongPairs']}/{len(comparisons)} erős hangegyezés. A kép és a főhang ellenőrzése szükséges; nem választok mikrofont pusztán hangerő alapján."
    # Include silent clips too. Adding one invalidates the previous analysis
    # even if the subset usable for audio correlation is unchanged.
    task(p,s,"analysis",{"sources":[a["id"] for a in s["assets"] if a["role"]=="video"],"algorithm":5},run)


def brand_sample(p,s):
    assets=[ROOT/"Remotion/src"/(name+".tsx") for name in ("OpeningCard","PriceTag","SubscribeOverlay","ThankYouCard","Camera02Frame")]
    source=ROOT/"Mac/Studio2/BrandLayer.tsx"
    def run(j):
        folder=child(p,f"work/brand-sample-{j['id']}");folder.mkdir()
        (folder/"src").mkdir(); (folder/"public").mkdir()
        for f in assets:shutil.copyfile(f,folder/"src"/f.name)
        shutil.copyfile(source,folder/"src/index.tsx")
        shutil.copyfile(ROOT/"Remotion/package.json",folder/"package.json")
        shutil.copytree(ROOT/"Remotion/public/sfx",folder/"public/sfx")
        os.symlink(ROOT/"Remotion/node_modules",folder/"node_modules",target_is_directory=True)
        progress(p,s,j,"Eredeti Remotion nyitány, ár, CTA, zárókártya · Chromium",0,2)
        out=folder/"graphics-only.mp4"
        begin=time.monotonic()
        env=dict(os.environ,PATH=str(BIN)+":/usr/bin:/bin:/opt/homebrew/bin")
        with (folder/"render.log").open("wb") as log:
            command([BIN/"node","node_modules/@remotion/cli/remotion-cli.js","render","src/index.tsx","StudioBrandSample",out,"--browser-executable=/Applications/Google Chrome.app/Contents/MacOS/Google Chrome","--chrome-mode=chrome-for-testing","--gl=angle","--scale=0.3333333333333333","--codec=h264","--concurrency=2"],cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT)
        elapsed=time.monotonic()-begin
        info=probe(out);check_media(out,info)
        command([BIN/"ffmpeg","-v","error","-xerror","-i",out,"-f","null","-"],capture_output=True)
        j["outputs"]=[{"path":str(out.relative_to(p)),"sha256":digest(out)}]
        atomic(folder/"measure.json",{"seconds":round(elapsed,3),"output":"graphics-only.mp4","sourceComponents":{f.name:digest(f) for f in assets},"duration":float(info["format"]["duration"])})
        progress(p,s,j,"Grafikapróba elkészült",2,2)
        return f"23 mp grafikai teszt elkészült ({elapsed:.1f} mp). Képi és hangellenőrzés szükséges."
    task(p,s,"brand-sample",{"source":digest(source),"assets":[digest(a) for a in assets],"catalog":"full-v1"},run)


def suggest_new_revision(p,s,previous):
    """Suggest scenes only after an actual new cut, never approve a price."""
    revision=s.get("activeRevision")
    if not revision or revision==previous:return
    if not any(row.get("verified") is True and row.get("kind")=="product" for row in s.get("receiptRows",[])):return
    import price_suggest
    try:
        price_suggest.prepare(p,s,revision)
    except (ValueError,OSError) as exc:
        # A failed optional match must not turn a successfully saved cut into
        # a failed edit. The preview still offers a manual retry.
        print("Az előzetes elkészült. A termékkeresést ismételd meg: "+str(exc)[:240],file=sys.stderr)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",required=True,type=Path)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("create").add_argument("title")
    imp=sub.add_parser("import"); imp.add_argument("id"); imp.add_argument("paths",nargs="+")
    prep=sub.add_parser("prepare");prep.add_argument("id");prep.add_argument("paths",nargs="+")
    sub.add_parser("process").add_argument("id")
    dr=sub.add_parser("draft"); dr.add_argument("id"); dr.add_argument("--source"); dr.add_argument("--audio");dr.add_argument("--sync-confirmation")
    rec=sub.add_parser("recover"); rec.add_argument("id")
    ed=sub.add_parser("edit"); ed.add_argument("id"); ed.add_argument("revision",type=int); ed.add_argument("start",type=int); ed.add_argument("end",type=int)
    sw=sub.add_parser("picture-switch");sw.add_argument("id");sw.add_argument("revision",type=int);sw.add_argument("camera");sw.add_argument("start",type=int);sw.add_argument("end",type=int);sw.add_argument("confirmation")
    rt=sub.add_parser("rebuild-timeline");rt.add_argument("id");rt.add_argument("revision",type=int)
    co=sub.add_parser("correct");co.add_argument("id");co.add_argument("revision",type=int);co.add_argument("start",type=int);co.add_argument("end",type=int);co.add_argument("text")
    et=sub.add_parser("export-trial");et.add_argument("id");et.add_argument("revision",type=int)
    ar=sub.add_parser("approve-trial");ar.add_argument("id");ar.add_argument("revision",type=int);ar.add_argument("confirmation")
    et.add_argument("--resume-job")
    ax=sub.add_parser("approved-export-trial");ax.add_argument("id");ax.add_argument("revision",type=int);ax.add_argument("--resume-job")
    ae=sub.add_parser("approve-and-export-trial");ae.add_argument("id");ae.add_argument("revision",type=int);ae.add_argument("confirmation")
    sc=sub.add_parser("receipt-scan");sc.add_argument("id");sc.add_argument("--resume",action="store_true")
    rc=sub.add_parser("receipt-record");rc.add_argument("id");rc.add_argument("asset");rc.add_argument("index",type=int)
    for arg in ("name","store","paid","quantity","unit","kind","confirmed"):rc.add_argument(arg)
    pk=sub.add_parser("package-trial");pk.add_argument("id");pk.add_argument("revision",type=int)
    pa=sub.add_parser("package-align-brand");pa.add_argument("id");pa.add_argument("revision",type=int)
    pv=sub.add_parser("package-visuals");pv.add_argument("id");pv.add_argument("revision",type=int)
    pf=sub.add_parser("package-frame");pf.add_argument("id");pf.add_argument("revision",type=int);pf.add_argument("position",type=int);pf.add_argument("slot",type=int)
    ps=sub.add_parser("package-save");ps.add_argument("id");ps.add_argument("revision",type=int);ps.add_argument("title");ps.add_argument("description");ps.add_argument("chapters");ps.add_argument("chosen",type=int)
    bt=sub.add_parser("brand-trial");bt.add_argument("id");bt.add_argument("revision",type=int)
    bp=sub.add_parser("brand-plan");bp.add_argument("id");bp.add_argument("revision",type=int)
    bm4=sub.add_parser("brand-master-trial");bm4.add_argument("id");bm4.add_argument("revision",type=int);bm4.add_argument("confirmation");bm4.add_argument("--resume-job")
    bv=sub.add_parser("brand-review");bv.add_argument("id");bv.add_argument("revision",type=int)
    ab=sub.add_parser("audio-ab");ab.add_argument("id");ab.add_argument("picture");ab.add_argument("audio")
    pg=sub.add_parser("price-suggest");pg.add_argument("id");pg.add_argument("revision",type=int)
    pl=sub.add_parser("price-link");pl.add_argument("id");pl.add_argument("revision",type=int);pl.add_argument("row");pl.add_argument("start",type=int);pl.add_argument("end",type=int);pl.add_argument("confirmed")
    br=sub.add_parser("brand-sample");br.add_argument("id")
    ana=sub.add_parser("analyze");ana.add_argument("id")
    ds=sub.add_parser("delivery-simulation");ds.add_argument("id");ds.add_argument("revision",type=int);ds.add_argument("operation");ds.add_argument("confirmation");ds.add_argument("values",nargs="*")
    bm=sub.add_parser("benchmark");bm.add_argument("id")
    rs=sub.add_parser("restore"); rs.add_argument("id"); rs.add_argument("revision",type=int)
    args=parser.parse_args()
    base=args.base
    if args.action=="create": print(json.dumps(create(base,args.title),ensure_ascii=False)); return
    p=project(base,args.id)
    with lock(p):
        s=load(p)
        previous_revision=s.get("activeRevision")
        if args.action in {"import","prepare","process"}:
            if args.action!="process":import_files(p,s,args.paths)
            if args.action!="import":process(p,s)
        elif args.action=="draft":
            with (base/".model.lock").open("a") as model_lock:
                fcntl.flock(model_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                draft(p,s,args.source,args.audio,args.sync_confirmation)
        elif args.action in {"receipt-scan","receipt-record"}:
            import receipts
            if args.action=="receipt-scan":receipts.scan(p,s,explicit=not args.resume)
            else:receipts.record(p,s,args.asset,args.index,args.name,args.store,args.paid,args.quantity,args.unit,args.kind,args.confirmed)
        elif args.action in {"package-trial","package-save","package-visuals","package-frame","package-align-brand"}:
            import package_trial
            if args.action=="package-trial":package_trial.prepare(p,s,args.revision)
            elif args.action=="package-align-brand":package_trial.align_brand(p,s,args.revision)
            elif args.action=="package-visuals":package_trial.visuals(p,s,args.revision)
            elif args.action=="package-frame":package_trial.select_frame(p,s,args.revision,args.position,args.slot)
            else:package_trial.save(p,s,args.revision,args.title,args.description,args.chapters,args.chosen)
        elif args.action=="audio-ab":
            import audio_ab
            audio_ab.prepare(p,s,args.picture,args.audio)
        elif args.action=="price-suggest":
            import price_suggest
            price_suggest.prepare(p,s,args.revision)
        elif args.action=="price-link":
            import price_timeline
            price_timeline.record(p,s,args.revision,args.row,args.start,args.end,args.confirmed)
        elif args.action=="brand-plan":
            import review_brand
            review_brand.prepare(p,s,args.revision)
        elif args.action=="brand-master-trial":
            import branded_master_trial
            branded_master_trial.run(p,s,args.revision,args.confirmation,args.resume_job)
        elif args.action in {"brand-trial","brand-review"}:
            import brand_trial
            brand_trial.run(p,s,args.revision,review=args.action=="brand-review")
        elif args.action in {"export-trial","approve-trial","approved-export-trial","approve-and-export-trial"}:
            import export_trial, trial_approval
            if args.action=="approve-trial":trial_approval.approve(p,s,args.revision,export_trial.PROFILE,args.confirmation)
            else:
                if args.action=="approve-and-export-trial":trial_approval.approve(p,s,args.revision,export_trial.PROFILE,args.confirmation)
                export_trial.render(p,s,args.revision,approved=args.action!="export-trial",resume_job=getattr(args,"resume_job",None))
        elif args.action=="delivery-simulation":
            import delivery_simulation
            delivery_simulation.simulate(p,s,args.revision,args.operation,args.values,args.confirmation)
        elif args.action=="brand-sample": brand_sample(p,s)
        elif args.action=="benchmark": benchmark(p,s)
        elif args.action=="analyze": analyze(p,s)
        elif args.action=="picture-switch": switch_picture(p,s,args.revision,args.camera,args.start,args.end,args.confirmation)
        elif args.action=="edit": edit(p,s,args.revision,args.start,args.end)
        elif args.action=="rebuild-timeline": rebuild_timeline(p,s,args.revision)
        elif args.action=="correct": correct(p,s,args.revision,args.start,args.end,args.text)
        elif args.action=="restore": restore(p,s,args.revision)
        elif args.action=="recover":
            recover_jobs(p,s)
        if args.action in {"draft","prepare","process","edit","correct"}:
            suggest_new_revision(p,s,previous_revision)
if __name__=="__main__":
    try: main()
    except BlockingIOError: print("A projektet éppen egy másik munkás használja.",file=sys.stderr); sys.exit(75)
    except Exception as e: print(str(e),file=sys.stderr); sys.exit(1)
