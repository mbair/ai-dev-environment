"""Private, local media jobs. No shell, arbitrary arguments, network listener or unrestricted export."""
import os,sys,json,time,subprocess as sp,fcntl,re,uuid,signal,tempfile,shutil
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parents[1]
os.chdir(root)
os.umask(0o077)
os.environ['PATH']=str(root/'.local/bin')+':'+str(root/'.hang/bin')+':/usr/bin:/bin:/usr/sbin:/sbin'
os.environ.update(HF_HUB_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
q=root/'M4-sor'
if q.is_symlink():raise RuntimeError('Érvénytelen sor')
q.mkdir(exist_ok=True,mode=0o700)
jobs=('bench','asr','ocr','proxy','animation','master')
py=str(root/'.hang/bin/python')
def atom(p,s):
 with tempfile.NamedTemporaryFile(dir=p.parent,mode='w',delete=False) as f:f.write(s if isinstance(s,str) else json.dumps(s,ensure_ascii=False,indent=2))
 os.replace(f.name,p)
def inside(p,base):
 if not p.resolve().is_relative_to(base) or p.resolve()!=p:raise ValueError('Nem helyi projektfájl')
 return p
def project(day):
 if not re.fullmatch(r'\d{4}-\d\d-\d\d',day):raise ValueError('Hibás projektnév')
 p=inside(root/'Videok'/day,root/'Videok')
 if not p.is_dir():raise ValueError('Hiányzó projekt')
 return p
def submit(kind,day,clip=''):
 if kind not in jobs:raise ValueError('Tiltott feladat')
 project(day)
 if clip and (not re.fullmatch(r'01-(Szembol|Olympus)/[\w .-]+\.(?i:mov|mp4|m4v)',clip) or kind not in ('proxy','bench')):raise ValueError('Tiltott forrás')
 name=datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:8]
 d=q/name;d.mkdir()
 atom(d/'job.json',dict(kind=kind,day=day,clip=clip))
 print(d)
 return d
