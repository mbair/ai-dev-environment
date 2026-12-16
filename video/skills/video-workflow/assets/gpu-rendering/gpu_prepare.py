"""Reusable NVDEC -> CUDA resize -> approved color conversion -> NVENC tool.

Uses Python's standard library. See README.md before preparing a new camera setup.
"""
import argparse,json,os,shutil,subprocess,time
from pathlib import Path

def executable(value,name):
    found=value or os.environ.get('SZIMI_'+name.upper()) or shutil.which(name)
    if not found: raise RuntimeError(f'{name} not found: pass --{name} or set SZIMI_{name.upper()}')
    return str(Path(found).resolve())

def command(ffmpeg,source,output,*,resize_width,resize_height,rotation,crop_bottom=0,
            hdr=False,fps=60,start=0,duration=None,cq=20,preset='p2',overwrite=False):
    if resize_width<=0 or resize_height<=0 or resize_width%2 or resize_height%2:raise ValueError('GPU resize dimensions must be positive even integers')
    if not 0<=crop_bottom<1 or fps<=0:raise ValueError('Invalid crop or frame rate')
    turns={'none':'','clock':'transpose=clock,','cclock':'transpose=cclock,','180':'hflip,vflip,'}
    if rotation not in turns:raise ValueError('Choose an explicit physical rotation')
    fmt='p010le' if hdr else 'yuv420p'
    vf=f'scale_cuda={resize_width}:{resize_height}:format={fmt}:interp_algo=lanczos'
    if hdr or rotation!='none' or crop_bottom:
        vf+=f',hwdownload,format={fmt},'+turns[rotation]
        if crop_bottom:vf+=f'crop=iw:trunc(ih*{1-crop_bottom:.8f}/2)*2:0:0,'
        vf+=f'fps={fps}'
        if hdr:
            vf+=',zscale=primariesin=bt2020:transferin=arib-std-b67:matrixin=bt2020nc:rangein=tv:primaries=bt2020:transfer=linear:matrix=bt2020nc:npl=100,format=gbrpf32le,tonemap=tonemap=hable:desat=0,zscale=primaries=bt709:transfer=bt709:matrix=bt709:range=tv,format=yuv420p'
    args=[ffmpeg,'-y' if overwrite else '-n','-hide_banner','-loglevel','warning','-hwaccel','cuda','-hwaccel_output_format','cuda','-noautorotate','-display_rotation:v:0','0','-ss',str(start),'-i',str(source)]
    if duration is not None:args+=['-t',str(duration)]
    # This tool prepares picture-only media; program audio is separately synced.
    return args+['-vf',vf,'-an','-r',str(fps),'-fps_mode','cfr','-c:v','h264_nvenc','-preset',preset,'-rc','vbr','-cq',str(cq),'-b:v','0','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-progress',str(output)+'.progress','-nostats','-movflags','+faststart',str(output)]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--ffmpeg');p.add_argument('--ffprobe')
    p.add_argument('--resize-width',required=True,type=int);p.add_argument('--resize-height',required=True,type=int)
    p.add_argument('--rotation',required=True,choices=['none','clock','cclock','180'])
    p.add_argument('--crop-bottom',type=float,default=0);p.add_argument('--hdr-hlg',action='store_true')
    p.add_argument('--fps',type=int,default=60);p.add_argument('--start',type=float,default=0);p.add_argument('--duration',type=float)
    p.add_argument('--cq',type=int,default=20);p.add_argument('--preset',default='p2')
    p.add_argument('--overwrite',action='store_true');p.add_argument('--dry-run',action='store_true')
    a=p.parse_args();ff=executable(a.ffmpeg,'ffmpeg')
    fp=executable(a.ffprobe or str(Path(ff).with_name('ffprobe.exe' if os.name=='nt' else 'ffprobe')),'ffprobe')
    if a.input.resolve()==a.output.resolve():raise ValueError('Source and output must differ')
    meta=json.loads(subprocess.check_output([fp,'-v','error','-select_streams','v:0','-show_streams','-of','json',str(a.input)]))
    v=meta['streams'][0]
    if a.hdr_hlg and v.get('color_transfer')!='arib-std-b67':raise ValueError('HLG profile requested for a source not tagged HLG')
    if not a.hdr_hlg and v.get('color_transfer') in ['arib-std-b67','smpte2084']:raise ValueError('HDR input requires a verified conversion profile; PQ is not supported by this HLG profile')
    cmd=command(ff,a.input,a.output,resize_width=a.resize_width,resize_height=a.resize_height,rotation=a.rotation,crop_bottom=a.crop_bottom,hdr=a.hdr_hlg,fps=a.fps,start=a.start,duration=a.duration,cq=a.cq,preset=a.preset,overwrite=a.overwrite)
    if a.dry_run:
        print(json.dumps(dict(command=cmd,sourceMetadata=meta),ensure_ascii=False,indent=2));return
    a.output.parent.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    with Path(str(a.output)+'.log').open('w',encoding='utf-8') as log:
        result=subprocess.run(cmd,stderr=log)
    report=dict(command=cmd,sourceMetadata=meta,seconds=time.monotonic()-started,returncode=result.returncode,output=str(a.output))
    Path(str(a.output)+'.job.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    if result.returncode:raise RuntimeError('GPU preparation failed; see output .log and .job.json')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
