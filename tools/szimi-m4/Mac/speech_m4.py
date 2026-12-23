import os,json,time,subprocess,sys
from pathlib import Path
model=Path(__file__).resolve().parents[1]/'.local/model'
def recognize(f):
 import numpy as np
 start=time.monotonic()
 audio=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(f),'-map','0:a:0','-ar','16000','-ac','1','-f','f32le','-']),dtype=np.float32).copy()
 try:
  import mlx_whisper
  r=mlx_whisper.transcribe(audio,path_or_hf_repo=str(model),language='hu',word_timestamps=True,verbose=None)
  backend='MLX'
 except (ImportError,RuntimeError) as err:
  print('MLX:',err,'CPU tartalék aktív',flush=True)
  import torch,whisper
  torch.set_num_threads(5)
  cfg=json.loads((model/'config.json').read_text());cfg.pop('model_type',None)
  net=whisper.Whisper(whisper.ModelDimensions(**cfg))
  params={'encoder.positional_embedding':whisper.model.sinusoids(cfg['n_audio_ctx'],cfg['n_audio_state'])}
  with np.load(model/'weights.npz') as weights:
   for name in weights.files:
    if name=='alignment_heads':continue
    value=torch.from_numpy(weights[name])
    if name.startswith('encoder.conv') and value.ndim==3:value=value.transpose(1,2).contiguous()
    net.state_dict()[name.replace('.mlp1.','.mlp.0.').replace('.mlp2.','.mlp.2.')].copy_(value)
  del params
  net.decoder.mask=torch.full((cfg['n_text_ctx'],cfg['n_text_ctx']),float('-inf')).triu_(1)
  net.set_alignment_heads(whisper._ALIGNMENT_HEADS['large-v3'])
  net.eval()
  r=net.transcribe(audio,language='hu',fp16=False,word_timestamps=True,verbose=None)
  backend='Whisper CPU'
 r.update(model='large-v3',backend=backend,elapsed=time.monotonic()-start)
 return r
if __name__=='__main__':
 r=recognize(sys.argv[1]);print(r['backend'],r['elapsed'],r['text'][:250])