def runjob(d):
 jpath=inside(d/'job.json',d)
 if not jpath.is_file() or jpath.stat().st_size>1024:raise ValueError('Hibás kérés')
 j=json.loads(jpath.read_text())
 if set(j)!={'kind','day','clip'} or j['kind'] not in jobs:raise ValueError('Tiltott kérés')
 kind=j['kind'];p=project(j['day']);clip=j['clip']
 if not isinstance(clip,str) or (clip and not re.fullmatch(r'01-(Szembol|Olympus)/[\w .-]+\.(?i:mov|mp4|m4v)',clip)):raise ValueError('Tiltott forrás')
 results={};t0=time.monotonic()
 def step(label,fn):
  atom(q/'allapot.txt','Fut • '+label);start=time.monotonic()
  try:info=fn();r=dict(ok=True,**info)
  except Exception as e:r=dict(ok=False,error=str(e)[:600])
  r['seconds']=round(time.monotonic()-start,3)
  if r.get('media_s'):r['realtime']=round(r['media_s']/max(.001,r['seconds']),2)
  results[label]=r;atom(d/'metrics.json',results)
 def call(name,cmd,cwd=root,limit=900):
  with (d/(name+'.log')).open('x') as log:
   proc=sp.Popen(list(map(str,cmd)),cwd=cwd,stdout=log,stderr=sp.STDOUT,stdin=sp.DEVNULL,start_new_session=True)
   try:rc=proc.wait(timeout=limit)
   except sp.TimeoutExpired:
    os.killpg(proc.pid,signal.SIGKILL);proc.wait();raise
  if name in ('decode','scale','vt','proxy') and 'Failed setup for format' in (d/(name+'.log')).read_text(errors='replace'):raise RuntimeError('Szoftveres visszaesés: '+name+'.log')
  if rc:raise RuntimeError(f'{name}.log • kilépési kód {rc}')
 def source():
  if clip:f=p/clip
  else:
   files=sorted(f for f in (p/'01-Szembol').glob('*') if f.suffix.lower() in ('.mov','.mp4') and not f.name.startswith('.'))
   if len(files)!=1:raise ValueError('Válassz egy forrást a Codexben')
   f=files[0]
  if not inside(f,p).is_file():raise ValueError('Hiányzó fájl')
  return f
 def probe(f):
  return json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,nb_frames,color_transfer:format=duration','-of','json',str(f)],timeout=30))
 ff=['ffmpeg','-nostdin','-v','error','-xerror','-n']
 def video(mode):
  f=source();meta=probe(f);duration=float(meta['format']['duration']);s=meta['streams'][0]
  seek=45 if duration>=60 else 0
  full=mode=='proxy';sec=duration if full else min(12,duration-seek)
  if full and shutil.disk_usage(q).free<20e9+sec*2e6:raise ValueError('Kevés tárhely')
  if s.get('color_transfer') in ('smpte2084','arib-std-b67'):raise ValueError('HDR színkezelés szükséges')
  vt=mode!='cpu';dec=mode in ('vt','decode','scale')
  opts=['-hwaccel','videotoolbox','-hwaccel_output_format','videotoolbox_vld'] if dec else []
  args=ff+opts+['-ss',str(0 if full else seek),'-i',f,'-t',str(sec),'-an']
  if mode in ('4k-vt','4k-cpu'):
   if s['width']!=3840 or s['height']!=2160:raise ValueError('4K forrás szükséges')
   hw=mode=='4k-vt'
   enc=['-c:v','hevc_videotoolbox','-allow_sw','0'] if hw else ['-c:v','libx265','-preset','veryfast','-x265-params','pools=4:log-level=error']
   sample=d/(mode+'.mp4')
   call(mode,ff+['-ss',str(seek),'-i',f,'-t','5','-an','-vf','fps=60,format=yuv420p']+enc+['-b:v','45M','-tag:v','hvc1',sample])
   n=int(probe(sample)['streams'][0]['nb_frames'])
   if n!=300:raise ValueError('Nem 300 képkocka')
   return dict(media_s=5,frames=n,source=f.name,backend='VT HEVC' if hw else 'CPU HEVC')
  if mode in ('decode','scale'):
   call(mode,args+(['-vf','scale_vt=w=1280:h=720'] if mode=='scale' else ['-vf','hwdownload,format=nv12'])+['-c:v','wrapped_avframe','-f','null','-'])
   return dict(media_s=sec,source=f.name,backend='VideoToolbox')
  out=d/(mode+'.mp4')
  vf='scale_vt=w=1280:h=720,hwdownload,format=nv12,fps=30' if dec else 'fps=30,scale=1280:720,format=nv12'
  enc=['-c:v','h264_videotoolbox','-allow_sw','0','-b:v','7M'] if vt else ['-c:v','libx264','-preset','veryfast','-b:v','7M']
  call(mode,args+['-vf',vf]+enc+['-g','30',out],limit=7200)
  meta=probe(out);n=int(meta['streams'][0]['nb_frames'])
  if abs(n-sec*30)>3:raise ValueError('Képkockaszám eltér')
  return dict(source=f.name,media_s=sec,frames=n,backend='VT decode + scale + encode' if dec else ('CPU decode + VT encode' if vt else 'CPU'))
 def voice():
  m=inside(p/'Munka/fohang.txt',p)
  f=inside(p/m.read_text().strip(),p)
  if f.suffix.lower() not in ('.mov','.mp4','.wav','.m4a','.flac') or not f.is_file():raise ValueError('Hibás főhang')
  return f
 def whisper():
  f=voice()
  if kind=='bench':
   call('speech-extract',ff+['-ss','45','-i',f,'-t','30','-ac','1','-ar','16000',d/'speech.wav']);f=d/'speech.wav'
  call('mlx',[py,'-I',root/'Mac/mlx_job.py',f,d],limit=7200)
  return json.loads((d/'mlx.json').read_text())
 def vision():
  files=sorted(f for f in (p/'03-Blokkok').rglob('*') if f.suffix.lower() in ('.png','.jpg','.jpeg','.heic') and not f.name.startswith('.'))
  if not files:raise ValueError('Nincs blokk')
  for i,f in enumerate(files):
   call('vision-'+str(i),['vision-ocr',inside(f,p)],limit=100)
   if not (d/f'vision-{i}.log').read_text().strip():raise ValueError('Üres OCR')
  return dict(files=[str(f.relative_to(p)) for f in files])
 def chrome():
  chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
  call('chrome',['node','node_modules/@remotion/cli/remotion-cli.js','render','src/index.tsx','Meres',d/'tag.mov','--browser-executable='+chrome,'--chrome-mode=chrome-for-testing','--gl=angle','--scale=0.3333333333333333','--codec=prores','--prores-profile=4444','--pixel-format=yuva444p10le','--image-format=png','--muted','--concurrency=2'],root/'Remotion')
  if int(probe(d/'tag.mov')['streams'][0]['nb_frames'])!=300:raise ValueError('Hiányos animáció')
  return dict(media_s=5,frames=300,browser=chrome)
 if kind=='master':
  def master():
   import hashlib
   plan=inside(p/'Munka/master4/plan.json',p)
   auth=inside(p/'Munka/master4/approved.sha256',p)
   if auth.read_text().strip()!=hashlib.sha256(plan.read_bytes()).hexdigest():raise ValueError('Nincs jóváhagyott terv')
   auth.rename(d/'consumed.sha256')
   call('master',['/usr/bin/caffeinate','-i',py,'-I',root/'Mac/master.py',p,d],limit=21600)
   return json.loads((d/'export.json').read_text())
  step('4K60 HEVC',master)
 if kind=='bench':
  for k in ('decode','scale','vt','encode','cpu','4k-vt','4k-cpu'):step(k,lambda:video(k))
 if kind=='proxy':step('proxy',lambda:video('proxy'))
 if kind in ('bench','asr'):step('MLX',whisper)
 if kind in ('bench','ocr'):step('Vision',vision)
 if kind in ('bench','animation'):step('Chromium',chrome)
 atom(d/'result.json',dict(ok=all(r['ok'] for r in results.values()),seconds=round(time.monotonic()-t0,2),steps=results))
