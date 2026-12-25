"""Offline Reels library. One request on stdin, one response on stdout.

URLs, output names and version pairs are resolved here, never supplied by a
caption, an edited draft or a client. Only the separate Reels tree is writable.
"""
import contextlib
import datetime
import json
import math
import os
from pathlib import Path
import re
import sys
import uuid

import engine as e
from reels_suggest import parse_srt, propose


def require(ok, message="Sérült Reels-adatok. Az eddigi mentéseket megőriztem."):
    if not ok:
        raise ValueError(message)


def regular(file):
    require(not file.is_symlink() and file.is_file() and file.stat().st_nlink == 1
            and file.stat().st_size > 0, "Hiányzó vagy nem biztonságos helyi fájl.")
    return file


def read_json(path):
    require(regular(path).stat().st_size < 4_000_000)
    return json.loads(path.read_text(encoding="utf-8"))


def stamp(path):
    s = regular(path).stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def subdir(path, name):
    folder = e.child(path, name)
    folder.mkdir(mode=0o700, exist_ok=True)
    require(folder.is_dir() and not folder.is_symlink())
    return folder


def sources(folder, version, legacy, verify):
    if legacy:
        final = e.child(folder, f"Final-v{version}/Haul-v{version}-4K60.mp4")
        preview = e.child(folder, f"04-Elozetes/Szimi-Haul-v{version}.mp4")
        for video in [final, preview]:
            sub = e.child(folder, video.with_suffix(".hu.srt").relative_to(folder))
            if video.exists() and sub.exists():
                return regular(video), regular(sub), video == preview
        raise ValueError("Ehhez a verzióhoz még nincs együtt videó és magyar felirat. Válassz másik videóverziót az Előzetes lapon.")
    state = e.load(folder)
    revisions = {r["id"]:r for r in state["revisions"]}
    require(len(revisions) == len(state["revisions"]))
    rev = revisions.get(version)
    require(rev and state.get("activeRevision") == version, "A videóverzió megváltozott. Nyisd meg újra a Reelst.")
    files = []
    for kind in ("technicalPreview", "draftSubtitle"):
        matches = [a for a in rev["artifacts"] if a["kind"] == kind and a.get("verified") is True]
        require(len(matches) == 1, "Előbb készíts magyar feliratos előzetest a Feldolgozás lapon.")
        item = matches[0]
        is_film = kind == "technicalPreview"
        suffix = "mp4" if is_film else r"hu\.srt"
        match = re.fullmatch(r"revisions/v([1-9][0-9]*)-[0-9a-f]{8}/technical-preview\."+suffix, item["path"])
        require(match, "Csak a kiválasztott vágásból készíthető részlet.")
        origin = int(match[1])
        require(origin == version or (is_film and origin < version))
        # A corrected caption can refer to an ancestor's video only when
        # each step of the parent chain carries the same verified artifact.
        cursor = rev
        while origin != cursor["id"]:
            parent = revisions.get(cursor.get("parent"))
            require(parent and origin <= parent["id"] < cursor["id"] and item in parent["artifacts"])
            cursor = parent
        path = regular(e.child(folder, item["path"]))
        require(path.stat().st_size == item["size"] and (not verify or e.digest(path) == item["sha256"]),
                "A helyi előzetes megváltozott. Ellenőrizd a kiválasztott vágást.")
        files.append(path)
    return *files, True


def initial(text, duration, chapters, blocked):
    clips = []
    for suggestion in propose(text, duration, chapters=chapters, blocked=blocked, limit=3):
        clips.append(dict(id=uuid.uuid4().hex, title=suggestion["coverTitle"],
                          caption=suggestion["caption"], reason=suggestion["reason"],
                          startMs=suggestion["startMs"], endMs=suggestion["endMs"],
                          burn=True, layout="fit", archived=False))
    return clips


def check_clips(clips, duration):
    require(isinstance(clips, list) and len(clips) <= 200)
    seen = set()
    for c in clips:
        require(isinstance(c, dict) and set(c) == {"id","title","caption","reason","startMs","endMs","layout","burn","archived"})
        require(re.fullmatch("[a-f0-9]{32}", c["id"]) and c["id"] not in seen)
        seen.add(c["id"])
        require(c["layout"] in ("fit", "crop") and type(c["burn"]) is bool and type(c["archived"]) is bool)
        require(all(isinstance(c[k], str) and len(c[k]) <= n and "\0" not in c[k]
                    for k,n in (("title",150),("caption",2200),("reason",500))),
                "Legfeljebb 150 karakteres címet és 2200 karakteres kísérőszöveget használj.")
        a, b = c["startMs"], c["endMs"]
        require(type(a) is int and type(b) is int and 0 <= a < b <= duration and 3000 <= b-a <= 90000,
                "A részlet 3–90 másodperc lehet a videó határain belül.")
    return seen


