"""Explicit offline fault injection on a fresh isolated copy of a technical trial."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import engine as e
import export_trial as export
from picture_timeline import frame_chunks

def prepare(base, ident):
    src = e.project(base, ident)
    original = e.load(src)
    rev = next(r for r in original["revisions"] if r["id"] == original["activeRevision"])
    if rev["plan"].get("kind") != "technical" or len(original["assets"]) != 1:
        raise ValueError("Egykamerás technikai próba szükséges.")
    chunks = list(frame_chunks(rev["plan"],60))
    if len(chunks) < 3 or rev["duration"] > 90:
        raise ValueError("Legalább három szakasz szükséges.")
    s = e.create(base, "TEST · 4K folytatás gomb")
    p = e.project(base,s["id"])
    s.update(assets=original["assets"],revisions=[rev],activeRevision=rev["id"])
    for item in s["assets"] + rev["artifacts"]:
        target = e.child(p,item["path"])
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(e.child(src,item["path"]),target)
        if e.digest(target)!=item["sha256"]: raise ValueError("Hibás másolat")
    shutil.copytree(e.child(src,"work/cache4k"),p/"work/cache4k",symlinks=True)
    e.save(p,s)
    result=subprocess.run([sys.executable,__file__,"interrupt",str(p)])
    if result.returncode!=73: raise RuntimeError("A megszakítás nem igazolt.")
    with e.lock(p):
        s=e.load(p)
        if not e.recover_jobs(p,s): raise RuntimeError("Nincs megszakított feladat.")
    print(p.name)

def interrupt(p):
    if p.name != e.load(p)["id"]: raise ValueError("Érvénytelen projekt")
    with e.lock(p):
        s=e.load(p)
        if s["jobs"] or s["title"]!="TEST · 4K folytatás gomb": raise ValueError("Csak új tesztprojekt.")
        original=export.render_chunk
        parts=[]
        def checked(*args, **kwargs):
            file,hit=original(*args, **kwargs)
            if not hit: raise RuntimeError("Hiányzó tesztgyorsítótár")
            parts.append(file)
            if len(parts)==2:
                # Substitute a new corrupt file, never modify an existing part.
                manifest=file.parent/"manifest.json"
                data=json.loads(manifest.read_text())
                bad=file.parent/"synthetic-corruption.mp4"
                with bad.open("xb") as f: f.write(b"truncated")
                data["file"]=bad.name
                e.atomic(manifest,data)
                os._exit(73)
            return file,hit
        export.render_chunk=checked
        export.render(p,s,s["activeRevision"])

if __name__=="__main__":
    if sys.argv[1]=="interrupt": interrupt(Path(sys.argv[2]))
    elif sys.argv[1]=="prepare": prepare(Path(sys.argv[2]),sys.argv[3])
    else: raise SystemExit(2)
