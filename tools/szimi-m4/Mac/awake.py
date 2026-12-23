"""Start a time-limited preparation guard or an independent local preview."""
from pathlib import Path
import subprocess as sp,sys,os,time
root=Path(__file__).resolve().parents[1]
def start(args,log,cwd):
 with open(log,'ab') as out:
  proc=sp.Popen(['/usr/bin/caffeinate','-i',*args],cwd=cwd,stdin=sp.DEVNULL,stdout=out,stderr=sp.STDOUT,start_new_session=True)
 print(proc.pid,flush=True)
 time.sleep(.5)
 if proc.poll() not in (0,None):raise RuntimeError(log)
if __name__=='__main__':
 if sys.argv[1:] == ['prepare']:
  start(['-t','1800'],root/'M4-sor/prepare.log',root)
 elif sys.argv[1:] == ['preview']:
  p=(root/(root/'.aktualis').read_text().strip()).resolve()
  assert p.parent==root/'Videok'
  v=p/'Munka/v5'
  os.environ['PATH']=str(root/'.local/bin')+':/opt/homebrew/bin:/usr/bin:/bin'
  start([sys.executable,'-I','-u',v/'render.py'],v/'render.log',p)
 else:sys.exit('prepare | preview')
