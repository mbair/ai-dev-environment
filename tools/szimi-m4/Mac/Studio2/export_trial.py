"""Resumable technical 4K export. Not a publication master (no complete arculat).
Cache identity includes original content, precise source intervals, profile and engine.
"""
from pathlib import Path
import math, time, uuid, shutil, subprocess
import engine as e

PROFILE={"schema":2,"width":3840,"height":2160,"fps":60,"video":"hevc_videotoolbox","bitrate":"45M","softwareFallback":False,"color":"bt709","audio":"aac-48000-stereo"}
CHUNK=5000

def current_export(record):
    """Previous exports are historical files, never proof of current cut precision."""
    return type(record.get("exportSchema")) is int and record["exportSchema"]==PROFILE["schema"]

def chunks(spans):
    """Integer milliseconds -> exact frame boundaries on final 60 fps timeline."""
    result=[]; elapsed=0
    for a,b in spans:
        if type(a) is not int or type(b) is not int or a<0 or b<=a:raise ValueError("Érvénytelen vágási tartomány")
        while a<b:
            end=min(b,a+CHUNK)
            frames=round((elapsed+end-a)*60/1000)-round(elapsed*60/1000)
            if frames>0:result.append((a,end,frames))
            elapsed+=end-a;a=end
    return result

def frame_info(path,frames):
    info=e.probe(path);v=next(x for x in info["streams"] if x["codec_type"]=="video")
    if (v["width"],v["height"],v["avg_frame_rate"],v["codec_name"],v["codec_tag_string"],int(v.get("nb_frames",0)))!=(3840,2160,"60/1","hevc","hvc1",frames):
        raise ValueError("A renderelt szakasz formátuma vagy képkockaszáma hibás.")
    return info

def packet_grid(path,frames,strict=True):
    """Require a simple no-reorder HEVC track before packet-based timestamp repair."""
    import json
    packets=json.loads(e.command([e.BIN/"ffprobe","-v","error","-select_streams","v:0","-show_packets","-show_entries","packet=pts,dts,duration","-of","json",path],capture_output=True).stdout)["packets"]
    if len(packets)!=frames or any(int(x["pts"])!=int(x["dts"]) for x in packets):raise ValueError("A képszakasz átrendezett vagy hiányos képkockákat tartalmaz.")
    # Encoder's validated constant step, no frame duplication or dropping.
    step=int(packets[0]["duration"])
    start=int(packets[0]["pts"]);last=int(packets[-1]["duration"])
    if step<=0 or any(int(x["pts"])!=start+i*step for i,x in enumerate(packets)) or any(int(x["duration"])!=step for x in packets[:-1]):
        raise ValueError("A képszakasz időbélyege nem szabályos.")
    if strict and (start!=0 or last!=step):raise ValueError("A kész videó nem pontos képkockahatáron végződik.")
    if not strict and not (0<=start<step and 0<last<=step and (last==step or start+last==step)):
        raise ValueError("A képszakasz határidőzítése nem állítható helyre.")
    return step

def cached(folder,key,frames):
    import json
    manifest=folder/"manifest.json"
    try:
        if folder.is_symlink() or manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>16384:return None
        m=json.loads(manifest.read_text())
        if not isinstance(m,dict) or m["key"]!=key or type(m["frames"]) is not int or m["frames"]!=frames:return None
        name=m["file"]
        if not isinstance(name,str) or not name.endswith(".mp4") or Path(name).name!=name:return None
        file=folder/name
        if file.parent!=folder or file.is_symlink() or not file.is_file() or e.digest(file)!=m["sha256"]:return None
        frame_info(file,frames)
        packet_grid(file,frames,strict=False)
        return file
    except (OSError,ValueError,KeyError,StopIteration,TypeError,RecursionError,OverflowError,subprocess.CalledProcessError):return None

def render_chunk(p,source,source_hash,a,b,n,ratio=1.,offset=0.,*,check_inputs=None):
    from picture_timeline import mapped_seconds,video_filter
    vf=video_filter(3840,2160,60,ratio,b-a)
    key=e.fingerprint({"source":source_hash,"range":[a,b],"frames":n,"profile":PROFILE,"guarded":check_inputs is not None,
                       "ratio":ratio,"offset":offset,"filter":vf})
    folder=e.child(p,"work/cache4k/"+key);folder.mkdir(parents=True,exist_ok=True)
    found=cached(folder,key,n)
    if found:return found,True
    file=folder/("part-"+uuid.uuid4().hex+".mp4")
    e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-ss",f"{mapped_seconds(a,ratio,offset):.9f}","-i",source,"-map","0:v:0","-an","-vf",
       vf,
       "-frames:v",str(n),"-c:v","hevc_videotoolbox","-allow_sw","0","-b:v","45M","-bf","0","-tag:v","hvc1","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-movflags","+faststart",file],capture_output=True)
    frame_info(file,n)
    packet_grid(file,n,strict=False)
    e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",file,"-f","null","-"],capture_output=True)
    if check_inputs is not None:check_inputs()
    e.atomic(folder/"manifest.json",{"key":key,"frames":n,"file":file.name,"sha256":e.digest(file)})
    return file,False

