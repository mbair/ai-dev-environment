import os,subprocess as sp,time,tempfile,sys,json
from pathlib import Path
w=Path('Mac/m4.py').read_text()
q=Path(tempfile.mkdtemp(dir='Meres',prefix='queue-check-')).resolve()
# Run the same service in an isolated test queue.
script="import runpy,sys,os;from pathlib import Path;g=runpy.run_path('Mac/m4.py');g['serve'].__globals__['q']=Path(sys.argv[1]);g['serve'](os.getppid())"
d=q/'20261223-080000-abcdef12';d.mkdir()
(d/'job.json').write_text('{"kind":"shell","day":"2026-12-23","clip":""}')
p=sp.Popen([sys.executable,'-I','-c',script,str(q)])
try:
 for i in range(50):
  if (d/'result.json').exists():break
  time.sleep(.1)
 assert not json.loads((d/'result.json').read_text())['ok']
 other=sp.run([sys.executable,'-I','-c',script,str(q)],capture_output=True,timeout=4)
 assert other.returncode and b'BlockingIOError' in other.stderr
 print('Sor feldolgozása, tiltott kérés elutasítása és párhuzamos indítás kizárása OK')
finally:p.terminate();p.wait()
