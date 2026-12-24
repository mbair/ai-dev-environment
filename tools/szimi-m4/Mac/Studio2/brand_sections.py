"""Frame-bounded, independently verified 4K trial sections. Audio is muxed once."""
import os
import uuid
import engine as e
from export_trial import cached, frame_info, packet_grid

SPAN = 600
VERSION = 1

def ranges(frames):
    if type(frames) is not int or frames < 1:
        raise ValueError("Érvénytelen képkockaszám.")
    start = 0
    while start < frames:
        end = min(start + SPAN, frames)
        if frames - end < 30:
            end = frames
        yield start, end
        start = end

def video_args(args, plan, start, end):
    from master_plan import filter_graph
    graph = args.index("-filter_complex") + 1
    result = list(args[:graph])
    result += [filter_graph(plan,window=(start,end)),
               "-map", "[final]", "-an", "-frames:v", str(end-start)]
    return result + args[args.index("-c:v"):]

def encode(p, folder, request, args, audio, target, progress, runner, parser):
    import time
    begin = time.monotonic()
    parts = []
    hits = 0
    for start, end in ranges(request["plan"]["frames"]):
        frames = end - start
        command = video_args(args, request["plan"], start, end)
        key = e.fingerprint(dict(request=request, version=VERSION, start=start, end=end,
                                 settings=command[command.index("-filter_complex")+1:]))
        cache = e.child(p, "work/brand-sections/"+key)
        cache.mkdir(parents=True, exist_ok=True)
        part = cached(cache,key,frames)
        if part is None:
            part = cache/("part-"+uuid.uuid4().hex+".mp4")
            def update(n,elapsed):
                progress(start+n,time.monotonic()-begin)
            runner([*command,part],folder/f"compose-{start}.log",frames,update,parser)
            frame_info(part,frames)
            packet_grid(part,frames)
            e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-xerror","-i",part,
                       "-map","0:v:0","-f","null","-"],capture_output=True)
            e.atomic(cache/"manifest.json",dict(key=key,frames=frames,file=part.name,sha256=e.digest(part)))
        else:
            hits += 1
        name = f"section-{len(parts):04d}.mp4"
        os.link(part,folder/name)
        parts.append(name)
        progress(end,time.monotonic()-begin)
    playlist = folder/"sections.txt"
    playlist.write_text("".join(f"file '{name}'\n" for name in parts))
    e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-f","concat","-safe","1",
               "-i",playlist,"-i",audio,"-map","0:v:0","-map","1:a:0","-c","copy",
               "-bsf:v","setts=pts=N*256:dts=N*256:duration=256:time_base=1/15360",
               "-tag:v","hvc1","-video_track_timescale","15360","-movflags","+faststart",target],
              capture_output=True)
    return dict(sections=len(parts),cachedSections=hits)
