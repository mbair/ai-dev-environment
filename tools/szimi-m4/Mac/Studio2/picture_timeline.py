"""Non-destructive picture switches on immutable reference milliseconds.
The audio timeline is never split or changed by a picture switch.
"""
import math
import json
import shutil
import uuid
import subprocess
import engine as e
from audio_sync import select_pair

def interval(spans,start,end):
    total=sum(b-a for a,b in spans)
    if type(start) is not int or type(end) is not int or not 0<=start<end<=total or end-start<500:
        raise ValueError("A kameraváltás legyen legalább fél másodperc a vágott idővonalon.")
    elapsed=0;result=[]
    for a,b in spans:
        lo=max(0,start-elapsed);hi=min(b-a,end-elapsed)
        if lo<hi:result.append([a+lo,a+hi])
        elapsed+=b-a
    return result

def make_switch(p,s,plan,camera,start,end):
    # Picture decisions are attached to source time. A montage can refer to
    # a chosen piece more than once, yet its switch must be stored only once.
    ranges=e.merged_ranges(interval(plan["spans"],start,end))
    old=plan.get("pictureSwitches",[])
    # Replace only the explicitly selected time. Preserve non-overlapping decisions.
    retained=[]
    for item in old:
        remaining=[item["range"]]
        for lo,hi in ranges:
            remaining=[r for a,b in remaining for r in ([[a,b]] if b<=lo or a>=hi else ([[a,lo]] if a<lo else [])+([[hi,b]] if hi<b else []))]
        retained.extend({**item,"range":r} for r in remaining)
    if camera!=plan["asset"]:
        alt,ratio,offset,bounds=select_pair(p,s,plan["asset"],camera)
        if any(a<bounds[0] or b>bounds[1] for a,b in ranges):raise ValueError("A kiválasztás kívül esik az igazolt közös felvételen.")
        retained.extend(dict(range=r,asset=camera,sha256=alt["sha256"],ratio=ratio,offset=offset,coverage=list(bounds)) for r in ranges)
    return {**plan,"pictureSwitches":sorted(retained,key=lambda x:x["range"])}

def retained_switches(plan,spans):
    """Prune picture decisions outside all retained source occurrences."""
    kept=e.merged_ranges(spans)
    return [{**item,"range":[max(lo,a),min(hi,b)]}
            for item in plan.get("pictureSwitches",[])
            for lo,hi in [item["range"]]
            for a,b in kept if max(lo,a)<min(hi,b)]

def validate(p,s,plan):
    # Reject an inconsistent edit before looking at either camera. Both are
    # indexed in reference time; repeated spans are legal, excluded ones never are.
    spans,excluded=plan.get("spans"),plan.get("excluded",[])
    for ranges in (spans,excluded):
        if not isinstance(ranges,(list,tuple)) or any(
                not isinstance(pair,(list,tuple)) or len(pair)!=2 or
                any(type(x) is not int for x in pair) or not 0<=pair[0]<pair[1]
                for pair in ranges):
            raise ValueError("Érvénytelen forrásidővonal.")
    if not spans:raise ValueError("Üres forrásidővonal.")
    removed=e.merged_ranges(excluded);cursor=0
    for start,end in e.merged_ranges(spans):
        while cursor<len(removed) and removed[cursor][1]<=start:cursor+=1
        if cursor<len(removed) and removed[cursor][0]<end:
            raise ValueError("A vágás kizárt képkockát tartalmaz. Ellenőrizd a kivágott szakaszokat.")
    entries=plan.get("pictureSwitches",[]);assets={}
    previous=-1
    for item in entries:
        a,b=item["range"];lo,hi=item["coverage"];ratio=item["ratio"];offset=item["offset"]
        if not (type(a) is int and type(b) is int and 0<=lo<=a<b<=hi and a>=previous and math.isfinite(offset) and .995<=ratio<=1.005):
            raise ValueError("Hibás kameraváltási idővonal.")
        previous=b
        ident=item["asset"]
        if ident==plan["asset"]:raise ValueError("Hibás alternatív kamera.")
        if ident not in assets:
            asset=e.selected_source(s,ident,require_audio=False)
            path=e.child(p,asset["path"])
            if e.digest(path)!=asset["sha256"]:raise ValueError("Megváltozott alternatív kamerafájl.")
            assets[ident]=asset
        asset=assets[ident]
        if asset["sha256"]!=item["sha256"] or (lo/1000-offset)/ratio < -1e-6 or (hi/1000-offset)/ratio > asset["duration"]+1e-6:
            raise ValueError("Hibás alternatív kamera időzítése.")
    return assets

def segments(plan):
    """Compile to (reference start, reference end, asset, ratio, offset)."""
    entries=plan.get("pictureSwitches",[])
    for a,b in plan["spans"]:
        pos=a
        for item in entries:
            lo,hi=item["range"];lo=max(a,lo);hi=min(b,hi)
            if lo>=hi:continue
            if pos<lo:yield pos,lo,plan["asset"],1.,0.
            yield lo,hi,item["asset"],item["ratio"],item["offset"]
            pos=hi
        if pos<b:yield pos,b,plan["asset"],1.,0.

