"""Bounded arculati integration fixture: test-only graphics, never a real episode."""
from pathlib import Path
import json, os, shutil, time, re
import engine as e
import editorial

def trial_plan(body_seconds):
    body=round(body_seconds*60)
    if not 49*60<=body<=79*60:raise ValueError("Az arculati integrációs próbához 49–79 mp technikai előzetes kell.")
    hook=240;intro=300;closing=body+intro;total=closing+360
    # Fixed test-only event data, no actual shopping claim.
    price_start=20*60
    ctas=[11*60,round(total/2),closing-360]
    rows=[dict(id="sample",store="TESZT",kind="product",evidence="fiktív teszt",unit="db",verified=True,paid="999",quantity="1")]
    def ms(x):return round(x*1000/60)
    product=dict(name="Fiktív teszttétel",store="TESZT",receiptID="sample",unitPrice="999",show=[ms(price_start),ms(price_start+360)],card=[ms(price_start),ms(price_start+360)])
    # Fixture validates structure only; not human approval or proof of actual product.
    check=dict(format="longHaul",durationMs=ms(total),products=[product],receiptRows=rows,ctaMs=[ms(t) for t in ctas],overhead=[],speechReviewed=True,musicReviewed=True)
    errors=editorial.validate(check)
    if errors:raise ValueError("A fiktív próbatervezés nem megfelelő: "+"; ".join(errors))
    props=dict(duration=total,bodyFrames=body,hookFrames=hook,introFrames=intro,opening=dict(from_=540,title=["Technikai","arculati próba"],slips=[["TESZT","Nem éles"],["MINTA","Fiktív ár"]]),prices=[dict(from_=price_start,duration=360,name="Fiktív teszttétel",price="999 Ft",detail="Nem valódi termékár")],ctas=ctas,overhead=[],closing=closing)
    for obj in [props["opening"],*props["prices"]]:obj["from"]=obj.pop("from_")
    return props

def shift_srt(text,break_ms=4000,added=5000):
    # Split an overlapping subtitle at the intro gap, preserving text on only one side.
    # An ambiguous crossing cue is flagged for review rather than silently moved.
    entries=[];cross=0
    def read(t):
        h,m,s,ms=map(int,re.split("[:,]",t));return ((h*60+m)*60+s)*1000+ms
    for block in text.strip().split("\n\n"):
        lines=block.splitlines()
        if len(lines)<3:continue
        lo,hi=map(read,lines[1].split(" --> "))
        if lo<break_ms<hi:cross+=1;hi=break_ms
        elif lo>=break_ms:lo+=added;hi+=added
        if hi>lo:entries.append((lo,hi,"\n".join(lines[2:])))
    return "\n\n".join(f"{i}\n{e.timestamp(a)} --> {e.timestamp(b)}\n{t}" for i,(a,b,t) in enumerate(entries,1))+"\n",cross

def teaser_srt(text,start_ms,length_ms,intro_ms):
    from review_brand import cues
    original=cues(text);entries=[];cross=0;end_ms=start_ms+length_ms
    for a,b,t in original:
        if a<end_ms and start_ms<b:
            lo=max(a,start_ms)-start_ms;hi=min(b,end_ms)-start_ms
            if (a<start_ms-9 or b>end_ms+9):cross+=1
            if hi>lo:entries.append((lo,hi,t))
    shift=length_ms+intro_ms
    entries.extend((a+shift,b+shift,t) for a,b,t in original)
    return "\n\n".join(f"{i}\n{e.timestamp(a)} --> {e.timestamp(b)}\n{t}" for i,(a,b,t) in enumerate(entries,1))+"\n",cross

def rendered_count(log,frames):
    """Read only the recent tail, tolerate ANSI/progress carriage returns."""
    import re
    try:
        with log.open("rb") as f:
            f.seek(max(0,log.stat().st_size-16384));tail=f.read().decode(errors="replace")
        found=[int(n) for n,total in re.findall(r"Rendered\s+(\d+)/(\d+)",tail) if int(total)==frames and 0<=int(n)<=frames]
        return max(found,default=0)
    except OSError:return 0

