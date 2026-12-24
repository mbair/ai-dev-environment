"""Advisory camera clip groups. Metadata is never proof of shared clock or continuity."""
from datetime import datetime, timezone
from pathlib import Path
import math,re

def capture_date(tags):
    # Explicit time zone only. Never copy GPS or other unrelated QuickTime fields.
    for key in ("com.apple.quicktime.creationdate","creation_time"):
        raw=tags.get(key)
        if not isinstance(raw,str):continue
        try:
            t=datetime.fromisoformat(raw.replace("Z","+00:00"))
            if t.tzinfo is not None:return t.astimezone(timezone.utc).isoformat()
        except ValueError:pass
    return None

def signature(streams):
    v=next((x for x in streams if x.get("codec_type")=="video"),{})
    a=next((x for x in streams if x.get("codec_type")=="audio"),{})
    if not all(v.get(k) for k in ("codec_name","width","height","r_frame_rate")):return None
    return tuple(v.get(k) for k in ("codec_name","width","height","r_frame_rate","pix_fmt"))+tuple(a.get(k) for k in ("codec_name","sample_rate","channels"))

def part(asset):
    if asset.get("role")!="video" or not asset.get("verified"):return None
    name=Path(asset.get("name","")); match=re.fullmatch(r"([^0-9]*)([0-9]{3,})",name.stem)
    try:
        t=datetime.fromisoformat(asset["captureDate"])
        n=float(asset["duration"]);fmt=signature(asset["media"])
        if not match or t.tzinfo is None or not fmt or not math.isfinite(n) or n<=0:return None
    except (ValueError,TypeError,KeyError):return None
    return ((match[1].casefold(),name.suffix.casefold(),len(match[2]),fmt,asset.get("device","Ismeretlen")),int(match[2]),t,n,asset)

def groups(assets):
    buckets={}
    for a in assets:
        p=part(a)
        if p:buckets.setdefault(p[0],[]).append(p)
    out=[]
    for bucket in buckets.values():
        bucket.sort(key=lambda x:(x[1],x[2],x[4]["id"]))
        # Ambiguous repeated sequence number (different cards or cameras) must not be joined.
        counts={}
        for p in bucket: counts[p[1]]=counts.get(p[1],0)+1
        run=[];gaps=[]
        def finish():
            if len(run)>1:
                out.append(dict(ids=[x[4]["id"] for x in run],names=[x[4]["name"] for x in run],durationSeconds=round(sum(x[3] for x in run),3),gapSeconds=gaps.copy(),requiresReview=True))
        for clip in bucket:
            if counts[clip[1]]!=1:
                finish();run=[];gaps=[];continue
            if run:
                prev=run[-1];delta=(clip[2]-prev[2]).total_seconds()-prev[3]
                if clip[1]!=prev[1]+1 or abs(delta)>2:
                    finish();run=[];gaps=[]
                else:gaps.append(round(delta,3))
            run.append(clip)
        finish()
    return sorted(out,key=lambda x:x["names"][0])

def coverage(assets,groups,pairs):
    """Report each detected clip's real audio overlap on a common reference.
    No joining, gap filling, or approval of audio or video continuity."""
    from audio_sync import transform,overlap
    by_id={a["id"]:a for a in assets if a.get("role")=="video" and a.get("verified")}
    reports=[]
    for group in groups:
        ids=group["ids"]
        if not all(i in by_id for i in ids):continue
        for ref in by_id.values():
            if ref["id"] in ids:continue
            intervals=[];missing=[]
            for ident in ids:
                pair=next((x for x in pairs if {x["first"],x["second"]}=={ref["id"],ident}),None)
                try:
                    if not pair:raise ValueError("No matching pair")
                    ratio,offset=transform(pair,ref["id"],ident)
                    start,end=overlap(ref["duration"],by_id[ident]["duration"],ratio,offset)
                    intervals.append(dict(asset=ident,startMs=start,endMs=end,residualMs=round(pair["maxResidualSeconds"]*1000,3)))
                except (ValueError,TypeError,KeyError):missing.append(ident)
            if not intervals:continue
            gaps=[b["startMs"]-a["endMs"] for a,b in zip(intervals,intervals[1:])]
            ordered=all(a["startMs"]<b["startMs"] and a["endMs"]<b["endMs"] for a,b in zip(intervals,intervals[1:]))
            reports.append(dict(reference=ref["id"],group=ids,intervals=intervals,missing=missing,
                                gapMilliseconds=gaps,ordered=ordered,requiresReview=True,
                                allStrong=not missing,withinOneFrame=not missing and ordered and all(abs(x)<=1000/60 for x in gaps)))
    return reports
