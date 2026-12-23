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
    if min(len(a),len(b))<RATE*6:return {"points":[],"verified":False,"reason":"Túl rövid hang"}
    corr=correlate(a,b,mode="full",method="fft")
    lag=int(np.argmax(np.abs(corr)))-len(b)+1
    lo=max(0,-lag);hi=min(len(b),len(a)-lag)
    if hi-lo<RATE*6:return {"points":[],"verified":False,"reason":"Kevés közös hang"}
    n=min(RATE*5,(hi-lo)//3)
    points=[]
    for start in [lo,(hi+lo-n)//2,hi-n]:
        y=b[start:start+n];pos=max(0,start+lag-RATE)
        x=a[pos:min(len(a),start+lag+n+RATE)]
        if len(x)<n:return {"points":[],"verified":False,"reason":"Nem elegendő átfedés"}
        c=correlate(x,y,mode="valid",method="fft")
        power=np.cumsum(np.r_[0.,x.astype(float)**2])
        coeff=np.abs(c)/np.sqrt(np.maximum(1e-12,(power[n:]-power[:-n])*float(y@y)))
        i=int(coeff.argmax());points.append([start/RATE,(pos+i-start)/RATE,float(coeff[i])])
    x,y,v=np.array(points).T
    slope,offset=np.polyfit(x,y,1)
    residual=float(np.max(np.abs(y-(slope*x+offset))))
    return dict(points=points,offsetSeconds=float(offset),drift=float(slope),maxResidualSeconds=residual,
                strongCorrelation=bool(min(v)>.35 and residual<1/60),verified=False,
                reason="Hangbecslés; szájmozgás és három pont vizuális ellenőrzése szükséges.")
def levels(x):
    if len(x)<RATE//5:return {}
    n=RATE//20
    rms=10*np.log10(1e-12+np.mean(x[:len(x)//n*n].reshape(-1,n)**2,axis=1))
    return dict(rmsP10=float(np.percentile(rms,10)),rmsP90=float(np.percentile(rms,90)),peak=float(20*np.log10(max(1e-10,np.max(np.abs(x))))),clippingFraction=float(np.mean(np.abs(x)>=.999)))
