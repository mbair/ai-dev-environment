"""One local, non-destructive portrait export from an already edited timeline."""
from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageFont
import engine as e
from reels_suggest import parse_srt

VT = "h264_videotoolbox"
CPU = "libx264"
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
WIDTH = 800
# Keep the foreground intact on a soft, darkened background. The overlay for a
# 16:9 film ends at y=1264. Captions sit below it, clear of right/bottom controls.
ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hu,Arial,56,&H00FFFFFF,&H00FFFFFF,&H00211228,&H70000000,-1,0,0,0,100,100,0,0,1,4,2,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _identity(path):
    stat = path.stat()
    if not path.is_file() or path.is_symlink() or stat.st_size <= 0:
        raise ValueError("A videó vagy a felirat hiányzik.")
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def _streams(path):
    tracks = e.probe(path)["streams"]
    video = [s for s in tracks if s["codec_type"] == "video"]
    audio = [s for s in tracks if s["codec_type"] == "audio"]
    if len(video) != 1 or len(audio) != 1:
        raise ValueError("A részlethez egy képsáv és egy hangsáv szükséges.")
    return video[0], audio[0]


def _duration_ms(stream):
    seconds = float(stream["duration"])
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("A videó hosszát nem sikerült ellenőrizni.")
    return round(seconds * 1000)


def _clip(text, duration, start, end):
    original = parse_srt(text,duration)
    result = [(max(a, start) - start, min(b, end) - start, t)
              for a, b, t in original if a < end and b > start]
    if not result:
        raise ValueError("A részletben nincs magyar felirat. Válassz beszédet tartalmazó szakaszt.")
    if any(len(t)>1024 for _,_,t in result) or len(result)>1000:
        raise ValueError("Túl sűrű vagy hosszú a részlet felirata. Ellenőrizd az SRT-t.")
    return result


def _srt(rows):
    return "\n\n".join(f"{i}\n{e.timestamp(a)} --> {e.timestamp(b)}\n{t}"
                       for i, (a, b, t) in enumerate(rows, 1)) + "\n"


def _pages(text, font):
    # ASS interprets overrides even in otherwise plain text. Substitute visible
    # glyphs in the burned layer only, leaving the editable SRT untouched.
    safe = text.translate(str.maketrans({"\\": "＼", "{": "｛", "}": "｝"}))
    lines = []
    line = ""
    for word in safe.split():
        candidate = (line + " " + word).lstrip()
        if font.getlength(candidate) <= WIDTH:
            line = candidate
            continue
        if line:
            lines.append(line)
        line = ""
        for letter in word:
            if line and font.getlength(line+letter)>WIDTH:
                lines.append(line)
                line = ""
            line += letter
    if line:lines.append(line)
    # Don't flash a final orphan word on screen. For three lines, give the
    # last two lines their own time together if the last line is shorter.
    pages = []
    while lines:
        count=1 if len(lines)==3 and len(lines[-1])<len(lines[0]) else 2
        page=lines[:count]
        lines=lines[count:]
        if len(page)==2:
            first,second=page
            while " " in first:
                rest,word=first.rsplit(" ",1)
                longer=word+" "+second
                if (font.getlength(longer)>WIDTH or
                    abs(len(rest)-len(longer))>=abs(len(first)-len(second))):break
                first,second=rest,longer
            page=[first,second]
        pages.append(page)
    return pages


def _clock(ticks):
    hours, ticks = divmod(ticks, 360000)
    minutes, ticks = divmod(ticks, 6000)
    sec, hundredths = divmod(ticks, 100)
    return f"{hours}:{minutes:02}:{sec:02}.{hundredths:02}"


def _ass(rows):
    font = ImageFont.truetype(FONT, 56)
    script = [ASS]
    for a, b, text in rows:
        pages = _pages(text, font)
        # Within a single long SRT cue there are no word timestamps. Split
        # only the on-screen line groups in proportion to the displayed text.
        weights = [sum(map(len, page)) for page in pages]
        total, consumed = sum(weights), 0
        start = (a+5)//10
        for page, count in zip(pages, weights):
            consumed += count
            stop = (a+round((b-a)*consumed/total)+5)//10
            if stop > start:
                caption = r"\N".join(page)
                script.append(f"Dialogue: 0,{_clock(start)},{_clock(stop)},Hu,,0,0,0,," +
                              r"{\pos(500,1390)}" + caption + "\n")
            start = stop
    if len(script) == 1:
        raise ValueError("A részlet túl rövid a felirat beégetéséhez.")
    return "".join(script)