def watch_inputs(p,s,r,approved):
    """Snapshot before SHA validation. Recheck cheaply around each encode so
    changing an input cannot populate the cache under the previous SHA."""
    plan=r["plan"]
    ids={plan["asset"],*(x["asset"] for x in plan.get("pictureSwitches",[]))}
    paths=set()
    if plan.get("alignedAudio"):
        ids.add(plan["alignedAudio"]["asset"])
        paths.add(plan["alignedAudio"]["path"])
    paths.update(a["path"] for a in s["assets"] if a["id"] in ids)
    kinds={"draftSubtitle","technicalPreview"} if approved else {"draftSubtitle"}
    paths.update(x["path"] for x in r["artifacts"] if x["kind"] in kinds and x.get("verified"))
    def stamp(name):
        x=e.child(p,name).stat()
        return x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns
    initial={name:stamp(name) for name in paths}
    def check():
        if any(stamp(name)!=identity for name,identity in initial.items()):
            raise ValueError("A forrás vagy a jóváhagyott fájl megváltozott a 4K-próba közben. Ellenőrizd a kiválasztott változatot.")
    return check

def check_resume(s,job_id,kind,request):
    job=s["jobs"][-1] if s["jobs"] else {}
    if not (job.get("id")==job_id and job.get("projectID")==s["id"]
            and job.get("kind")==kind and job.get("status") in ("failed","interrupted")
            and job.get("exportRevision")==request["revision"]
            and job.get("exportFingerprint")==e.fingerprint(request)):
        raise ValueError("A korábbi export már nem folytatható. Ellenőrizd a kiválasztott változatot és indíts új próbát.")