def mapped_seconds(ref_ms,ratio,offset):
    return max(0.,(ref_ms/1000-offset)/ratio)

def frame_chunks(plan,fps,limit=5000):
    elapsed=0
    for a,b,asset,ratio,offset in segments(plan):
        while a<b:
            end=min(b,a+limit)
            # Avoid a sub-half-second isolated seek at the end of a continuous
            # source interval. A short tail can contain no decodable frame at
            # the requested demux timestamp even though the source is valid.
            if 0<b-end<min(500,limit):end=b
            frames=round((elapsed+end-a)*fps/1000)-round(elapsed*fps/1000)
            if frames>0:yield a,end,frames,asset,ratio,offset
            elapsed+=end-a;a=end

def video_filter(width,height,fps,ratio,duration_ms):
    if type(duration_ms) is not int or duration_ms<=0 or not .995<=ratio<=1.005:
        raise ValueError("Érvénytelen képszakasz.")
    # -ss keeps the first retained timestamp relative to the requested seek.
    # Enforce the half-open interval BEFORE rebasing PTS, otherwise the first
    # excluded frame can fill a rounding gap. Offset cancels in the duration.
    # Give scale/fps finite lookahead even for one retained frame. A duration
    # alone is unreliable when the upstream frame rate is unspecified. Both
    # clone pads operate after trim and -frames:v bounds the output exactly.
    return (f"settb=AVTB,trim=start=0:end={duration_ms/1000/ratio:.9f},"
            f"setpts={ratio:.12f}*(PTS-STARTPTS),tpad=stop_mode=clone:stop=3,"
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration=0.1,format=yuv420p")

def audio_graph(spans,frames=None):
    split="".join(f"[as{i}]" for i in range(len(spans)))
    if len(spans)>1:
        graph=f"[1:a:0]asplit={len(spans)}{split};"
        graph+=";".join(f"[as{i}]atrim=start={a/1000}:end={b/1000},asetpts=PTS-STARTPTS[a{i}]" for i,(a,b) in enumerate(spans))+";"
        graph+="".join(f"[a{i}]" for i in range(len(spans)))+f"concat=n={len(spans)}:v=0:a=1,"
    else:
        a,b=spans[0];graph=f"[1:a:0]atrim=start={a/1000}:end={b/1000},asetpts=PTS-STARTPTS,"
    if frames is None:frames=round(sum(b-a for a,b in spans)*60/1000)
    if type(frames) is not int or frames<=0:raise ValueError("Érvénytelen hang idővonal.")
    # Dynamic loudnorm can emit excess tail samples. Bound the existing audio,
    # never pad missing source audio, and keep samples on a uniform clock.
    # FFmpeg 7.1 loudnorm can emit NaNs on silent clips shorter than its
    # three-second window. Keep source gain on these short technical cuts.
    # Test the actual retained time too: 2999 ms rounds to 180 frames.
    normalize = "loudnorm=I=-16:TP=-1.5:LRA=11," if frames >= 180 and sum(b-a for a,b in spans) >= 3000 else ""
    return graph+normalize+f"aresample=48000,atrim=end_sample={frames*800},asetpts=N/SR/TB[a]"

def preview_chunk_info(path,n):
    from export_trial import packet_grid
    info=e.probe(path);streams=info["streams"]
    v=next((x for x in streams if x["codec_type"]=="video"),None)
    if v is None or any(x["codec_type"]=="audio" for x in streams):
        raise ValueError("A képszakasz videósávja hiányzik vagy nem önálló.")
    if (v["width"],v["height"],v["codec_name"],v["r_frame_rate"],int(v.get("nb_frames",0)))!=(1280,720,"h264","60/1",n):
        raise ValueError("Hibás 720p60 képszakasz.")
    packet_grid(path,n,strict=False)
    return info

def cached_preview(p,folder,key,n):
    try:
        manifest=e.child(p,folder.relative_to(p)/"manifest.json")
        m=json.loads(manifest.read_text())
        if m["key"]!=key or m["frames"]!=n:return None
        name=m["file"]
        if not isinstance(name,str) or not name.startswith("part-") or "/" in name:return None
        path=e.child(p,folder.relative_to(p)/name)
        if e.digest(path)!=m["sha256"]:return None
        preview_chunk_info(path,n)
        return path
    except (OSError,ValueError,TypeError,KeyError,StopIteration,subprocess.CalledProcessError):return None

def render_preview_chunk(p,source,source_hash,a,b,n,ratio,offset,ffmpeg_hash):
    vf=video_filter(1280,720,60,ratio,b-a)
    key=e.fingerprint(dict(schema=1,source=source_hash,interval=[a,b],frames=n,ratio=ratio,offset=offset,
        ffmpeg=ffmpeg_hash,filter=vf,codec="h264_videotoolbox",softwareFallback=False,bitrate="5M",bf=0))
    folder=e.child(p,"work/cache720/"+key);folder.mkdir(parents=True,exist_ok=True)
    found=cached_preview(p,folder,key,n)
    if found:return found,True
    path=folder/("part-"+uuid.uuid4().hex+".mp4")
    try:
        e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-ss",f"{mapped_seconds(a,ratio,offset):.9f}","-i",source,"-map","0:v:0","-an","-vf",vf,"-frames:v",str(n),"-c:v","h264_videotoolbox","-allow_sw","0","-b:v","5M","-bf","0","-movflags","+faststart",path],capture_output=True)
    except subprocess.CalledProcessError as exc:
        error=(exc.stderr or b"").decode(errors="replace")
        if "cannot create compression session" in error:raise RuntimeError("A VideoToolbox hardveres kódoló most nem elérhető. A korábbi változat sértetlen; próbáld újra a natív alkalmazásból.") from exc
        raise RuntimeError("A kameraváltási képszakasz nem renderelhető; a korábbi változat megmaradt.") from exc
    preview_chunk_info(path,n)
    e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",path,"-f","null","-"],capture_output=True)
    e.atomic(folder/"manifest.json",dict(key=key,frames=n,file=path.name,sha256=e.digest(path)))
    return path,False

def preview(p,s,plan,out,audio_source=None,prior_audio=None,report=None):
    """Hardware-only 720p preview, independently validated reusable picture chunks."""
    assets=validate(p,s,plan)
    reference=e.selected_source(s,plan["asset"],require_audio=audio_source is None)
    if e.digest(e.child(p,reference["path"]))!=reference["sha256"]:raise ValueError("A fő kamera megváltozott.")
    assets[reference["id"]]=reference
    chunks=list(frame_chunks(plan,60));parts=[];hits=0
    ffmpeg_hash=e.digest(e.BIN/"ffmpeg")
    for i,(a,b,n,ident,ratio,offset) in enumerate(chunks):
        path=out.parent/f"camera-{i:04d}.mp4"
        asset=assets[ident]
        source=e.child(p,asset["path"])
        cached,hit=render_preview_chunk(p,source,asset["sha256"],a,b,n,ratio,offset,ffmpeg_hash)
        # Keep each revision independent from the cache; never overwrite a file.
        with cached.open("rb") as src,path.open("xb") as dst:shutil.copyfileobj(src,dst)
        if e.digest(path)!=e.digest(cached):raise ValueError("A képszakasz másolási ellenőrzése sikertelen.")
        parts.append(path);hits+=hit
        if report is not None:report(i+1,len(chunks),hits)
    e.atomic(out.parent/"preview-cache.json",dict(sections=len(chunks),cachedSections=hits))
    playlist=out.parent/"camera-concat.txt";playlist.write_text("".join(f"file '{x.name}'\n" for x in parts))
    # Pure picture switches retain the actual reviewed AAC stream byte-for-byte.
    if prior_audio is not None:
        audio_input=prior_audio;audio_args=["-map","1:a:0","-c:a","copy"]
    else:
        audio_input=audio_source or e.child(p,reference["path"])
        audio_args=["-filter_complex",audio_graph(plan["spans"],sum(x[2] for x in chunks)),"-map","[a]","-c:a","aac","-b:a","192k","-ar","48000","-ac","2"]
    e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-f","concat","-safe","1","-i",playlist,"-i",audio_input,"-map","0:v:0","-c:v","copy","-bsf:v","setts=pts=N*256:dts=N*256:duration=256:time_base=1/15360","-video_track_timescale","15360",*audio_args,"-movflags","+faststart",out],capture_output=True)
    info=e.probe(out);v=next(x for x in info["streams"] if x["codec_type"]=="video");a=next(x for x in info["streams"] if x["codec_type"]=="audio")
    if int(v.get("nb_frames",0))!=sum(x[2] for x in chunks) or abs(float(v["duration"])-float(a["duration"]))>.05:raise ValueError(f"A kép/hang időzítés eltér: {v.get('duration')} / {a.get('duration')} mp.")
    from export_trial import packet_grid
    if v["avg_frame_rate"]!="60/1":raise ValueError("A technikai előzetes nem pontos 60 fps.")
    packet_grid(out,sum(x[2] for x in chunks))
    e.command([e.BIN/"ffmpeg","-v","error","-xerror","-i",out,"-f","null","-"],capture_output=True)
    if prior_audio is not None:
        def audio_hash(file):
            return e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-i",file,"-map","0:a:0","-c","copy","-f","hash","-hash","sha256","-"],capture_output=True).stdout
        if audio_hash(prior_audio)!=audio_hash(out):raise ValueError("A képi váltás megváltoztatta a hangsávot.")
    return info
