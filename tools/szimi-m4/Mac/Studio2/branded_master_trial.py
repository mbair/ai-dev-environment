"""Bounded original-resolution arculati 4K rehearsal, never publishable.
Render only sparse transparent graphic clips, then compose against verified 4K body.
Reuse the exact reviewed audio and SRT, no additional music generation.
"""
import json,os,shutil,time,uuid
import engine as e
import master_plan as m
from export_trial import PROFILE,current_export,frame_info,packet_grid
from trial_approval import require
from price_timeline import current

def exact_review(p,s,revision):
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A változat nem aktív.")
    proposal=next((x for x in reversed(s.get("brandProposals",[])) if x["revision"]==revision and not x.get("stale")),None)
    if not proposal or proposal["evidenceHash"]!=e.fingerprint(current(s,revision)):raise ValueError("Az arculati terv vagy árak megváltoztak.")
    review=next((x for x in reversed(s.get("brandReviews",[])) if x["revision"]==revision and x["key"]==proposal["key"]),None)
    if not review or review.get("alphaAuditPassed") is not True:raise ValueError("Előbb az ellenőrzött grafikai rétegekkel készült arculati előzetes szükséges.")
    approval=require(p,s,revision,PROFILE)
    body=next((x for x in reversed(s.get("trialExports",[])) if x["revision"]==revision and x["approval"]==approval and current_export(x)),None)
    if not body:raise ValueError("Előbb az eredeti forrásokból készült rövid 4K-próba szükséges.")
    for x in (review,body):
        for kind in ("video","subtitle"):
            path=e.child(p,x[kind])
            if e.digest(path)!=x[kind+"Hash"]:raise ValueError("A kijelölt média vagy felirat megváltozott.")
    for kind in ("technicalPreview","draftSubtitle"):
        a=next(x for x in r["artifacts"] if x["kind"]==kind and x.get("verified"))
        if a["sha256"]!=proposal["sourceHashes"][kind] or e.digest(e.child(p,a["path"]))!=a["sha256"]:raise ValueError("A terv alapanyaga megváltozott.")
    n=int(next(x for x in e.probe(e.child(p,body["video"]))["streams"] if x["codec_type"]=="video")["nb_frames"])
    frame_info(e.child(p,body["video"]),n);packet_grid(e.child(p,body["video"]),n)
    plan=m.compile_plan(proposal["props"],n)
    snapshot=e.child(p,review["video"]).parent
    components={name:e.digest(snapshot/"src"/name) for name in ("OpeningCard.tsx","PriceTag.tsx","SubscribeOverlay.tsx","ThankYouCard.tsx","Camera02Frame.tsx")}
    components["BrandLayer.tsx"]=e.digest(snapshot/"src/index.tsx")
    snapshot_key=e.fingerprint({"props":proposal["props"],"body":proposal["sourceHashes"]["technicalPreview"],"intro":e.digest(snapshot/"public/intro.mp4"),"components":components,"sfx":{f.name:e.digest(f) for f in (snapshot/"public/sfx").glob("*.mp3")},"package":e.digest(snapshot/"package.json")})
    if json.loads((snapshot/"base-manifest.json").read_text())["key"]!=snapshot_key:raise ValueError("Nem azonos az előzetes renderelt grafikai forrása.")
    return plan,body,review,snapshot,snapshot_key

ALPHA_PROFILE="1080p60-prores4444-alpha-v2-swangle-single"
ALPHA_SAMPLE=160*90

def verify_alpha_frames(raw,frames,kind):
    """Reject absent frames within each approved graphic's stable visible hold.
    Downsample alpha only (not the user's picture); include fade intervals only
    where opacity is known to be stable. This is a minimum visibility gate,
    not proof of pixel-perfect motion or legibility."""
    if len(raw)!=frames*ALPHA_SAMPLE:raise ValueError("Hiányos alfa képkockasor.")
    bounds={"cta":(42,306),"opening":(54,258),"closing":(0,frames),"price":(36,frames-27)}
    if kind not in bounds:raise ValueError("Ismeretlen grafikai típus.")
    lo,hi=bounds[kind]
    if not 0<=lo<hi<=frames:raise ValueError("Érvénytelen láthatósági tartomány.")
    # At least 16 fully opaque equivalent pixels (very conservative at 160x90).
    missing=[i for i in range(lo,hi) if sum(raw[i*ALPHA_SAMPLE:(i+1)*ALPHA_SAMPLE])<16*255]
    if missing:raise ValueError(f"A(z) {kind} grafika {len(missing)} látható képkockán eltűnt: {missing[:20]}. Nem elfogadható.")

