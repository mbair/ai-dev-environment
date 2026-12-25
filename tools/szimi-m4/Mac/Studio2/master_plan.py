"""Frame-exact 4K composition plan derived from an accepted branded review.
The non-graphic body is the original-source hardware export, never a 720p preview.
"""
from copy import deepcopy
import engine as e

def compile_plan(props,body_frames):
    if props.get("overhead"):raise ValueError("A felső nézethez külön ellenőrzött 4K próba kell.")
    body=props["bodyFrames"];hook=props["hookFrames"];intro=props["introFrames"];total=props["duration"];closing=props["closing"]
    teaser=props.get("teaser",False);start=props.get("hookStartFrame",0)
    if any(type(x) is not int for x in (body,hook,intro,total,closing,start)) or body!=body_frames or not 1<=hook<body or not 0<=start<start+hook<=body or intro!=300 or closing+360!=total or total>5400:
        raise ValueError("A 4K test és az arculati előzetes pontos képkockaszáma nem egyezik.")
    remainder=body if teaser else body-hook
    if hook+intro+remainder!=closing:raise ValueError("Hibás arculati idővonal.")
    base=[dict(source="body",start=start,end=start+hook),dict(source="intro",start=0,end=intro),dict(source="body",start=0 if teaser else hook,end=body),dict(source="closing",start=0,end=360)]
    if sum(x["end"]-x["start"] for x in base)!=total:raise ValueError("Hibás masterhossz.")
    events=[]
    def add(kind,at,length,local):
        if type(at) is not int or type(length) is not int or length<1 or not 0<=at<at+length<=total:raise ValueError("Hibás grafikai időzítés.")
        event_props=dict(duration=length,opening=None,closing=None,prices=[],ctas=[],overhead=[])
        event_props.update(local)
        events.append(dict(kind=kind,fromFrame=at,frames=length,props=event_props,key=e.fingerprint(event_props)))
    if props.get("opening"):
        op=deepcopy(props["opening"]);at=op["from"];op["from"]=0;add("opening",at,300,{"opening":op})
    for price in props["prices"]:
        local=deepcopy(price);at=local["from"];local["from"]=0;add("price",at,local["duration"],{"prices":[local]})
    for at in props["ctas"]:add("cta",at,360,{"ctas":[0]})
    add("closing",closing,360,{"closing":0})
    # Colliding overlays are rejected rather than relying on arbitrary compositing order.
    events.sort(key=lambda x:x["fromFrame"])
    if any(a["fromFrame"]+a["frames"]>b["fromFrame"] for a,b in zip(events,events[1:])):raise ValueError("Átfedő grafikai események.")
    return dict(schema=1,technicalOnly=True,frames=total,fps=60,width=3840,height=2160,base=base,events=events,uniqueClips=len(set(x["key"] for x in events)))

def filter_graph(plan,width=3840,height=2160,window=None):
    """Four base inputs, then sparse alpha clips, then the reviewed audio input."""
    if (width,height) not in ((3840,2160),(1280,720)):raise ValueError("Ismeretlen próbafelbontás.")
    start,stop=window or (0,plan["frames"])
    if not 0<=start<stop<=plan["frames"]:raise ValueError("Érvénytelen képszakasz.")
    cursor=0
    filters=[];labels=[]
    for i,part in enumerate(plan["base"]):
        a,b=part["start"],part["end"]
        base_start=cursor
        cursor+=b-a
        if cursor<=start or base_start>=stop:continue
        b=min(b,a+stop-base_start)
        a+=max(0,start-base_start)
        label=f"[b{i}]";labels.append(label)
        filters.append(f"[{i}:v]fps=60,scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop_duration=0.1,trim=start_frame={a}:end_frame={b},setpts=N/(60*TB),format=yuv420p{label}")
    filters.append("".join(labels)+f"concat=n={len(labels)}:v=1:a=0,settb=1/60,setpts=N[plain]")
    current="plain"
    for i,ev in enumerate(plan["events"]):
        at=ev["fromFrame"]-start
        end=at+ev["frames"]-1
        if end<0 or at>=stop-start:continue
        skip=max(0,-at)
        at=max(0,at)
        cut=f"trim=start_frame={skip}," if skip else ""
        label=f"ov{i}";out=f"c{i}"
        filters.append(f"[{4+i}:v]fps=60,{cut}scale={width}:{height}:flags=lanczos,format=yuva420p,settb=1/60,setpts=N+{at}[{label}]")
        filters.append(f"[{current}][{label}]overlay=eof_action=pass:repeatlast=0:enable='gte(t,({at}-0.5)/60)*lt(t,({end+0.5})/60)'[{out}]")
        current=out
    # The trial retains an unmistakable watermark, even though no footage is upscaled from 720p.
    label='4K PROBA' if width==3840 else '720P ELOZETES'
    filters.append(f"[{current}]drawtext=text='FEJLESZTOI {label} - NEM PUBLIKALHATO':fontfile=/System/Library/Fonts/Supplemental/Arial.ttf:fontsize={44 if width==3840 else 20}:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=12:x=28:y=28,format=yuv420p[final]")
    return ";".join(filters)
