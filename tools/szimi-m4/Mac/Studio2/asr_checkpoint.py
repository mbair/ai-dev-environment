"""Private, immutable, content-verified checkpoints for successful local ASR."""
import importlib.metadata
import json
import math
import shutil
import sys
import uuid
import engine as e

FILES=("transcript.json","mlx.json","metal.json")

def profile():
    def version(name):
        try:return importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:return None
    return dict(schema=1,language="hu",wordTimestamps=True,python=sys.version,
        packages={n:version(n) for n in ("mlx","mlx-whisper","numpy","tiktoken")},
        script=e.digest(e.ROOT/"Mac/mlx_job.py"),ffmpeg=e.digest(e.BIN/"ffmpeg"),
        model={name:e.digest(e.ROOT/".local/model"/name) for name in ("config.json","weights.npz")})

def valid(folder):
    for name in FILES:
        path=folder/name
        if path.is_symlink() or not path.is_file():raise ValueError("Hiányos átirat-ellenőrzőpont.")
    t=json.loads((folder/"transcript.json").read_text())
    m=json.loads((folder/"mlx.json").read_text())
    g=json.loads((folder/"metal.json").read_text())
    duration=float(m["media_s"])
    if not math.isfinite(duration) or duration<=0 or m["model"]!="large-v3" or not str(m["device"]).startswith("Device(gpu") or not g.get("metal"):
        raise ValueError("Érvénytelen helyi MLX mérés.")
    if not isinstance(t["text"],str) or not t["text"].strip() or not isinstance(t["segments"],list) or not t["segments"]:
        raise ValueError("Üres átirat.")
    prev=-1.
    for seg in t["segments"]:
        a,b=float(seg["start"]),float(seg["end"])
        if not math.isfinite(a) or not math.isfinite(b) or not 0<=a<=b<=duration+2 or a<prev or not isinstance(seg["text"],str):
            raise ValueError("Hibás forrásidő az átiratban.")
        prev=a
    return t

def find(p,base,key):
    if not base.exists():return None
    for folder in sorted(base.iterdir(),reverse=True):
        if not folder.name.startswith("run-") or folder.is_symlink() or not folder.is_dir():continue
        try:
            manifest=e.child(p,folder.relative_to(p)/"manifest.json")
            m=json.loads(manifest.read_text())
            if m["key"]!=key or set(m["files"])!=set(FILES):continue
            if any(e.digest(e.child(p,folder.relative_to(p)/name))!=m["files"][name] for name in FILES):continue
            valid(folder)
            return folder
        except (OSError,ValueError,KeyError,TypeError,OverflowError):continue
    return None

def transcribe(p,source,destination,runner,source_hash=None):
    """Reuse only a fully completed matching model/input checkpoint, never edited SRT."""
    actual=e.digest(source)
    if source_hash is not None and actual!=source_hash:raise ValueError("A beszédfelismerés forráshangja megváltozott.")
    key=e.fingerprint(dict(source=actual,profile=profile()))
    base=e.child(p,"work/asr-cache/"+key)
    base.mkdir(parents=True,exist_ok=True)
    found=find(p,base,key)
    if found:
        for name in FILES:
            with (found/name).open("rb") as src,(destination/name).open("xb") as dst:shutil.copyfileobj(src,dst)
        expected=json.loads((found/"manifest.json").read_text())["files"]
        if any(e.digest(destination/name)!=expected[name] for name in FILES) or e.digest(source)!=actual:
            raise ValueError("Az átirat ellenőrzőpontjának másolása során megváltozott egy fájl.")
        return valid(destination),True
    runner()
    t=valid(destination)
    if e.digest(source)!=actual:raise ValueError("A beszédfelismerés során megváltozott a forráshang.")
    folder=e.child(p,base.relative_to(p)/("run-"+uuid.uuid4().hex))
    folder.mkdir()
    for name in FILES:
        shutil.copyfile(destination/name,folder/name)
    hashes={name:e.digest(folder/name) for name in FILES}
    valid(folder)
    e.atomic(folder/"manifest.json",dict(key=key,files=hashes))
    return t,False
