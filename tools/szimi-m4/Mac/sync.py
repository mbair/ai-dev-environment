import numpy as np,subprocess as sp,sys,json
from scipy.signal import correlate,find_peaks
from sources import inventory,ep,work
import tempfile
def sound(p):
 raw=sp.check_output(['ffmpeg','-nostdin','-v','fatal','-i',p,'-vn','-ar','4000','-ac','1','-af','highpass=f=180','-f','f32le','-'])
 a=np.frombuffer(raw,np.float32)
 return a
def match(a,b):
 rate=4000
 if min(len(a),len(b))<4*rate:return []
 corr=correlate(a,b,mode='full',method='fft')
 lag=int(np.argmax(abs(corr)))-len(b)+1
 lo=max(0,-lag);hi=min(len(b),len(a)-lag)
 if hi-lo<rate*4:return []
 n=min(rate*6,(hi-lo)//3)
 points=[]
 for start in [lo,(hi+lo-n)//2,hi-n]:
  pos=max(0,start+lag-rate)
  y=b[start:start+n]; x=a[pos:start+lag+n+rate]
  c=correlate(x,y,mode='valid',method='fft')
  power=np.cumsum(np.r_[0.,x.astype(float)**2])
  v=abs(c)/np.sqrt(np.maximum(1e-12,(power[n:]-power[:-n])*float(y@y)))
  i=int(v.argmax()); points.append([round(start/rate,4),round((pos+i-start)/rate,5),round(float(v[i]),3)])
 return points
if __name__=='__main__':
 rows=inventory()
 def files(role):return [ep/r['file'] for r in rows if r['role'].startswith(role) and any(t['codec_type']=='audio' for t in r['streams'])]
 A=files('iPhone');B=files('Olympus')
 if not A or not B:sys.exit('Szinkronhoz két hangos frontkamerás forrás kell.')
 report=[]
 for a in A:
  x=sound(a)
  for b in B:
   marks=match(x,sound(b))
   report.append(dict(iphone=a.name,olympus=b.name,points=marks,review=True,formula='iPhone seconds = Olympus seconds + offset. Columns: Olympus seconds, offset, correlation. Verify visually.'))
 with tempfile.NamedTemporaryFile(dir=work,mode='w',prefix='sync-',suffix='.json',delete=False) as f:json.dump(report,f,indent=2); print(f.name)
