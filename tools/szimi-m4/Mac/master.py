from pathlib import Path
import json,time,sys,subprocess as sp,shutil,re,hashlib
def build(p,d):
 m=p/'Munka/master4'
 def safe(f):
  if not f.is_file() or f!=f.resolve() or not f.is_relative_to(p):raise ValueError(f.name)
  return f
 plan=safe(m/'plan.json').read_bytes()
 if hashlib.sha256(plan).hexdigest()!=(d/'consumed.sha256').read_text().strip():raise ValueError('Changed plan')
 a=json.loads(plan)
 if not re.fullmatch(r'[\w .-]+\.(?i:mov|mp4)',a['source']):raise ValueError('Source')
 spans=a['spans'];length=a['length']*2
 assert a['fps']==30 and 0<length<1000000 and 1<=len(spans)<=3000
 assert all(type(i)==int and type(j)==int and 0<=i<j for i,j in spans)
 assert all(b<=c for (_,b),(c,_) in zip(spans,spans[1:]))
 assert length==660+sum((j-i)*2 for i,j in spans)
 for x,y in a.get('exclusions',[a['excluded']]):
  assert x<y and all(j<=x or i>=y for i,j in spans)
 ctas=[t*2 for t in a['ctas']]
 assert all(type(t)==int and 300<=t<=length-720 for t in ctas)
 assert len(ctas)>=(3 if length>=108000 else 2) and all(j-i>=360 for i,j in zip(ctas,ctas[1:]))
 import runpy
 validate=runpy.run_path(str(Path(__file__).with_name('cta.py')))['validate']
 errors=validate(length/60,[t/60 for t in ctas],a['spokenSeconds'],True,a.get('promptStarts'))
 if errors:raise ValueError(errors)
 sel='+'.join(f'between(n,{2*i},{2*j-1})' for i,j in spans)
 pts='N';k=last=0;en=[]
 for t,n in a['events']:
  assert type(t)==type(n)==int and 2*t>=last and n>0 and 2*(t+n)<=length-360
  t*=2;n*=2;pts+=f'+{t-last}*gte(N,{k})';k+=n;last=t+n
  en.append(f'between(n,{t},{t+n-1})')
 assert en
 inputs=[p/'Remotion/public/episode-final/intro.mp4',p/'01-Szembol'/a['source'],m/'ThankYouCard.mov',m/'OpeningCard.mov',m/'SubscribeOverlay.mov',m/'PriceTag.mov',m/'mix4.wav']
 cmd=['ffmpeg','-nostdin','-v','error','-xerror','-n','-filter_complex_threads','4']
 for i,f in enumerate(inputs):cmd+=['-threads','6' if i==1 else '2','-i',str(safe(f))]
 g="""[0:v]fps=60,trim=end_frame=300,scale=3840:2160,setsar=1,format=yuv420p,setpts=N/(60*TB)[intro];
 [1:v]fps=60,select='"""+sel+"""',setpts=N/(60*TB),setsar=1,format=yuv420p[main];
 [2:v]scale=3840:2160:flags=lanczos,format=yuv420p,setsar=1[outro];
 [intro][main][outro]concat=n=3:v=1:a=0,settb=1/60,setpts=N[plain];
 [3:v]scale=3840:2160:flags=lanczos,format=yuva420p,settb=1/60,setpts=N+300[open];
 [plain][open]overlay=eof_action=pass:repeatlast=0[c0];
 [4:v]crop=1400:330:0:750,split="""+str(len(ctas))+''.join(f'[s{i}]' for i in range(len(ctas)))+';'
 for i,t in enumerate(ctas):
  g+=f'[s{i}]scale=2800:660:flags=lanczos,format=yuva420p,settb=1/60,setpts=N+{t}[a{i}];[c{i}][a{i}]overlay=0:1500:eof_action=pass:repeatlast=0[c{i+1}];'
 g+=f"[5:v]scale=1320:1040:flags=lanczos,format=yuva420p,settb=1/60,setpts='{pts}'[cards];[c{len(ctas)}][cards]overlay=2520:0:eof_action=pass:repeatlast=0:enable='{'+'.join(en)}'[final]"
 out=d/'Haul-v4-4K60.mp4'
 cmd+=['-filter_complex',g,'-map','[final]','-map','6:a','-af','volume=3.2dB,aresample=192000,alimiter=limit=0.73:attack=5:release=100:level=0:latency=1,aresample=48000','-c:a','aac','-b:a','320k','-c:v','hevc_videotoolbox','-allow_sw','0','-b:v','65M','-g','120','-tag:v','hvc1','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-r','60','-movflags','+faststart','-progress',str(d/'progress.txt'),str(out)]
 return cmd,out,length
if __name__=='__main__':
 p,d=map(Path,sys.argv[1:])
 cmd,out,n=build(p,d)
 if shutil.disk_usage(d).free<20e9+n*180000:raise ValueError('Kevés hely')
 start=time.time();t=time.monotonic()
 (d/'start.txt').write_text(str(start))
 sp.run(cmd,check=True)
 dt=time.monotonic()-t
 meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',out]))
 v,b=meta['streams']
 assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==('hevc',3840,2160,'60/1',n)
 assert b['codec_name']=='aac' and abs(float(b['duration'])-n/60)<.05
 (d/'export.json').write_text(json.dumps(dict(start=start,render_s=dt,media_s=n/60,frames=n,bytes=out.stat().st_size),indent=2))