def _graph(layout, burn, technical):
    base = "[0:v:0]fps=30,format=yuv420p,"
    if layout == "fit":
        base += ("split=2[back][front];"
                 "[back]scale=180:320:force_original_aspect_ratio=increase:force_divisible_by=2,"
                 "crop=180:320,gblur=sigma=8,eq=brightness=-0.16:saturation=0.78,"
                 "scale=1080:1920,setsar=1[soft];"
                 "[front]scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2:"
                 "flags=lanczos,setsar=1[scene];"
                 "[soft][scene]overlay=(W-w)/2:(H-h)/2:shortest=1")
    else:
        base += ("crop=w='min(iw,ih*9/16)':h='min(ih,iw*16/9)',"
                 "scale=1080:1920:flags=lanczos,setsar=1")
    if burn:
        base += ",ass=caption.ass"
    if technical:
        base += (f",drawtext=text='TECHNIKAI PRÓBA':fontfile='{FONT}':"
                 "fontsize=38:fontcolor=white:box=1:boxcolor=black@0.68:"
                 "boxborderw=14:x=(w-text_w)/2:y=310")
    return base + ",format=yuv420p[v]"


def _encode(source, stage, target, start, duration, graph, encoder, report):
    options = (["-allow_sw","0","-b:v","14M"] if encoder == VT else
               ["-crf","18","-preset","veryfast","-threads:v","4"])
    args = [e.BIN/"ffmpeg","-nostdin","-hide_banner","-loglevel","warning","-nostats",
            "-n","-xerror","-progress","pipe:1","-ss",f"{start/1000:.3f}",
            "-i",source,"-t",f"{duration/1000:.3f}",
            "-filter_complex",graph,"-map","[v]","-map","0:a:0",
            "-map_metadata","-1","-map_chapters","-1","-c:v",encoder,*options,
            "-profile:v","high","-pix_fmt","yuv420p","-g","60",
            "-af",f"afade=t=in:d=0.02,afade=t=out:st={(duration-30)/1000:.3f}:d=0.03",
            "-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",target]
    with tempfile.TemporaryFile(dir=stage) as err:
        with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=err,cwd=stage) as worker:
            try:
                for line in worker.stdout:
                    if line.startswith(b"out_time_us="):
                        value=line.partition(b"=")[2].strip()
                        if value.isdigit():
                            report(0.06 + 0.80*min(1.0,int(value)/(duration*1000)))
                rc=worker.wait()
            except BaseException:
                worker.kill()
                raise
        err.seek(0)
        log=err.read().decode(errors="replace").lower()
        if rc:
            if encoder == VT and any(m in log for m in (
                "cannot create compression session", "unknown encoder 'h264_videotoolbox'",
                "error creating compression session", "hardware encoder may be busy",
                "cannot open videotoolbox")):
                return False
            raise RuntimeError("Az álló videó kódolása sikertelen. Ellenőrizd a forrásokat és a szabad helyet.")
        if "error opening filters" in log or "failed to find any fallback" in log:
            raise RuntimeError("A felirat nem jeleníthető meg a kiválasztott betűkészlettel.")
    return True


def _verify(target, duration):
    v,a = _streams(target)
    if (v["codec_name"] != "h264" or v["pix_fmt"] != "yuv420p" or
        (v["width"],v["height"],v["avg_frame_rate"]) != (1080,1920,"30/1") or
        a["codec_name"] != "aac" or int(a["sample_rate"]) != 48000 or a["channels"] != 2 or
        abs(int(v["nb_frames"])-duration*.03) > 1 or
        any(abs(_duration_ms(t)-duration)>60 or abs(float(t.get("start_time",0)))>.04 for t in (a,v)) or
        abs(_duration_ms(a)-_duration_ms(v))>50):
        raise ValueError("Az álló videó képe, hangja vagy hossza eltér az elvárttól.")
    e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-xerror","-i",target,"-map","0:v:0",
               "-map","0:a:0","-f","null","-"], capture_output=True, timeout=180)


