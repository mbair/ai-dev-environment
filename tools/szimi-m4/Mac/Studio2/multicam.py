"""Offline audio correlation and quality evidence. Never infers a microphone model."""
from pathlib import Path
import numpy as np
from scipy.signal import correlate
import subprocess as sp
RATE=4000
def sound(bin,source):
    raw=sp.check_output([str(bin),"-nostdin","-v","error","-i",str(source),"-map","0:a:0","-ar",str(RATE),"-ac","1","-af","highpass=f=180","-f","f32le","-"])
    return np.frombuffer(raw,np.float32)
def align(a,b):
    def reject(reason,points=None,**extra):
        return dict(points=points or [],verified=False,strongCorrelation=False,reason=reason,**extra)
    a=np.asarray(a,dtype=np.float32);b=np.asarray(b,dtype=np.float32)
    if min(len(a),len(b))<RATE*6:return reject("Túl rövid hang")
    if not np.isfinite(a).all() or not np.isfinite(b).all():return reject("Hibás hangminta")
    corr=correlate(a,b,mode="full",method="fft")
    lag=int(np.argmax(np.abs(corr)))-len(b)+1
    lo=max(0,-lag);hi=min(len(b),len(a)-lag)
    if hi-lo<RATE*6:return reject("Kevés közös hang")
    # Independent candidate windows in three separated sectors. Do not select
    # a weak anchor or silently discard contradictory strong evidence.
    edges=np.linspace(lo,hi,4,dtype=int)
    sectors=[]
    for left,right in zip(edges,edges[1:]):
        n=min(RATE*4,right-left)
        support=[]
        for start in sorted(set(np.linspace(left,right-n,5,dtype=int))):
            y=b[start:start+n];pos=max(0,start+lag-RATE)
            x=a[pos:min(len(a),start+lag+n+RATE)]
            energy=float(y.astype(float)@y.astype(float))
            if len(x)<n or energy/n<1e-10:continue
            c=correlate(x,y,mode="valid",method="fft")
            power=np.cumsum(np.r_[0.,x.astype(float)**2])
            denom=(power[n:]-power[:-n])*energy
            coeff=np.divide(np.abs(c),np.sqrt(np.maximum(1e-12,denom)),out=np.zeros_like(c),where=denom>1e-12)
            i=int(coeff.argmax());v=float(coeff[i])
            if not np.isfinite(v) or v<=.35:continue
            # Periodic sounds (music, hum) can yield many equivalent offsets.
            guard=RATE//20
            competitor=max(float(np.max(coeff[:max(0,i-guard)],initial=0)),
                           float(np.max(coeff[min(len(coeff),i+guard+1):],initial=0)))
            if v<1.4*competitor:continue
            support.append([start/RATE,(pos+i-start)/RATE,min(v,1.)])
        sectors.append(support)
    counts=[len(x) for x in sectors]
    all_points=[x for group in sectors for x in group]
    points=[max(group,key=lambda x:x[2]) for group in sectors if group]
    evidence=dict(supportCount=len(all_points),sectorCounts=counts)
    if not all(counts):return reject("Nem minden időszakban található egyértelmű erős hangegyezés.",points,**evidence)
    x,y,v=np.array(all_points).T
    slope,offset=np.polyfit(x,y,1)
    residual=float(np.max(np.abs(y-(slope*x+offset))))
    valid=bool(np.isfinite([offset,slope,residual]).all() and abs(slope)<=.005 and residual<1/60)
    return dict(points=points,offsetSeconds=float(offset),drift=float(slope),maxResidualSeconds=residual,
                strongCorrelation=valid,verified=False,**evidence,
                reason="Hangbecslés; szájmozgás és három pont vizuális ellenőrzése szükséges." if valid else "Ellentmondó hangegyezések vagy túl nagy órasodródás.")
def levels(x):
    if len(x)<RATE//5:return {}
    n=RATE//20
    rms=10*np.log10(1e-12+np.mean(x[:len(x)//n*n].reshape(-1,n)**2,axis=1))
    return dict(rmsP10=float(np.percentile(rms,10)),rmsP90=float(np.percentile(rms,90)),peak=float(20*np.log10(max(1e-10,np.max(np.abs(x))))),clippingFraction=float(np.mean(np.abs(x)>=.999)))