def signature(clip):
    return e.fingerprint({k:v for k,v in clip.items() if k not in ("archived","reason")})


EXPORT_FILES = ("reel.mp4", "reel.hu.srt", "szoveg.txt", "cover.jpg")


def export_notes(clip, technical):
    return ("HELYI PRÓBA\n\n" if technical else "") + clip["title"].strip()+"\n\n"+clip["caption"].strip()+"\n"


def verify_export(output, data):
    # macOS can attach metadata *after* export, changing only ctime. Avoid
    # rereading every video on every save. Check the content on ctime drift.
    schema = data.get("schema", 1)
    require(type(schema) is int and schema in (1, 2) and type(data["technical"]) is bool)
    marks = data["marks"]
    paths = [e.child(output, name) for name in EXPORT_FILES]
    require(isinstance(marks, list) and len(marks) == (3 if schema == 1 else 4))
    if schema == 1:
        # Legacy manifests did not include hashes or track the cover. The
        # only file we can independently reconstruct is the UTF-8 post text.
        regular(paths[-1])
    else:
        hashes = data["sha256"]
        require(isinstance(hashes, list) and len(hashes) == len(marks))
        require(all(re.fullmatch("[0-9a-f]{64}", h) for h in hashes))
    for i, saved in enumerate(marks):
        path = paths[i]
        actual = stamp(path)
        if saved == actual:
            continue
        require(isinstance(saved, list) and len(saved) == 5 and saved[:4] == actual[:4])
        if schema == 1:
            require(i == 2)
            payload = export_notes(data["clip"], data["technical"]).encode("utf-8")
            require(actual[2] == len(payload) and path.read_bytes() == payload)
        else:
            require(e.digest(path) == hashes[i])
        require(stamp(path) == actual)


def record_export(movie, srt, folder, technical, clip, expected, report):
    from reels_render import render
    output = e.child(folder, uuid.uuid4().hex)
    e.storage_check(folder, 250_000_000 + (clip["endMs"]-clip["startMs"])*4000)
    info = render(movie, srt, output, clip["startMs"], clip["endMs"],
                  layout=clip["layout"], burn=clip["burn"], technical=technical,
                  progress=report)
    require(expected == [stamp(movie),stamp(srt)], "A forrás megváltozott az export közben. A részletet nem jelöltem késznek.")
    notes = export_notes(clip, technical)
    with e.child(output, "szoveg.txt").open("x", encoding="utf-8") as file:
        file.write(notes)
    paths = [e.child(output, name) for name in EXPORT_FILES]
    before = [stamp(p) for p in paths]
    hashes = [e.digest(p) for p in paths]
    marks = [stamp(p) for p in paths]
    require(all(a[:4] == b[:4] for a, b in zip(before, marks)))
    data = dict(schema=2, clip=clip, technical=technical, marks=marks, sha256=hashes, encoder=info["encoder"],
                seconds=round(info["seconds"], 2), created=datetime.datetime.now().strftime("%Y. %m. %d. %H:%M:%S"))
    e.atomic(e.child(output, "reels.json"), data)


def history(folder, clips, duration):
    current = {c["id"]:signature(c) for c in clips}
    rows, skipped = [], 0
    for output in folder.iterdir():
        if not re.fullmatch("[a-f0-9]{32}", output.name):
            continue
        try:
            require(not output.is_symlink() and output.is_dir())
            data = read_json(e.child(output, "reels.json"))
            clip = data["clip"]
            check_clips([clip], duration)
            verify_export(output, data)
            seconds = float(data["seconds"])
            require(math.isfinite(seconds) and seconds >= 0)
            rows.append(dict(id=output.name, clip=clip, current=current.get(clip["id"]) == signature(clip),
                             created=str(data["created"]), encoder=str(data["encoder"]),
                             seconds=seconds, path=str(output/"reel.mp4")))
        except (ValueError, KeyError, TypeError, OSError, OverflowError):
            skipped += 1
    return sorted(rows, key=lambda x:x["created"], reverse=True), skipped


def source_identity(group, prefix, movie, srt, relative, marks, text):
    """Keep the original folder key across Finder-only metadata changes.

    A new inode, mtime, length, path, or subtitle text still isolates edits.
    For a ctime-only change compare both files byte-for-byte by digest before
    following the previous key. Never accept a folder path from the cache.
    """
    subkey = e.fingerprint(text)
    observed = e.fingerprint([relative, marks, subkey])
    stable = e.fingerprint([prefix, relative, [m[:4] for m in marks], subkey])
    cache = e.child(group, f".forras-{stable}.json")
    entry = read_json(cache) if cache.exists() else {}
    require(isinstance(entry, dict))
    if entry:
        require(entry.get("stable") == stable and all(isinstance(entry.get(k), str)
                and re.fullmatch("[a-f0-9]{64}", entry[k]) for k in ("observed","identity","data")))
        if entry["observed"] == observed:
            return entry["identity"]
    data = e.fingerprint([e.digest(movie), e.digest(srt)])
    require(marks == [stamp(movie), stamp(srt)], "A videó vagy a felirat megváltozott. Nyisd meg újra a Reelst.")
    identity = observed
    if entry and entry["data"] == data:
        prior = e.child(group, prefix+entry["identity"][:16])
        if prior.is_dir() and e.child(prior, "reszletek.json").exists():
            identity = entry["identity"]
    e.atomic(cache, dict(stable=stable, observed=observed, identity=identity, data=data))
    return identity


