"""G9 H only. Read a preserved four-file reference without writing a baseline."""
import argparse
import json
from pathlib import Path
import engine as e
from review_brand import cues

# These names and numbers are test expectations, never project defaults.
FINAL = "Final-v5/Haul-v5-4K60"
PREVIEW = "04-Elozetes/Szimi-Haul-v5"
NAMES = [stem + ext for stem in (FINAL, PREVIEW) for ext in (".mp4", ".hu.srt")]

def identity(path):
    stat = path.stat()
    if not path.is_file() or path.is_symlink() or stat.st_size <= 0:
        raise ValueError("A referenciafájl hiányzik vagy nem önálló fájl.")
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns

def check(project, reference):
    rows = reference.get("files", [])
    if not isinstance(rows, list) or len(rows) != len(NAMES) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("A v5 ellenőrzéshez négy eredeti fájl lenyomata szükséges.")
    if project.is_symlink() or not project.is_dir():
        raise ValueError("Nem megfelelő a referenciaprojekt mappája.")
    paths = {name: e.child(project, name) for name in NAMES}
    before = {name: identity(path) for name, path in paths.items()}
    for name, path in paths.items():
        matches = [row for row in rows if row.get("name") == name]
        if len(matches) != 1 or matches[0].get("size") != before[name][2] or matches[0].get("sha256") != e.digest(path):
            raise ValueError("A fájl eltér az eredeti v5 referenciától. " + name)
    for stem in (FINAL, PREVIEW):
        streams = e.probe(paths[stem + ".mp4"])["streams"]
        video = [s for s in streams if s["codec_type"] == "video"]
        audio = [s for s in streams if s["codec_type"] == "audio"]
        if len(video) != 1 or len(audio) != 1:
            raise ValueError("Hiányzó vagy többszörös sáv.")
        v = video[0]
        if not all(abs(float(track["duration"]) - 1082.5) <= 0.05 for track in (v, audio[0])):
            raise ValueError("Eltér a képsáv vagy a hangsáv hossza.")
        if stem == FINAL and (v["width"],v["height"],v["codec_name"],v["avg_frame_rate"],int(v["nb_frames"])) != (3840,2160,"hevc","60/1",64950):
            raise ValueError("Eltér a 4K60 referencia formátuma vagy a képkockaszám.")
        entries = cues(paths[stem + ".hu.srt"].read_text(encoding="utf-8-sig"))
        if len(entries) != 378 or entries[-1][1] > 1082500 or any(not text.strip() for _,_,text in entries):
            raise ValueError("A magyar felirat nem illeszkedik a videóhoz.")
    if any(identity(path) != before[name] for name, path in paths.items()):
        raise ValueError("Az ellenőrzés közben megváltozott a referencia.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("reference",type=Path)
    args = parser.parse_args()
    check(args.project,json.loads(args.reference.read_text(encoding="utf-8")))
    print("G9 H OK · 4 SHA-256 · 64 950 képkocka · 4K60 · 1082,5 mp · 378 magyar felirat")
