"""Compare a bounded real Remotion composition without changing any master."""
import argparse,json,os,subprocess,time
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--project',required=True,type=Path);p.add_argument('--entry',required=True);p.add_argument('--composition',required=True);p.add_argument('--frames',required=True);p.add_argument('--output-dir',required=True,type=Path);p.add_argument('--temp-dir',required=True,type=Path);p.add_argument('--workers',default='2,4,6');p.add_argument('--bitrate',default='55M')
 a=p.parse_args();a.output_dir.mkdir(parents=True,exist_ok=True);a.temp_dir.mkdir(parents=True,exist_ok=True)
 from render_environment import configure
 configure()
 env=os.environ.copy();env['TEMP']=env['TMP']=env['TMPDIR']=str(a.temp_dir.resolve());results=[]
 for workers in map(int,a.workers.split(',')):
  if workers<1 or workers>16:raise ValueError('worker count must be between 1 and 16')
  out=a.output_dir/f'workers-{workers}.mp4';log=a.output_dir/f'workers-{workers}.log'
  if out.exists():raise FileExistsError(f'Refusing to overwrite {out}')
  args=['cmd.exe','/c','npx','remotion','render',a.entry,a.composition,str(out.resolve()),f'--frames={a.frames}','--codec=h264',f'--video-bitrate={a.bitrate}','--hardware-acceleration=required','--color-space=bt709',f'--concurrency={workers}','--timeout=300000','--log=info']
  print(f'workers={workers} started',flush=True);start=time.monotonic()
  with log.open('w',encoding='utf-8') as f:r=subprocess.run(args,cwd=a.project,env=env,stdout=f,stderr=subprocess.STDOUT)
  item={'workers':workers,'seconds':round(time.monotonic()-start,2),'exit_code':r.returncode,'output':str(out.resolve()),'log':str(log.resolve())};results.append(item)
  (a.output_dir/'results.json').write_text(json.dumps({'frames':a.frames,'composition':a.composition,'results':results,'status':'running'},indent=2),encoding='utf-8')
  if r.returncode:raise RuntimeError(f'Benchmark failed; see {log}')
 (a.output_dir/'results.json').write_text(json.dumps({'frames':a.frames,'composition':a.composition,'results':results,'status':'requires_output_review'},indent=2),encoding='utf-8')
 print(json.dumps(results,indent=2),flush=True)
if __name__=='__main__':main()
