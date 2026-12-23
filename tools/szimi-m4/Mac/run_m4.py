from pathlib import Path
import subprocess as sp,sys,time,json,re,csv,shutil,textwrap,tempfile
root=Path(__file__).resolve().parents[1]
from read_ocr import read_lines
from speech_m4 import recognize
p=root/(root/'.aktualis').read_text().strip()
work=p/'Munka'
work.mkdir(exist_ok=True)
def run(*a):return sp.check_output(list(map(str,a)),text=True)
def choose(prompt):
 if len(sys.argv)>2:return Path(sys.argv[2]).resolve(strict=True)
 return Path(run('osascript','-e','POSIX path of (choose file with prompt "'+prompt+'")').strip())
def probe(f):
 return json.loads(run('ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,color_transfer,color_primaries','-of','json',f))
def stamp(x):
 s,ms=divmod(round(x*1000),1000);h,s=divmod(s,3600);m,s=divmod(s,60)
 return f'{h:02}:{m:02}:{s:02},{ms:03}'
def ocr():
 folder=Path(sys.argv[2]) if len(sys.argv)>2 else p/'03-Blokkok'
 photos=sorted(f for f in folder.iterdir() if f.suffix.lower() in ['.jpg','.jpeg','.png','.heic','.tiff','.heif'] and not f.name.startswith('.'))
 if not photos:sys.exit('A 03-Blokkok mappában nincs kép.')
 raw=[];out=[]
 for f in photos:
  rows=[]
  for line in read_lines(f):
   x,y,h,c,t=line.split('\t',4);rows.append((float(y),float(x),float(h),float(c),t))
  if not rows:sys.exit('Nem olvasható: '+f.name)
  groups=[]
  for r in sorted(rows):
   if not groups or r[0]-groups[-1][0][0]>.52*min(r[2],groups[-1][0][2]):groups.append([])
   groups[-1].append(r)
  for i,g in enumerate(groups,1):
   t=' '.join(r[4] for r in sorted(g,key=lambda r:r[1]))
   t=re.sub(r'(?<=[a-zA-ZáéíóöőúüűÁÉÍÓÖŐÚÜŰ])(?=-?\d+(?:[,.]00)?\s*[Ff][Tt]$)',' ',t)
   raw.append(f'{f.name} {i}: {t}')
   m=re.fullmatch(r'(.+?)\s+(-?\s*\d{1,3}(?:[ .]\d{3})*|-?\d+)(?:[,.]00)?\s*(?:[eE]?[A-Ea-e]00|Ft)?',t)
   if m:
    value=re.sub(r'[ .]','',m[2])
    kind='ÖSSZEG' if re.search('összes|osszes|fizetend',m[1],re.I) else ('KEDVEZMÉNY' if value.startswith('-') else 'TÉTEL')
    out.append([f.name,i,m[1],value,round(min(r[3] for r in g),2),kind+' – ELLENŐRIZENDŐ'])
 dest=Path(tempfile.mkdtemp(prefix='OCR-',dir=work))
 print(dest)
 (dest/'blokk-nyers.txt').write_text('\n'.join(raw))
 with (dest/'arjeloltek.tsv').open('w',newline='') as fp:
  w=csv.writer(fp,delimiter='\t');w.writerow(['kép','sor','nyers név','sorösszeg Ft','OCR','állapot']);w.writerows(out)
 print(len(out),'árjelölt. A kedvezményeket és a mennyiséget külön egyeztesd.')
def asr():
 marker=work/'fohang.txt'
 if marker.exists() and len(sys.argv)==2:
  f=(p/marker.read_text().strip()).resolve(strict=True)
 else:
  f=choose('Válaszd a tiszta beszédet tartalmazó videót vagy hangot')
 data=recognize(f)
 print(data['backend'])
 target=Path(tempfile.mkdtemp(prefix='ASR-',dir=work))/f.name
 Path(str(target)+'.json').write_text(json.dumps(data,ensure_ascii=False,default=lambda v:v.item()))
 lines=[];last=0
 for seg in data['segments']:
  words=list(seg.get('words') or []) or [dict(word=seg['text'],start=seg['start'],end=seg['end'])]
  while words:
   g=[words.pop(0)]
   while words and words[0]['end']-g[0]['start']<6 and len(''.join(x['word'] for x in g)+words[0]['word'])<=76:g.append(words.pop(0))
   s=max(last,g[0]['start']);end=max(s+.08,g[-1]['end']);last=end
   t=textwrap.fill(''.join(x['word'] for x in g).strip(),42,break_long_words=False)
   if t:lines.append(f'{len(lines)+1}\n{stamp(s)} --> {stamp(end)}\n{t}\n')
 Path(str(target)+'-piszkozat.srt').write_text('\n'.join(lines))
 print('Átirat másodpercben:',round(data['elapsed'],1))
def bench():
 f=choose('Válassz legalább 30 mp-es eredeti frontkamerás videót')
 info=probe(f)
 if float(info['format']['duration'])<30:sys.exit('Túl rövid felvétel.')
 if shutil.disk_usage(work).free<5*10**9:sys.exit('Nincs 5 GB szabad munkaterület.')
 dest=Path(tempfile.mkdtemp(prefix='M4-',dir=work))
 report={'source':f.name,'input':info,'scope':'30 s technical benchmark only, no HDR approval'}
 def measure(name,cmd):
  t=time.monotonic();sp.run(list(map(str,cmd)),check=True,cwd=root/'Remotion' if name=='tag_seconds' else root)
  report[name]=round(time.monotonic()-t,2)
  (dest/'meres.json').write_text(json.dumps(report,indent=2))
  print(name,report[name],'s')
 base=['ffmpeg','-v','error','-i',f]
 enc=['-t','30','-an','-c:v','hevc_videotoolbox','-allow_sw','0','-b:v','45M','-tag:v','hvc1']
 vf='scale=3840:2160:force_original_aspect_ratio=decrease,pad=3840:2160:(ow-iw)/2:(oh-ih)/2,fps=60,format=yuv420p'
 test=sp.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=3840x2160:r=60','-frames:v','2','-c:v','hevc_videotoolbox','-allow_sw','0','-f','null','-'])
 if test.returncode:sys.exit('VideoToolbox nem indult. A CPU-mérés a Meres/cpu.json fájlban található.')
 measure('base_seconds',base+['-vf',vf]+enc+[dest/'base.mp4'])
 with tempfile.TemporaryDirectory(dir=dest) as tmp:
  tag=Path(tmp)/'tag.mov'
  measure('tag_seconds',['./node_modules/.bin/remotion','render','src/index.tsx','Meres',tag,'--codec=prores','--prores-profile=4444','--pixel-format=yuva444p10le','--image-format=png','--muted','--concurrency=2'])
  measure('overlay_seconds',base+['-i',tag,'-filter_complex','[0:v]'+vf+'[v];[v][1:v]overlay=eof_action=pass:repeatlast=0,format=yuv420p[out]','-map','[out]']+enc+[dest/'overlay.mp4'])
 report['output']=probe(dest/'overlay.mp4')
 (dest/'meres.json').write_text(json.dumps(report,indent=2))
{'ocr':ocr,'asr':asr,'bench':bench}[sys.argv[1]]()
if len(sys.argv)==2:sp.run(['open',str(work)])
