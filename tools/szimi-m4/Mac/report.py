from pathlib import Path
import sys,json
q=Path(__file__).resolve().parents[1]/'M4-sor'
for d in sorted(q.glob('20*-*'),reverse=True):
 if not (d/'job.json').is_file():continue
 job=json.loads((d/'job.json').read_text())
 if job['kind']!='bench':continue
 print(d.name,job['day'])
 if not (d/'result.json').is_file():
  print('Folyamatban' if (d/'running').exists() else 'Várakozik');break
 r=json.loads((d/'result.json').read_text())
 if 'steps' not in r:print(r);break
 s=r['steps']
 for k,a in s.items():print(k,a['seconds'],'s' if a['ok'] else a['error'])
 for ref,hw in [('cpu','vt'),('cpu','encode'),('4k-cpu','4k-vt')]:
  a,b=s.get(ref,{}),s.get(hw,{})
  if a.get('ok') and b.get('ok') and a['frames']==b['frames'] and a['source']==b['source'] and b['seconds']>0:
   print(hw,'sebessége a',ref,'méréshez képest',round(a['seconds']/b['seconds'],2),'×')
 break