def check_clip(path,frames,kind):
    v=next(x for x in e.probe(path)["streams"] if x["codec_type"]=="video")
    if (v["width"],v["height"],v["avg_frame_rate"],int(v.get("nb_frames",0)))!=(1920,1080,"60/1",frames) or not v["pix_fmt"].startswith("yuva"):
        raise ValueError("A grafikai klip képkockaszáma vagy alfa csatornája hibás.")
    raw=e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",path,"-map","0:v:0","-vf","alphaextract,scale=160:90","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
    verify_alpha_frames(raw,frames,kind)

def run_logged(args,log,frames,poll,parser,cwd=None,env=None):
    """Progress comes from completed frames, not a fabricated percentage."""
    with log.open("wb") as out:
        proc=e.subprocess.Popen([str(x) for x in args],cwd=cwd,env=env,stdout=out,stderr=e.subprocess.STDOUT,stdin=e.subprocess.DEVNULL)
        last=-1;begin=time.monotonic()
        try:
            while proc.poll() is None:
                count=parser(log,frames)
                if count>last:
                    poll(count,time.monotonic()-begin);last=count
                time.sleep(2)
            if proc.returncode:raise RuntimeError(f"A 4K próba egy szakasza hibával leállt ({proc.returncode}). A korábbi fájlok megmaradtak; napló: {log.name}")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(timeout=10)
                except e.subprocess.TimeoutExpired:proc.kill();proc.wait()
    poll(frames,time.monotonic()-begin)

def ffmpeg_count(log,frames):
    import re
    try:
        with log.open("rb") as f:
            f.seek(max(0,log.stat().st_size-16384));tail=f.read().decode(errors="replace")
        return max((min(frames,int(n)) for n in re.findall(r"(?:^|\n)frame=(\d+)",tail)),default=0)
    except OSError:return 0

def clip(p,folder,ev,snapshot_key,env,poll):
    key=e.fingerprint({"source":snapshot_key,"props":ev["props"],"profile":ALPHA_PROFILE})
    cache=e.child(p,"work/graphic-cache/"+key);cache.mkdir(parents=True,exist_ok=True)
    manifest=cache/"manifest.json"
    if manifest.is_file():
        try:
            old=json.loads(manifest.read_text());path=e.child(p,str((cache/old["file"]).relative_to(p)))
            if path.parent==cache and old["key"]==key and e.digest(path)==old["sha256"]:
                check_clip(path,ev["frames"],ev["kind"]);return path,True
        except (ValueError,OSError,KeyError,StopIteration,e.subprocess.SubprocessError):pass
    props=folder/("event-"+ev["key"]+".json");e.atomic(props,ev["props"])
    target=cache/("clip-"+uuid.uuid4().hex+".mov")
    from brand_trial import rendered_count
    run_logged([e.BIN/"node","node_modules/@remotion/cli/remotion-cli.js","render","src/index.tsx","StudioBrandLayer",target,"--props="+props.name,"--browser-executable=/Applications/Google Chrome.app/Contents/MacOS/Google Chrome","--chrome-mode=chrome-for-testing","--gl=swangle","--scale=0.5","--codec=prores","--prores-profile=4444","--pixel-format=yuva444p10le","--image-format=png","--muted","--concurrency=1"],folder/("event-"+ev["key"]+".log"),ev["frames"],poll,rendered_count,cwd=folder,env=env)
    check_clip(target,ev["frames"],ev["kind"]);e.atomic(manifest,dict(key=key,file=target.name,sha256=e.digest(target)))
    return target,False

def compose_args(plan,source,intro,files,audio,width,height):
    """Identical timed layers at either output resolution; audio copied unchanged."""
    args=[e.BIN/"ffmpeg","-nostdin","-v","error","-progress","pipe:1","-nostats","-n","-i",source,"-i",intro,"-i",source,"-f","lavfi","-i",f"color=c=0x453b36:s={width}x{height}:r=60:d=6"]
    for ev in plan["events"]:args+=["-i",files[ev["key"]]]
    args+=["-i",audio,"-filter_complex_threads","3","-filter_complex",m.filter_graph(plan,width,height),"-map","[final]","-map",f"{4+len(plan['events'])}:a:0","-c:a","copy"]
    if width==3840:args+=["-c:v","hevc_videotoolbox","-allow_sw","0","-bf","0","-b:v","45M","-tag:v","hvc1"]
    elif width==1280:args+=["-c:v","h264_videotoolbox","-allow_sw","0","-bf","0","-b:v","6M"]
    else:raise ValueError("Ismeretlen próbafelbontás.")
    return [*args,"-bsf:v","setts=pts=N*256:dts=N*256:duration=256:time_base=1/15360","-video_track_timescale","15360","-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709","-movflags","+faststart"]

