"""Conservative, local still-image evidence at synchronized times.
No face inference or camera selection based on resolution alone.
"""
import math
import subprocess
import numpy as np
from audio_sync import transform, overlap

WIDTH, HEIGHT = 320, 180

def metrics(frame):
    x=np.asarray(frame,dtype=np.float64)
    if x.shape!=(HEIGHT,WIDTH):raise ValueError("Érvénytelen képminta")
    lap=4*x[1:-1,1:-1]-x[:-2,1:-1]-x[2:,1:-1]-x[1:-1,:-2]-x[1:-1,2:]
    return dict(detail=float(np.mean(np.abs(lap))),dark=float(np.mean(x<=12)),bright=float(np.mean(x>=243)),mean=float(np.mean(x)))

def sample(binary, source, seconds):
    raw=subprocess.check_output([str(binary),"-nostdin","-v","error","-ss",f"{seconds:.6f}","-i",str(source),"-map","0:v:0","-frames:v","1","-vf",f"scale={WIDTH}:{HEIGHT},format=gray","-f","rawvideo","-"],timeout=30)
    if len(raw)!=WIDTH*HEIGHT:raise ValueError("Hiányos képminta")
    return metrics(np.frombuffer(raw,np.uint8).reshape((HEIGHT,WIDTH)))

def preference(a,b):
    # Different composition, focus, noise and texture can all influence detail.
    # Only flag clear exposure differences; never auto-cut based on this evidence.
    a_clip=a["dark"]+a["bright"];b_clip=b["dark"]+b["bright"]
    if a_clip>=.18 and b_clip<=.07 and b["detail"]>=a["detail"]*.7:return "second"
    if b_clip>=.18 and a_clip<=.07 and a["detail"]>=b["detail"]*.7:return "first"
    return "inconclusive"

def compare(binary, first, second, path1, path2, pair):
    try:
        ratio,offset=transform(pair,first["id"],second["id"])
        lo,hi=overlap(first["duration"],second["duration"],ratio,offset)
    except ValueError:return None
    samples=[]
    for f in (.15,.5,.85):
        t=(lo+(hi-lo)*f)/1000
        alt=(t-offset)/ratio
        if not math.isfinite(alt) or alt<0:raise ValueError("Hibás közös időpont")
        a=sample(binary,path1,t);b=sample(binary,path2,alt)
        samples.append(dict(referenceSeconds=t,alternateSeconds=alt,first=a,second=b,preference=preference(a,b)))
    votes=[x["preference"] for x in samples]
    hint=first["id"] if votes.count("first")>=2 and "second" not in votes else second["id"] if votes.count("second")>=2 and "first" not in votes else None
    return dict(first=first["id"],second=second["id"],samples=samples,suggestedPicture=hint,requiresReview=True)