def render(source:Path, subtitle:Path, folder:Path, start_ms:int,end_ms:int, *,
           layout="fit", burn=True, technical=False, encoder="auto",progress=None) -> dict:
    """Render into a *new* leaf of an existing, trusted private output directory."""
    begin=time.monotonic()
    if (type(start_ms) is not int or type(end_ms) is not int or start_ms<0
            or not 3000<=end_ms-start_ms<=90000 or layout not in ("fit","crop")
            or type(burn) is not bool or type(technical) is not bool or encoder not in ("auto",VT,CPU)):
        raise ValueError("Érvénytelen részlet vagy exportbeállítás. A hossz 3–90 másodperc lehet.")
    source,subtitle,folder=(Path(x).absolute() for x in (source,subtitle,folder))
    if not folder.parent.is_dir() or folder.parent.is_symlink() or os.path.lexists(folder):
        raise ValueError("Az exporthoz új mappanév és elérhető célmappa szükséges.")
    identity=(_identity(source),_identity(subtitle))
    if subtitle.stat().st_size>5_000_000:
        raise ValueError("A feliratfájl túl nagy.")
    v,a=_streams(source)
    duration=end_ms-start_ms
    length=_duration_ms(v)
    if end_ms>length+40 or end_ms>_duration_ms(a)+60:
        raise ValueError("A részlet vége túlnyúlik a felvételen.")
    if (v.get("color_transfer") in ("smpte2084","arib-std-b67") or
        v.get("sample_aspect_ratio") not in (None,"1:1","N/A") or
        any(float(x.get("rotation",0))%360 for x in v.get("side_data_list",[]))):
        raise ValueError("A rövid videóhoz normál színterű, álló vagy fekvő, elforgatás nélküli kész videó kell.")
    rows=_clip(subtitle.read_text(encoding="utf-8-sig"),length,start_ms,end_ms)
    e.storage_check(folder.parent,256_000_000 + duration*4000)
    last=-1.
    def report(value):
        nonlocal last
        if progress and value>last:
            progress(value)
            last=value
    report(0.04)
    with tempfile.TemporaryDirectory(prefix=".portrait-",dir=folder.parent) as tmp:
        stage=Path(tmp)
        package=stage/"result"
        package.mkdir(mode=0o700)
        out=package/"reel.mp4"
        srt=package/"reel.hu.srt"
        srt.write_text(_srt(rows),encoding="utf-8")
        if burn:
            (stage/"caption.ass").write_text(_ass(rows),encoding="utf-8")
        graph=_graph(layout,burn,technical)
        used=CPU if encoder==CPU else VT
        attempt=stage/(used+".mp4")
        if not _encode(source,stage,attempt,start_ms,duration,graph,used,report):
            if encoder != "auto":
                raise RuntimeError("A VideoToolbox kódoló jelenleg nem érhető el.")
            used=CPU
            attempt=stage/(used+".mp4")
            _encode(source,stage,attempt,start_ms,duration,graph,used,report)
        attempt.rename(out)
        report(.88)
        _verify(out,duration)
        if parse_srt(srt.read_text(),duration)!=rows:
            raise ValueError("A magyar felirat időzítése megváltozott.")
        report(.97)
        cover=package/"cover.jpg"
        e.command([e.BIN/"ffmpeg","-nostdin","-v","error","-n","-ss",f"{duration/2000:.3f}",
                   "-i",out,"-frames:v","1","-q:v","2",cover],capture_output=True,timeout=30)
        with Image.open(cover) as image:
            if image.size!=(1080,1920):raise ValueError("A borítókép mérete hibás.")
            image.verify()
        if identity!=(_identity(source),_identity(subtitle)):
            raise ValueError("A forrás megváltozott az export közben.")
        if os.path.lexists(folder):
            raise FileExistsError("A célmappa időközben létrejött.")
        if sys.platform=="darwin":
            e._install_copy(package,folder) # atomic RENAME_EXCL on the Mac
        else:
            package.rename(folder)
    report(1.)
    return dict(encoder=used,seconds=round(time.monotonic()-begin,3),durationMs=duration,
                captions=len(rows),technicalOnly=technical,bytes=(folder/"reel.mp4").stat().st_size)
