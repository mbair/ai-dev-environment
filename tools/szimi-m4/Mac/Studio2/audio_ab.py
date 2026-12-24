"""Generate equal-loudness, corresponding 5-second A/B audio snippets."""
import math
import engine as e
import audio_sync as sync
import numpy as np

def measure(raw):
    if not len(raw):raise ValueError("Üres hang")
    # Raw full-band PCM; clipping evidence is not measured on high-pass correlation PCM.
    peak=float(np.max(np.abs(raw)))
    clip=float(np.mean(np.abs(raw)>=.999))
    rms=float(np.sqrt(np.mean(raw.astype(float)**2)))
    return dict(peakDB=round(20*math.log10(max(peak,1e-10)),2),rmsDB=round(20*math.log10(max(rms,1e-10)),2),clippedFraction=clip)

def raw(source,start,length):
    data=e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-ss",str(start),"-i",source,"-t",str(length),"-map","0:a:0","-ar","48000","-ac","1","-f","f32le","-"],capture_output=True).stdout
    return np.frombuffer(data,dtype=np.float32)

def sample(source,start,length,target):
    pcm=raw(source,start,length)
    stats=measure(pcm)
    e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-n","-ss",str(start),"-i",source,"-t",str(length),"-map","0:a:0","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-ar","48000","-ac","2","-c:a","pcm_s16le",target],capture_output=True)
    stats["sha256"]=e.digest(target)
    return stats

def prepare(p,s,picture_id,audio_id):
    audio,ratio,offset,bounds=sync.select_pair(p,s,picture_id,audio_id)
    picture=next(a for a in s["assets"] if a["id"]==picture_id)
    # Choose same time on both. Middle of overlap; if silent, user may request another excerpt.
    start=max(bounds[0]/1000,(bounds[0]+bounds[1])/2000-2.5)
    bstart=max(0,(start-offset)/ratio)
    def run(j):
        folder=e.child(p,"work/ab-"+j["id"]);folder.mkdir()
        a=folder/"picture.wav";b=folder/"alternate.wav"
        pstats=sample(e.child(p,picture["path"]),start,5,a)
        astats=sample(e.child(p,audio["path"]),bstart,5/ratio,b)
        report=dict(analysis=s["analysis"]["path"],picture=picture_id,audio=audio_id,pictureSeconds=start,audioSeconds=bstart,stats=[pstats,astats],paths=[str(a.relative_to(p)),str(b.relative_to(p))],ratio=ratio,offset=offset)
        e.atomic(folder/"ab.json",report)
        s["audioAB"]=report
        j["outputs"]=[{"path":str(f.relative_to(p)),"sha256":e.digest(f)} for f in (a,b,folder/"ab.json")]
        e.progress(p,s,j,"Azonos jelenet A/B hangmintái elkészültek",1,1)
        return "Hallgasd meg a két normalizált mintát. A mikrofon típusa a hangerőből nem állapítható meg."
    import uuid
    e.task(p,s,"audio-ab",{"picture":picture_id,"audio":audio_id,"analysis":s["analysis"]["path"],"request":uuid.uuid4().hex},run)
