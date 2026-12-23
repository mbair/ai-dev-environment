"""Két frontkamera összehasonlítása, a sync.py riportja alapján."""
from pathlib import Path
import numpy as np,json,subprocess as sp,sys
root=Path(__file__).resolve().parents[1]
ep=root/(root/'.aktualis').read_text().strip()
def read(f,t):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',str(f),'-t','28','-map','0:a:0','-ac','1','-ar','48000','-f','f32le','-']),np.float32)
def stats(x):
 a=x[:len(x)//2400*2400].reshape(-1,2400)
 d=10*np.log10(1e-12+np.mean(a*a,axis=1))
 return [float(round(v,2)) for v in [np.percentile(d,10),np.percentile(d,90),np.percentile(d,90)-np.percentile(d,10),20*np.log10(max(abs(x).max(),1e-10)),np.mean(abs(x)>=.999)*100]]
if __name__=='__main__':
 report=json.loads(Path(sys.argv[1]).read_text())
 print('50 ms RMS p10, p90, különbség (dB), csúcs (dBFS), határérték közeli minták %')
 for r in report:
  if len(r['points'])!=3:continue
  t,offset,c=r['points'][1]
  if c<.15 or t<14:continue
  for source,folder in [('iphone','01-Szembol'),('olympus','01-Olympus')]:
   print(r[source],round(t-14+(offset if source=='iphone' else 0),2),stats(read(ep/folder/r[source],t-14+(offset if source=='iphone' else 0))))
 print('Szintkülönbség önmagában nem zajviszony. Hallgasd meg a beszédet, zörejeket és visszhangot azonos hangerőn. A mikrofon típusa ezekből nem állapítható meg.')
