from pathlib import Path
import sys,json,time,subprocess as sp,numpy as np
import mlx.core as mx
import mlx_whisper
root=Path(__file__).resolve().parents[1]
src,d=map(Path,sys.argv[1:])
mx.set_default_device(mx.gpu)
if not mx.metal.is_available():raise RuntimeError('Metal nem érhető el')
x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(src),'-map','0:a:0','-ac','1','-ar','16000','-f','f32le','-']),np.float32).copy()
if len(x)<16000:raise ValueError('Nincs elég hang')
start=time.monotonic()
samples=mx.array(x[:480000])
rms=mx.sqrt(mx.mean(mx.square(samples)))
mx.eval(rms);mx.synchronize()
info={'metal':mx.device_info()['device_name'],'device':str(mx.default_device()),'rms':float(rms.item()),'analysis_ms':round(1000*(time.monotonic()-start),2),'media_s':len(x)/16000}
print(info,flush=True)
(d/'metal.json').write_text(json.dumps(info))
start=time.monotonic()
r=mlx_whisper.transcribe(x,path_or_hf_repo=str(root/'.local/model'),language='hu',word_timestamps=True,verbose=None)
mx.synchronize()
if not r['text'].strip():raise ValueError('Üres átirat')
info.update(model='large-v3',asr_s=round(time.monotonic()-start,3),peak_bytes=mx.get_peak_memory())
(d/'transcript.json').write_text(json.dumps(r,ensure_ascii=False,default=lambda v:v.item()))
(d/'mlx.json').write_text(json.dumps(info))
