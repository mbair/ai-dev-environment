from pathlib import Path
import subprocess as sp,json,sys,hashlib,shutil,tempfile,os
root=Path(__file__).resolve().parents[1]
ep=root/(root/'.aktualis').read_text().strip()
work=ep/'Munka'
work.mkdir(exist_ok=True)
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def copy_new(f,target):
 target.mkdir(exist_ok=True)
 dst=target/f.name
 if dst.exists():
  if dst.stat().st_size==f.stat().st_size and digest(dst)==digest(f):return 'Már megvan'
  raise FileExistsError('Eltérő forrás azonos néven: '+str(dst))
 if shutil.disk_usage(target).free<f.stat().st_size+20000000000:raise ValueError('Kevés hely')
 with tempfile.NamedTemporaryFile(dir=target,prefix='.import-',delete=False) as out, f.open('rb') as src:
  h=hashlib.sha256()
  while block:=src.read(4*1024*1024):h.update(block);out.write(block)
  out.flush();os.fsync(out.fileno())
 if digest(out.name)!=h.hexdigest() or f.stat().st_size!=os.stat(out.name).st_size:raise IOError('Ellenőrzési hiba')
 os.link(out.name,dst);os.unlink(out.name)
 return 'Ellenőrizve'
def inventory():
 rows=[]
 for folder,role in [('01-Szembol','iPhone / front'),('01-Olympus','Olympus / front'),('02-Felulrol','felülnézet-jelölt')]:
  for f in sorted((ep/folder).iterdir()):
   if f.name.startswith('.') or f.suffix.lower() not in {'.mov','.mp4','.m4v','.mts'}:continue
   info=json.loads(sp.check_output(['ffprobe','-v','fatal','-show_entries','format=duration:format_tags=creation_time,com.apple.quicktime.model,model:stream=codec_type,codec_name,width,height,avg_frame_rate,color_transfer,color_primaries,sample_rate,channels','-of','json',f]))
   tags=info['format'].get('tags',{})
   device=tags.get('com.apple.quicktime.model',tags.get('model',''))
   row=dict(file=str(f.relative_to(ep)),role=role,device=device,hasOverhead=False,**info)
   rows.append(row);print(row['file'],round(float(info['format']['duration']),2),device,flush=True)
 with tempfile.NamedTemporaryFile(dir=work,mode='w',prefix='forras-',suffix='.json',delete=False) as f:json.dump(rows,f,ensure_ascii=False,indent=2)
 return rows
if __name__=='__main__':
 for arg in sys.argv[1:]:
  f=Path(arg).resolve(strict=True)
  if f.suffix.lower() in {'.jpg','.jpeg','.heic','.png','.heif'}:folder='03-Blokkok'
  elif f.suffix.lower() in {'.mp4','.mov','.mts','.m4v'}:
   folder='01-Olympus' if f.name.upper().startswith(('PC','P1','P2','P3','P4','P5','P6','P7','P8','P9','PA','PB')) and 'DCIM' in f.parts else '01-Szembol' if f.name.upper().startswith('IMG_') else None
   if folder is None:sys.exit('Ismeretlen kamera. Másold kézzel a megfelelő mappába: '+f.name)
  else:sys.exit('Ismeretlen formátum: '+f.name)
  print(copy_new(f,ep/folder),f.name)
 inventory()
