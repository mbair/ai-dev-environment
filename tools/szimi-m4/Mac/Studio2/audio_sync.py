"""Conservative main-audio alignment; requires verified overlap and human A/B confirmation."""
import math
import engine as e

def transform(pair,picture_id,audio_id):
    """Returns picture = audio * ratio + offset. Pair's first stream is picture reference."""
    if not pair.get("strongCorrelation") or len(pair.get("points",[]))!=3:raise ValueError("A hárompontos hangegyezés nem elég biztos.")
    if any(len(x)!=3 or not all(math.isfinite(v) for v in x) or not .35<x[2]<=1 for x in pair["points"]) or not 0<=pair.get("maxResidualSeconds",1)<1/60:raise ValueError("Bizonytalan hangegyezés; hallgasd meg a kamerákat.")
    ratio=1+float(pair["drift"]);offset=float(pair["offsetSeconds"])
    if not math.isfinite(offset) or not math.isfinite(ratio) or not .995<=ratio<=1.005:raise ValueError("Túl nagy vagy hibás órasodródás.")
    if pair.get("first")==picture_id and pair.get("second")==audio_id:return ratio,offset
    if pair.get("second")==picture_id and pair.get("first")==audio_id:return 1/ratio,-offset/ratio
    raise ValueError("Nem azonos kamerapár.")

def overlap(picture_duration,audio_duration,ratio,offset):
    start=max(0,offset);end=min(picture_duration,audio_duration*ratio+offset)
    if not math.isfinite(start) or not math.isfinite(end) or end-start<6:raise ValueError("Kevés igazolt közös hang.")
    return math.ceil(start*1000),math.floor(end*1000)

def aligned_audio(source,dest,ratio,offset,bounds):
    """Aligned WAV starts at picture time 0: any pre-overlap is explicit silence, never used in edit spans."""
    start,end=bounds
    # atempo=r makes duration / r; target audio duration = original*ratio.
    lower=max(0,(start/1000-offset)/ratio);upper=(end/1000-offset)/ratio
    length=(end-start)/1000
    graph=f"atrim=start={lower:.9f}:end={upper:.9f},asetpts=PTS-STARTPTS,atempo={1/ratio:.10f},aresample=48000,apad=pad_dur=0.1,atrim=duration={length:.6f},adelay={start}:all=1"
    e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-n","-i",source,"-map","0:a:0","-af",graph,"-ar","48000","-ac","2","-c:a","pcm_s16le",dest],capture_output=True)
    data=e.probe(dest)
    if abs(float(data["format"]["duration"])-end/1000)>.02:raise ValueError("A szinkronhang hossza nem megfelelő.")
    return e.digest(dest)

def restrict(spans,bounds):
    lo,hi=bounds
    result=[[max(a,lo),min(b,hi)] for a,b in spans if max(a,lo)<min(b,hi)]
    if not result:raise ValueError("Nincs megtartható közös rész.")
    return result

def select_pair(p,s,picture_id,audio_id):
    """Only exact, checked analysis output for the selected camera pair is eligible."""
    import json
    a=s.get("analysis")
    if not a:raise ValueError("Előbb vizsgáld meg a kamerákat.")
    path=e.child(p,a["path"])
    expected=next((x["sha256"] for j in reversed(s["jobs"]) if j["kind"]=="analysis" and j["status"]=="succeeded" for x in j.get("outputs",[]) if x["path"]==a["path"]),None)
    if not expected or e.digest(path)!=expected:raise ValueError("Megváltozott szinkronvizsgálat.")
    report=json.loads(path.read_text())
    pair=next((x for x in report["sync"] if {x["first"],x["second"]}=={picture_id,audio_id}),None)
    if pair is None:raise ValueError("A kiválasztott kamerákra nincs mérés.")
    ratio,offset=transform(pair,picture_id,audio_id)
    assets={a["id"]:a for a in s["assets"] if a["role"]=="video" and a.get("verified")}
    if picture_id not in assets or audio_id not in assets:raise ValueError("Nem ellenőrzött forrás.")
    picture,audio=assets[picture_id],assets[audio_id]
    for a in (picture,audio):
        if e.digest(e.child(p,a["path"]))!=a["sha256"]:raise ValueError("Az egyik kamera forrása megváltozott.")
    bounds=overlap(picture["duration"],audio["duration"],ratio,offset)
    return audio,ratio,offset,bounds

def validate_aligned(p,s,plan):
    info=plan.get("alignedAudio")
    if not info:return None
    asset=next((a for a in s["assets"] if a["id"]==info["asset"]),None)
    if not asset or e.digest(e.child(p,asset["path"]))!=asset["sha256"]:raise ValueError("Megváltozott főhangforrás.")
    path=e.child(p,info["path"])
    if e.digest(path)!=info["sha256"]:raise ValueError("Megváltozott szinkronhang.")
    return path