def render_with_progress(p,s,j,folder,args,env,frames,total=None):
    total=total or frames+3
    log=folder/"render.log"
    begin=time.monotonic();last=-1
    with log.open("wb") as out:
        process=e.subprocess.Popen([str(x) for x in args],cwd=folder,env=env,stdout=out,stderr=e.subprocess.STDOUT,stdin=e.subprocess.DEVNULL)
        try:
            while process.poll() is None:
                count=rendered_count(log,frames)
                if count>last:
                    elapsed=time.monotonic()-begin
                    eta=round(elapsed*(frames-count)/max(1,count)) if count>=30 else None
                    label=f"Arculati grafika: {count}/{frames} képkocka"+(f" · kb. {eta//60} perc {eta%60} mp" if eta is not None else " · előkészítés")
                    e.progress(p,s,j,label,count,total);last=count
                time.sleep(2)
            if process.returncode:
                raise RuntimeError(f"Az arculati renderelő hibával leállt ({process.returncode}). A korábbi változat megmaradt; a részletes napló a munkamappában található.")
        finally:
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=10)
                except e.subprocess.TimeoutExpired:process.kill();process.wait()
    e.progress(p,s,j,"Arculati kép elkészült · médiaellenőrzés",frames,total)

def run(p,s,revision,review=False):
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A kijelölt változat már nem aktív")
    # Explicit fixture command. Never installed as normal render or upload.
    proposal=None
    if review:
        from review_brand import prepare
        proposal=prepare(p,s,revision);props=proposal["props"]
    else:props=trial_plan(r["duration"])
    a={x["kind"]:x for x in r["artifacts"]}
    for kind in ("technicalPreview","draftSubtitle"):
        if not a[kind]["verified"] or e.digest(e.child(p,a[kind]["path"]))!=a[kind]["sha256"]:raise ValueError("Megváltozott próbaanyag.")
    components=[e.ROOT/"Remotion/src"/(n+".tsx") for n in ("OpeningCard","PriceTag","SubscribeOverlay","ThankYouCard","Camera02Frame")]
    source=e.ROOT/"Mac/Studio2/BrandLayer.tsx"
    music=e.ROOT/"Kozos/Audio/Beds/Szimi_Otthonos_akusztikus_hatterzene.mp3"
    intro=e.ROOT/"Remotion/public/episode-final/intro.mp4"
    component_hashes={f.name:e.digest(f) for f in [*components,source]}
    sfx_hashes={f.name:e.digest(f) for f in (e.ROOT/"Remotion/public/sfx").glob("*.mp3")}
    intro_hash=e.digest(intro);music_hash=e.digest(music);package_hash=e.digest(e.ROOT/"Remotion/package.json")
    key=e.fingerprint({"props":props,"body":a["technicalPreview"]["sha256"],"intro":intro_hash,"components":component_hashes,"sfx":sfx_hashes,"package":package_hash})
    def render(j):
        folder=e.child(p,"work/brand-trial-"+j["id"]);folder.mkdir()
        (folder/"src").mkdir();public=folder/"public";public.mkdir()
        for f in components:shutil.copyfile(f,folder/"src"/f.name)
        shutil.copyfile(source,folder/"src/index.tsx")
        shutil.copyfile(e.ROOT/"Remotion/package.json",folder/"package.json")
        shutil.copytree(e.ROOT/"Remotion/public/sfx",public/"sfx")
        os.symlink(e.ROOT/"Remotion/node_modules",folder/"node_modules",target_is_directory=True)
        shutil.copyfile(e.child(p,a["technicalPreview"]["path"]),public/"body.mp4");shutil.copyfile(intro,public/"intro.mp4")
        copied={f.name:e.digest(folder/"src"/f.name) for f in components}
        copied[source.name]=e.digest(folder/"src/index.tsx")
        if copied!=component_hashes or {f.name:e.digest(f) for f in (public/"sfx").glob("*.mp3")}!=sfx_hashes or e.digest(public/"intro.mp4")!=intro_hash or e.digest(public/"body.mp4")!=a["technicalPreview"]["sha256"] or e.digest(folder/"package.json")!=package_hash:
            raise ValueError("A render alapanyagai másolás közben megváltoztak.")
        e.atomic(folder/"props.json",props)
        frames=props["duration"];graphic_frames=0
        if proposal:
            import master_plan as master
            plan=master.compile_plan(props,props["bodyFrames"])
            graphic_frames=sum({x["key"]:x["frames"] for x in plan["events"]}.values())
        total=frames+3+(graphic_frames+frames if proposal else 0)
        e.progress(p,s,j,"Arculati integráció · nyitány, intró, ellenőrzött grafika és zárás",0,total)
        base=folder/"base.mp4";begin=time.monotonic()
        env=dict(os.environ,PATH=str(e.BIN)+":/usr/bin:/bin:/opt/homebrew/bin")
        reused=False
        for previous in (p/"work").glob("brand-trial-*"):
            manifest=previous/"base-manifest.json"
            if previous==folder or not manifest.is_file():continue
            try:
                m=json.loads(manifest.read_text())
                candidate=e.child(p,str((previous/"base.mp4").relative_to(p)))
                if m["key"]!=key or e.digest(candidate)!=m["sha256"]:continue
                info=e.probe(candidate);stream=next(x for x in info["streams"] if x["codec_type"]=="video")
                if int(stream["nb_frames"])!=props["duration"]:continue
                shutil.copyfile(candidate,base);reused=True;break
            except (OSError,ValueError,KeyError,StopIteration):continue
        if not reused:
            render_with_progress(p,s,j,folder,[e.BIN/"node","node_modules/@remotion/cli/remotion-cli.js","render","src/index.tsx","StudioBrandTrial",base,"--props=props.json","--browser-executable=/Applications/Google Chrome.app/Contents/MacOS/Google Chrome","--chrome-mode=chrome-for-testing","--gl=angle","--scale=0.3333333333333333","--codec=h264","--concurrency=2"],env,frames,total)
        e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",base,"-f","null","-"],capture_output=True)
        e.atomic(folder/"base-manifest.json",{"key":key,"sha256":e.digest(base)})
        elapsed=time.monotonic()-begin
        e.progress(p,s,j,"Zene halkítása és hangkeverés",frames+1,total)
        dest=folder/("audio-reference-NOT-PUBLISHABLE.mp4" if proposal else "brand-trial-NOT-PUBLISHABLE.mp4")
        # Music bed is ducked from the actual speech/effects mix; one final loudness pass.
        graph="[0:a]asplit=2[voice][side];[1:a]volume=0.075[music];[music][side]sidechaincompress=threshold=0.025:ratio=4:attack=15:release=450[duck];[voice][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,atrim=duration="+str(props["duration"]/60)+",asetpts=PTS-STARTPTS[a]"
        if e.digest(music)!=music_hash:raise ValueError("A háttérzene a render közben megváltozott.")
        e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-n","-i",base,"-stream_loop","-1","-i",music,"-filter_complex",graph,"-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",dest],capture_output=True)
        checked={}
        if proposal:
            import branded_master_trial as shared
            files={};done=frames+1
            for ev in plan["events"]:
                if ev["key"] in files:continue
                def update(n,elapsed):
                    e.progress(p,s,j,f"Ellenőrzött grafika {len(files)+1}/{plan['uniqueClips']}: {n}/{ev['frames']}",done+n,total)
                path,_=shared.clip(p,folder,ev,key,env,update);files[ev["key"]]=path;done+=ev["frames"]
            audio_reference=dest;dest=folder/"brand-review-AUDITED-NOT-PUBLISHABLE.mp4"
            def update(n,elapsed):
                e.progress(p,s,j,f"Ellenőrzött 720p kép: {n}/{plan['frames']} képkocka",done+n,total)
            args=shared.compose_args(plan,public/"body.mp4",public/"intro.mp4",files,audio_reference,1280,720)
            shared.run_logged([*args,dest],folder/"compose-preview.log",plan["frames"],update,shared.ffmpeg_count)
            shared.packet_grid(dest,plan["frames"])
            if shared.audio_hash(dest)!=shared.audio_hash(audio_reference):raise ValueError("A grafikai előzetes hangja megváltozott.")
            checked=dict(alphaAuditPassed=True,alphaProfile=shared.ALPHA_PROFILE,graphicHashes=shared.graphic_hashes(files))
        e.progress(p,s,j,"Teljes dekódolás és felirat-időzítés",total-1,total)
        info=e.probe(dest);e.check_media(dest,info)
        e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",dest,"-f","null","-"],capture_output=True)
        v=next(x for x in info["streams"] if x["codec_type"]=="video");audio=next(x for x in info["streams"] if x["codec_type"]=="audio")
        if proposal and (v["width"],v["height"],v["avg_frame_rate"],v["codec_name"])!=(1280,720,"60/1","h264"):raise ValueError("Az előzetes nem 720p60 H.264.")
        if int(v["nb_frames"])!=props["duration"] or abs(float(v["duration"])-float(audio["duration"]))>.05:raise ValueError("A teljes arculati próba nem megfelelő hosszú.")
        if e.digest(music)!=music_hash or e.digest(e.child(p,a["draftSubtitle"]["path"]))!=a["draftSubtitle"]["sha256"]:raise ValueError("A hang vagy felirat megváltozott.")
        import audio_qc
        audio_audit=audio_qc.measure(dest)
        e.atomic(folder/"audio-audit.json",audio_audit)
        audio_qc.gate(audio_audit)
        raw=e.child(p,a["draftSubtitle"]["path"]).read_text()
        if props.get("teaser"):text,cross=teaser_srt(raw,round(props["hookStartFrame"]*1000/60),round(props["hookFrames"]*1000/60),round(props["introFrames"]*1000/60))
        else:text,cross=shift_srt(raw,round(props["hookFrames"]*1000/60),round(props["introFrames"]*1000/60))
        srt=folder/"brand-trial.hu.srt";srt.write_text(text)
        metrics=dict(audioAudit=audio_audit,renderSeconds=round(elapsed,3),totalSeconds=round(time.monotonic()-begin,3),frames=props["duration"],crossingCaptionNeedsReview=cross,baseReused=reused,technicalOnly=True,sourceHashes={**component_hashes,music.name:music_hash,intro.name:intro_hash})
        e.atomic(folder/"measure.json",metrics)
        j["outputs"]=[dict(path=str(f.relative_to(p)),sha256=e.digest(f)) for f in (dest,srt,folder/"measure.json")]
        if proposal:
            s.setdefault("brandReviews",[]).append(dict(revision=revision,key=proposal["key"],video=str(dest.relative_to(p)),subtitle=str(srt.relative_to(p)),videoHash=e.digest(dest),subtitleHash=e.digest(srt),seconds=metrics["totalSeconds"],technicalOnly=True,audioAudit=audio_audit,**checked))
        e.progress(p,s,j,"Arculati integrációs próba kész",total,total)
        return f"Arculati TESZT: {metrics['frames']} képkocka, {metrics['totalSeconds']} mp. Képi/hangellenőrzés és feliratkorrektúra szükséges."
    from branded_master_trial import ALPHA_PROFILE
    from audio_qc import PROFILE
    e.task(p,s,"brand-review" if review else "brand-trial",{"audioQCProfile":PROFILE,"alphaProfile":ALPHA_PROFILE if review else None,"revision":revision,"proposalKey":proposal["key"] if proposal else None,"plan":props,"source":a["technicalPreview"]["sha256"],"renderKey":key,"music":music_hash,"subtitle":a["draftSubtitle"]["sha256"]},render)