def render(p,s,revision,approved=False,resume_job=None):
    from trial_approval import require
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A változat már nem aktív")
    plan=r["plan"];duration=sum(b-a for a,b in plan["spans"])
    if not 1000<=duration<=90000:raise ValueError("Ez kizárólag 1–90 másodperces fejlesztői próba. Teljes epizódexport tiltva.")
    check_inputs=watch_inputs(p,s,r,approved)
    approval=require(p,s,revision,PROFILE) if approved else None
    asset=e.selected_source(s,plan["asset"],require_audio=not plan.get("alignedAudio"))
    source=e.child(p,asset["path"])
    if e.digest(source)!=asset["sha256"]:raise ValueError("A forrás megváltozott.")
    video=next(x for x in asset["media"] if x["codec_type"]=="video")
    if video.get("color_transfer") in {"smpte2084","arib-std-b67"}:raise ValueError("HDR képhez ellenőrzött színkonverzió szükséges.")
    # Do not silently label non-BT.709 footage as BT.709.
    if any(video.get(k) not in (None,"unknown","bt709") for k in ("color_space","color_transfer","color_primaries")):raise ValueError("A forrás színterét előbb ellenőrizni kell.")
    if shutil.disk_usage(p).free < max(2_000_000_000,round(duration/1000*45_000_000/8*3)):raise ValueError("Kevés szabad hely.")
    sub=next((x for x in r["artifacts"] if x["kind"]=="draftSubtitle" and x.get("verified") is True),None)
    if not sub or e.digest(e.child(p,sub["path"]))!=sub["sha256"]:raise ValueError("Hiányzó vagy megváltozott felirat.")
    from review_brand import cues
    rows=cues(e.child(p,sub["path"]).read_text(encoding="utf-8-sig"))
    if not rows or rows[-1][1]>duration or any(not text.strip() for _,_,text in rows):
        raise ValueError("A magyar felirat üres vagy túlnyúlik a vágott idővonalon.")
    from audio_sync import validate_aligned
    alternate=validate_aligned(p,s,plan)
    from picture_timeline import validate,frame_chunks
    cameras=validate(p,s,plan)
    for camera in cameras.values():
        v=next(x for x in camera["media"] if x["codec_type"]=="video")
        if any(v.get(k) not in (None,"unknown","bt709") for k in ("color_space","color_transfer","color_primaries")):raise ValueError("Az alternatív kamera színterét előbb ellenőrizni kell.")
    cameras[asset["id"]]=asset
    request={"approval":approval,"revision":revision,"plan":plan,"source":asset["sha256"],"subtitle":sub["sha256"],"profile":PROFILE}
    kind="approved-export-trial" if approved else "export-trial"
    if resume_job is not None:check_resume(s,resume_job,kind,request)
    def run(j):
        folder=e.child(p,"work/export-trial-"+j["id"]);folder.mkdir()
        all_chunks=list(frame_chunks(plan,60));parts=[];hits=0;begin=time.monotonic()
        for i,(a,b,n,ident,ratio,offset) in enumerate(all_chunks):
            e.progress(p,s,j,f"4K próba: szakasz {i+1}/{len(all_chunks)}",i,len(all_chunks)+2)
            cam=cameras[ident]
            check_inputs()
            path,hit=render_chunk(p,e.child(p,cam["path"]),cam["sha256"],a,b,n,ratio,offset,check_inputs=check_inputs);hits+=hit;parts.append(path)
        # Hard links to validated parts: no absolute concat paths or user input in filter strings.
        import os
        for i,f in enumerate(parts):os.link(f,folder/f"part-{i:04d}.mp4")
        playlist=folder/"concat.txt";playlist.write_text("".join(f"file 'part-{i:04d}.mp4'\n" for i in range(len(parts))))
        e.progress(p,s,j,"Hang összeállítása és normalizálása",len(parts),len(parts)+2)
        # Audio assembled from original segments, one normalization pass and one AAC encode.
        from picture_timeline import audio_graph
        n=sum(c[2] for c in all_chunks)
        graph=audio_graph(plan["spans"],n)
        out=folder/"4K60-technical-only.mp4"
        e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-f","concat","-safe","1","-i",playlist,"-i",alternate or source,"-filter_complex",graph,"-map","0:v:0","-map","[a]","-c:v","copy","-bsf:v","setts=pts=N*256:dts=N*256:duration=256:time_base=1/15360","-video_track_timescale","15360","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",out],capture_output=True)
        e.progress(p,s,j,"A teljes próba dekódolása",len(parts)+1,len(parts)+2)
        info=frame_info(out,n);packet_grid(out,n);v=next(x for x in info["streams"] if x["codec_type"]=="video");a=next(x for x in info["streams"] if x["codec_type"]=="audio")
        video_seconds,audio_seconds=float(v["duration"]),float(a["duration"])
        if not all(math.isfinite(x) and x>0 for x in (video_seconds,audio_seconds)):
            raise ValueError("A 4K-próba kép- vagy hanghossza érvénytelen.")
        diff=abs(video_seconds-audio_seconds)
        if diff>0.05:raise ValueError(f"A hang és kép eltérése {diff:.3f} mp")
        e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",out,"-f","null","-"],capture_output=True)
        target=folder/"4K60-technical-only.hu.srt";shutil.copyfile(e.child(p,sub["path"]),target)
        video_hash,subtitle_hash=e.digest(out),e.digest(target)
        check_inputs()
        if subtitle_hash!=sub["sha256"]:raise ValueError("Az átmásolt magyar felirat eltér az ellenőrzöttől.")
        sec=max(.001,round(time.monotonic()-begin,3))
        measure={"technicalOnly":True,"revision":revision,"approval":approval,"seconds":sec,"frames":n,"cachedSections":hits,"sections":len(parts),"avDifference":diff,"fps":round(n/sec,2),"profile":PROFILE,"bytes":out.stat().st_size,"subtitleCount":len(rows)}
        e.atomic(folder/"measure.json",measure)
        j["outputs"]=[{"path":str(f.relative_to(p)),"sha256":value} for f,value in
                      ((out,video_hash),(target,subtitle_hash),(folder/"measure.json",e.digest(folder/"measure.json")))]
        if approval:
            s.setdefault("trialExports",[]).append(dict(revision=revision,exportSchema=PROFILE["schema"],approval=approval,video=str(out.relative_to(p)),subtitle=str(target.relative_to(p)),videoHash=video_hash,subtitleHash=subtitle_hash,seconds=sec,technicalOnly=True))
        e.progress(p,s,j,"4K technikai próba ellenőrizve",len(parts)+2,len(parts)+2)
        return f"4K technikai próba: {sec} mp, {n} képkocka, {hits}/{len(parts)} gyorsítótárazott szakasz. Nem publikálható."
    # Explicit repeat is useful for cache recovery tests. Each output gets a unique directory.
    e.task(p,s,kind,dict(request=request,invocation=uuid.uuid4().hex),run)