def awake_job(d):
 # Release at job end or when the worker dies, including unexpected termination.
 with sp.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())]) as guard:
  try:runjob(d)
  finally:guard.terminate()
def serve(parent):
 lock=(q/'.lock').open('a')
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 def dirs():return sorted(x for x in q.iterdir() if re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{8}',x.name) and not x.is_symlink() and x.is_dir())
 for d in dirs():
  if (d/'running').exists() and not (d/'result.json').exists():atom(d/'result.json',dict(ok=False,error='Megszakadt, küldd újra.'))
 atom(q/'worker.txt','master-v2 '+str(os.getpid()))
 msg='Készen áll';last=''
 while os.getppid()==parent:
  if msg!=last:atom(q/'allapot.txt',msg);last=msg
  for d in dirs():
   if not (d/'job.json').is_file() or (d/'result.json').exists():continue
   try:
    (d/'running').touch(exist_ok=False);awake_job(d)
   except Exception as e:atom(d/'result.json',dict(ok=False,error=str(e)[:600]))
   last=''
   msg=('Kész' if json.loads((d/'result.json').read_text())['ok'] else 'Hiba')+' • '+d.name
   break
  time.sleep(3)
 atom(q/'allapot.txt','Leállt')
if __name__=='__main__':
 cmd=sys.argv[1]
 if cmd=='serve':serve(int(sys.argv[2]))
 elif cmd=='submit':submit(sys.argv[2],(root/'.aktualis').read_text().strip().split('/')[-1],sys.argv[3] if len(sys.argv)>3 else '')
 elif cmd=='status':print((q/'allapot.txt').read_text() if (q/'allapot.txt').exists() else 'Még nem indult el')