def graphic_hashes(files):
    return {k:e.digest(v) for k,v in files.items()}

def verify_shared_graphics(review,files):
    if review.get("alphaAuditPassed") is not True or review.get("alphaProfile")!=ALPHA_PROFILE or review.get("graphicHashes")!=graphic_hashes(files):
        raise ValueError("A 4K grafikai rétegei nem azonosak az ellenőrzött előzetessel. Készíts új előzetest.")

def audio_hash(path):
    return e.command([e.BIN/"ffmpeg","-v","error","-i",path,"-map","0:a:0","-c","copy","-f","hash","-hash","sha256","-"],capture_output=True).stdout

def verified_checkpoint(p,job,frames):
    record=job.get("encodedCheckpoint")
    if not isinstance(record,dict):return None
    try:
        if not e.re.fullmatch("[a-f0-9]{32}",job["id"]):return None
        file=e.child(p,"work/master-brand-"+job["id"]+"/4K60-ARCULATI-TECHNICAL-NOT-PUBLISHABLE.mp4")
        if not file.is_file() or e.digest(file)!=record["sha256"]:return None
        frame_info(file,frames)
        packet_grid(file,frames)
        return file
    except (OSError,ValueError,TypeError,KeyError,StopIteration,e.subprocess.SubprocessError):
        return None

def validate_subtitle(path,expected,frames):
    from review_brand import cues
    if e.digest(path)!=expected:raise ValueError("A felirat megváltozott.")
    rows=cues(path.read_text(encoding="utf-8-sig"))
    if not rows or rows[-1][1]>round(frames*1000/60)+1 or any(not text.strip() for _,_,text in rows):
        raise ValueError("A felirat üres vagy túlnyúlik a videón.")
    return len(rows)