def run(base, reference, req, report=None):
    project, version, legacy, action = (req[k] for k in ("project","version","legacy","action"))
    require(type(legacy) is bool and type(version) is int and version > 0 and action in ("load","save","export"))
    root = e.project(reference if legacy else base, project)
    require(root.is_dir(), "A kiválasztott projekt nem található.")
    with contextlib.ExitStack() as stack:
        if not legacy:
            stack.enter_context(e.lock(root))
        movie, srt, technical = sources(root, version, legacy, action != "save")
        marks = [stamp(movie), stamp(srt)]
        require(marks[1][2] <= 5_000_000)
        text = srt.read_text(encoding="utf-8-sig")
        library = subdir(base.resolve().parent, "Reels")
        group = subdir(library, ("Haul-" if legacy else "Studio-")+project)
        prefix = f"v{version}-{'proba' if technical else 'film'}-"
        with e.lock(group):
            identity = source_identity(group, prefix, movie, srt, str(movie.relative_to(root)), marks, text)
        folder = subdir(group, prefix+identity[:16])
        stack.enter_context(e.lock(folder))
        db = e.child(folder, "reszletek.json")
        if action != "load":
            require(req["identity"] == identity and db.exists(), "A forrás megváltozott. A korábbi mappa megmaradt. Nyisd meg újra a Reelst.")
        if not db.exists():
            duration = int(round(1000*float(e.probe(movie)["format"]["duration"])))
            require(3000 <= duration <= 86_400_000, "Legalább három másodpercnyi vágott videó kell.")
            cues = parse_srt(text, duration)
            clips = initial(text, duration, req.get("chapters", []), req.get("blocked", []))
            check_clips(clips, duration)
            require(marks == [stamp(movie),stamp(srt)])
            e.atomic(db, dict(schema=1, identity=identity, durationMs=duration, generation=1, clips=clips))
        state = read_json(db)
        require(state["schema"] == 1 and state["identity"] == identity)
        duration = state["durationMs"]
        old_ids = check_clips(state["clips"], duration)
        cues = parse_srt(text, duration)
        require(cues, "Nem találtam használható magyar feliratot.")
        if action != "load":
            require(state["generation"] == req["generation"], "Másik ablakban változott a lista. A mentett változatot megőriztem.")
            clips = req["clips"]
            require(old_ids <= check_clips(clips, duration), "Egy részlet eltűnne a mentésből. Használd az archiválást.")
            if action == "export":
                clip = next((c for c in clips if c["id"] == req["selected"] and not c["archived"]), None)
                require(clip and clip["title"].strip(), "Adj címet a kijelölt részletnek.")
                require(any(a < clip["endMs"] and b > clip["startMs"] for a,b,_ in cues), "Jelölj ki legalább egy feliratos mondatot.")
                record_export(movie, srt, folder, technical, clip, marks, report)
            require(marks == [stamp(movie), stamp(srt)], "A forrás megváltozott. Nyisd meg újra a Reelst.")
            state.update(generation=state["generation"]+1, clips=clips)
            e.atomic(db, state)
        exports, skipped = history(folder, state["clips"], duration)
        return dict(**state, movie=str(movie), technical=technical, folder=str(folder),
                    library=str(library), exports=exports, skipped=skipped,
                    cues=[dict(startMs=a,endMs=b,text=t) for a,b,t in cues])


def main():
    os.umask(0o077)
    previous = -1
    def report(value):
        nonlocal previous
        percent = min(99,max(0,int(value*100)))
        if percent > previous:
            previous = percent
            print(percent, file=sys.stderr, flush=True)
    try:
        result = run(Path(sys.argv[1]), e.ROOT/"Videok", json.load(sys.stdin), report)
    except BlockingIOError:
        result = {"error":"A projekt éppen dolgozik. Próbáld újra a művelet befejezése után."}
    except ValueError as exc:
        result = {"error": str(exc)[:280] or "A videó vagy a felirat nem olvasható."}
    except Exception:
        result = {"error":"Nem sikerült befejezni a műveletet. Ellenőrizd a helyi videót, a feliratot és a szabad helyet."}
    print(json.dumps(result,ensure_ascii=False))


if __name__ == "__main__":
    main()
