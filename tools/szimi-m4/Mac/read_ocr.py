import os,subprocess as sp,sys
def read_lines(f):
 result=sp.run(['.local/bin/vision-ocr',str(f)],text=True,capture_output=True)
 if result.returncode==0 and result.stdout.strip():
  print('Vision',f.name);return result.stdout.splitlines()
 print('Vision nem elérhető vagy üres. RapidOCR helyi tartalék:',f.name)
 from rapidocr_onnxruntime import RapidOCR
 from PIL import Image,ImageOps
 import numpy as np,pillow_heif
 pillow_heif.register_heif_opener()
 im=ImageOps.exif_transpose(Image.open(f)).convert('RGB')
 rows=RapidOCR()(np.array(im)[:,:,::-1].copy())[0] or []
 lines=[]
 for box,t,c in rows:
  x,y=zip(*box)
  lines.append(f'{min(x)/im.width}\t{sum(y)/len(y)/im.height}\t{(max(y)-min(y))/im.height}\t{c}\t{t}')
 return lines