def run(p,s,revision,confirmation,resume_job=None):
    if confirmation!=("resume" if resume_job is not None else "confirmed"):raise ValueError("Külön arculatos 4K-próba jóváhagyása szükséges.")
    plan,body,review,snapshot,snapshot_key=exact_review(p,s,revision)
    if shutil.disk_usage(p).free<15_000_000_000:raise ValueError("Legalább 15 GB szabad tárhely szükséges.")
    request=dict(revision=revision,approval=body["approval"],reviewKey=review["key"],layers=review["graphicHashes"],profile=PROFILE,graph=m.filter_graph(plan),plan=plan,body=body["videoHash"],review=review["videoHash"],subtitle=review["subtitleHash"],graphics=snapshot_key,alphaProfile=ALPHA_PROFILE)
    previous=None
    if resume_job is not None:
        from export_trial import check_resume
        check_resume(s,resume_job,"brand-master-trial",request)
        previous=s["jobs"][-1]
    validate_subtitle(e.child(p,review["subtitle"]),review["subtitleHash"],plan["frames"])
    def work(j):
        folder=e.child(p,"work/master-brand-"+j["id"]);folder.mkdir()
        shutil.copytree(snapshot/"src",folder/"src");(folder/"public").mkdir()
        shutil.copytree(snapshot/"public/sfx",folder/"public/sfx")
        shutil.copyfile(snapshot/"package.json",folder/"package.json")
        os.symlink(e.ROOT/"Remotion/node_modules",folder/"node_modules",target_is_directory=True)
        env=dict(os.environ,PATH=str(e.BIN)+":/usr/bin:/bin:/opt/homebrew/bin")
        start=time.monotonic();files={};hits=0;unique={ev["key"]:ev["frames"] for ev in plan["events"]};graphics=sum(unique.values());total=graphics+plan["frames"]+1;done=0
        e.atomic(folder/"plan.json",request)
        for ev in plan["events"]:
            if ev["key"] in files:continue
            def update(n,elapsed):
                eta=round(elapsed*(ev["frames"]-n)/max(n,1)) if n>=30 else None
                suffix=f" · kb. {eta//60} perc {eta%60} mp" if eta is not None else ""
                e.progress(p,s,j,f"Arculati grafika {len(files)+1}/{plan['uniqueClips']}: {n}/{ev['frames']} képkocka"+suffix,done+n,total)
            update(0,0)
            path,hit=clip(p,folder,ev,snapshot_key,env,update);files[ev["key"]]=path;hits+=hit;done+=ev["frames"]
        e.progress(p,s,j,"Forrásból készült 4K kép és átlátszó grafikák összefűzése",graphics,total)
        # Exact reviewed body, original intro, body remainder, solid closing canvas.
        source=e.child(p,body["video"]);audio=e.child(p,review["video"])
        verify_shared_graphics(review,files)
        args=compose_args(plan,source,snapshot/"public/intro.mp4",files,audio,3840,2160)
        target=folder/"4K60-ARCULATI-TECHNICAL-NOT-PUBLISHABLE.mp4"
        def encoding(n,elapsed):
            eta=round(elapsed*(plan["frames"]-n)/max(n,1)) if n>=30 else None
            suffix=f" · kb. {eta//60} perc {eta%60} mp" if eta is not None else ""
            e.progress(p,s,j,f"4K60 kódolás: {n}/{plan['frames']} képkocka"+suffix,graphics+n,total)
        prior=verified_checkpoint(p,previous,plan["frames"]) if previous else None
        section_metrics={}
        if prior:
            shutil.copyfile(prior,target)
            if e.digest(target)!=previous["encodedCheckpoint"]["sha256"]:raise ValueError("A másolt videó eltér.")
        else:
            from brand_sections import encode
            section_metrics=encode(p,folder,request,args,audio,target,encoding,run_logged,ffmpeg_count)
        e.progress(p,s,j,"4K és hang ellenőrzése",total-1,total)
        data=frame_info(target,plan["frames"]);packet_grid(target,plan["frames"])
        v=next(x for x in data["streams"] if x["codec_type"]=="video");a=next(x for x in data["streams"] if x["codec_type"]=="audio")
        diff=abs(float(v["duration"])-float(a["duration"]))
        if diff>.05:raise ValueError("A 4K kép és az előzetes hangja eltér.")
        if audio_hash(target)!=audio_hash(audio):raise ValueError("Megváltozott a jóváhagyott előzetes hangja.")
        e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",target,"-f","null","-"],capture_output=True)
        j["encodedCheckpoint"]=dict(sha256=e.digest(target))
        e.progress(p,s,j,"Hangminőség és magyar felirat ellenőrzése",total-1,total)
        import audio_qc
        audio_audit=audio_qc.measure(target)
        e.atomic(folder/"audio-audit.json",audio_audit)
        audio_qc.gate(audio_audit)
        subtitle=folder/"4K60-ARCULATI-TECHNICAL.hu.srt";shutil.copyfile(e.child(p,review["subtitle"]),subtitle)
        count=validate_subtitle(subtitle,review["subtitleHash"],plan["frames"])
        seconds=max(.001,round(time.monotonic()-start,3))
        metrics=dict(**section_metrics,reusedEncoding=prior is not None,bytes=target.stat().st_size,subtitleCount=count,processingFps=round(plan["frames"]/seconds,2),audioAudit=audio_audit,technicalOnly=True,revision=revision,frames=plan["frames"],seconds=seconds,uniqueClips=plan["uniqueClips"],cachedClips=hits,avDifference=diff,bodyHash=body["videoHash"],reviewVideoHash=review["videoHash"])
        e.atomic(folder/"measure.json",metrics)
        j["outputs"]=[dict(path=str(x.relative_to(p)),sha256=e.digest(x)) for x in (target,subtitle,folder/"measure.json")]
        s.setdefault("brandMasters",[]).append(dict(revision=revision,exportSchema=PROFILE["schema"],key=review["key"],video=str(target.relative_to(p)),subtitle=str(subtitle.relative_to(p)),videoHash=e.digest(target),subtitleHash=e.digest(subtitle),bodyHash=body["videoHash"],reviewVideoHash=review["videoHash"],seconds=seconds,technicalOnly=True,audioAudit=audio_audit,alphaAuditPassed=True,alphaProfile=ALPHA_PROFILE,graphicHashes=graphic_hashes(files)))
        e.progress(p,s,j,"Arculatos 4K technikai próba ellenőrizve",total,total)
        return "Arculatos 4K próba elkészült. Fejlesztői vízjel, nem publikálható."
    e.task(p,s,"brand-master-trial",dict(request=request,attempt=uuid.uuid4().hex),work)
