import runpy,tempfile,json,time,subprocess as sp,sys
from pathlib import Path
w=runpy.run_path('Mac/m4.py')
with tempfile.TemporaryDirectory() as tmp:
 q=Path(tmp);w['submit'].__globals__['q']=q
 for a in [('shell','2026-12-23',''),('bench','../../',''),('proxy','2026-12-23','01-Olympus/../../test.MOV'),('proxy','2026-12-23','01-Olympus/x;ls.mov')]:
  try:w['submit'](*a)
  except ValueError:continue
  raise AssertionError(a)
 d=w['submit']('bench','2026-12-23')
 j=json.loads((d/'job.json').read_text())
 assert j['clip']==''
 (d/'job.json').write_text(json.dumps({**j,'cmd':'unknown'}))
 try:w['runjob'](d)
 except ValueError:pass
 else:raise AssertionError
 (d/'job.json').write_text(json.dumps(j))
 print('Kérésellenőrzés OK')
