"""Install a verified, locally built Studio 2 candidate. No launch, network or deletion.

The default mode checks only. The caller must explicitly select an archive version.
Run on the Mac from its own Studio root after checking the release gates.
"""
import argparse
import ctypes
import fcntl
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from contextlib import contextmanager

from verify_dock import APP, ARCHIVE, PARTS, PREVIEW, check_bundle


def require(ok, message):
    if not ok:
        raise ValueError(message)


def regular(file):
    mode = file.lstat()
    require(stat.S_ISREG(mode.st_mode) and mode.st_nlink == 1, "Nem önálló helyi fájl.")
    return mode.st_size


def archive_for(dev, version):
    require(isinstance(version, str) and re.fullmatch(r"[0-9]{14}", version), "Hibás verzió.")
    archive = dev / f"Szimi Studio 2-Dock-{version}.zip"
    require(0 < regular(archive) <= 128 * 1024**2, "Az archívum mérete hibás.")
    members = {f"{APP.name}/Contents/{p}" for p in PARTS}
    dirs = {str(d) + "/" for path in members for d in Path(path).parents if str(d) != "."}
    with zipfile.ZipFile(archive) as z:
        seen = set()
        for item in z.infolist():
            name = item.filename
            kind = stat.S_IFMT(item.external_attr >> 16)
            require(name not in seen and item.orig_filename == name, "Ismétlődő vagy hibás archívumnév.")
            seen.add(name)
            if name in dirs:
                require(kind in (0, stat.S_IFDIR) and item.file_size == 0, "Hibás mappabejegyzés.")
            else:
                require(name in members and kind in (0, stat.S_IFREG) and 0 < item.file_size <= 96*1024**2,
                        "Váratlan fájl a Studio csomagjában.")
        require(members <= seen and z.testzip() is None, "Hiányos vagy sérült csomag.")
    return archive


def app_version(path):
    require(path.is_dir() and not path.is_symlink(), "Az alkalmazás mappája nem ellenőrizhető.")
    info = path / "Contents" / "Info.plist"
    expected = {"Contents/" + part for part in PARTS}
    allowed_dirs = {str(d) for part in expected for d in Path(part).parents}
    found = set()
    for entry in path.rglob("*"):
        rel = str(entry.relative_to(path))
        require(not entry.is_symlink(), "Hivatkozás van az alkalmazásban.")
        if entry.is_dir():
            require(rel in allowed_dirs, "Váratlan mappa az alkalmazásban.")
        else:
            require(rel in expected and regular(entry) > 0, "Váratlan fájl az alkalmazásban.")
            found.add(rel)
    require(found == expected and os.access(path / "Contents/MacOS/Studio2", os.X_OK),
            "Hiányos vagy nem futtatható alkalmazás.")
    meta = plistlib.loads(info.read_bytes())
    require(isinstance(meta, dict) and meta.get("CFBundleIdentifier") == PREVIEW
            and meta.get("CFBundleExecutable") == "Studio2" and meta.get("CFBundlePackageType") == "APPL",
            "Csak a Szimi Studio 2 fejlesztői példánya frissíthető.")
    version = meta.get("CFBundleVersion")
    require(isinstance(version, str) and re.fullmatch(r"[0-9]{14}", version), "Ismeretlen kiadás.")
    return version


def verify_existing(dev, target, version):
    require(app_version(target) == version, "Időközben változott az alkalmazás.")
    archive_for(dev, version)
    check_bundle(dev, target, version=version)


def check_jobs(projects):
    # A worker can survive a closed window. Inspect both its journal and the
    # project state to catch queued work and interrupted transfers.
    for directory in projects.iterdir():
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:-[a-f0-9]{8})?", directory.name):
            continue
        path = directory / "state.json"
        require(not directory.is_symlink() and regular(path) > 0, "Nem ellenőrizhető projekt.")
        record = json.loads(path.read_bytes())
        require(isinstance(record, dict) and record.get("schema") == 1 and
                record.get("id") == directory.name and isinstance(record.get("jobs"), list),
                "Ismeretlen projektállapot.")
        for job in record["jobs"]:
            require(isinstance(job, dict) and job.get("status") in ("succeeded", "failed", "interrupted", "cancelled"),
                    "Futó vagy ellenőrzésre váró feladat van a projektben.")
    queue = projects / ".dispatch"
    require(not queue.is_symlink(), "A munkasor helye eltér.")
    if queue.exists():
        for directory in queue.iterdir():
            if not re.fullmatch(r"[a-f0-9]{32}", directory.name):
                continue
            status = directory / "status.json"
            require(not directory.is_symlink() and regular(status) > 0, "Hiányos munkasor.")
            record = json.loads(status.read_bytes())
            require(isinstance(record, dict) and record.get("phase") in ("succeeded", "failed", "interrupted"),
                    "A munkasor nem üres. Előbb ellenőrizd a függő feladatokat.")


def check_processes():
    result = subprocess.run(["/bin/ps", "-ax", "-o", "comm="], check=True,
                            stdout=subprocess.PIPE, timeout=10)
    names = {Path(os.fsdecode(line).strip()).name for line in result.stdout.splitlines()}
    require(names and not names.intersection({"Studio2", "SzimiStudio"}),
            "A Studio még nyitva van, vagy nem ellenőrizhető a futása. Mentsd a munkát és lépj ki.")


@contextmanager
def worker_guard(projects):
    lock = projects / ".studio-worker.lock"
    fd = os.open(lock, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "A háttérfolyamat zárolása nem ellenőrizhető.")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("A háttérfolyamat dolgozik. Az alkalmazás megmaradt.") from exc
        yield
    finally:
        os.close(fd)


def exchange(left, right):
    """Darwin RENAME_SWAP exchanges existing directories in one operation."""
    function = ctypes.CDLL(None, use_errno=True).renamex_np
    function.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    function.restype = ctypes.c_int
    if function(os.fsencode(left), os.fsencode(right), 0x00000002) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def unpack(archive, directory):
    subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(directory)],
                   check=True, timeout=60, capture_output=True)


def identity(path):
    info = path.lstat()
    return info.st_dev, info.st_ino


def swap_verified(dev, projects, candidate, old, target, *, installing):
    previous, current = identity(APP), identity(candidate)
    require(previous[0] == current[0], "A frissítéshez azonos kötet kell.")
    verify_existing(dev, APP, old)
    verify_existing(dev, candidate, target)
    if installing:
        require(latest(dev) == target, "A csere előtt újabb csomag készült.")
    check_jobs(projects)
    check_processes()
    require(previous == identity(APP) and current == identity(candidate), "A csere helye megváltozott.")
    exchange(APP, candidate)
    try:
        require(identity(APP) == current and identity(candidate) == previous, "Hibás alkalmazáscsere.")
        verify_existing(dev, APP, target)
        verify_existing(dev, candidate, old)
    except BaseException:
        require(identity(APP) == current and identity(candidate) == previous,
                "Külső változás történt. A megőrzött példányok kézi ellenőrzést igényelnek.")
        exchange(APP, candidate)
        verify_existing(dev, APP, old)
        raise
    return target, candidate


def latest(dev):
    return max(ARCHIVE.fullmatch(p.name).group(1) for p in dev.glob("Szimi Studio 2-Dock-*.zip")
               if ARCHIVE.fullmatch(p.name))


def update(dev, version, *, install=False, restore_from=None):
    require(sys.platform == "darwin", "A frissítéshez a helyi Mac szükséges.")
    require(not (install and restore_from is not None), "Egyszerre csak egy művelet indítható.")
    dev = dev.resolve(strict=True)
    projects = dev / "projects"
    require(projects.is_dir() and not projects.is_symlink(), "Hiányzik a helyi projektmappa.")
    with worker_guard(projects):
        check_jobs(projects)
        old = app_version(APP)
        verify_existing(dev, APP, old)
        archive = archive_for(dev, version)
        if restore_from is not None:
            # Only the backup for this exact pair, returned by a successful
            # install, can be used. Keep the displaced build for diagnosis.
            backup = Path(restore_from)
            prefix = f".studio-update-{version}-{old}-"
            require(version < old and backup.name == APP.name and not backup.is_symlink()
                    and not backup.parent.is_symlink() and backup.parent.name.startswith(prefix)
                    and backup.parent.resolve(strict=True).parent == dev,
                    "A mentés nem ehhez a verziópárhoz tartozik.")
            check_processes()
            return swap_verified(dev, projects, backup, old, version, installing=False)
        require(version == latest(dev) and version >= old, "A kiválasztott csomag nem a legfrissebb.")
        if old == version:
            return old, None
        check_processes()
        if not install:
            return old, None
        previous = identity(APP)
        require(previous[0] == dev.stat().st_dev, "A frissítéshez azonos kötet kell.")
        # Keep the entire old application intact here, alongside its separate
        # verified ZIP. No files are removed even if a check fails.
        backup = Path(tempfile.mkdtemp(prefix=f".studio-update-{old}-{version}-", dir=dev))
        candidate = backup / APP.name
        unpack(archive, backup)
        require(previous == identity(APP), "Az alkalmazás időközben változott.")
        return swap_verified(dev, projects, candidate, old, version, installing=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dev", type=Path)
    parser.add_argument("version", help="A Macen ellenőrzött kiadás 14 számjegyű azonosítója")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--install", action="store_true", help="Ellenőrzés után alkalmazáscsere")
    actions.add_argument("--restore-from", type=Path, help="A telepítéskor megőrzött alkalmazás útvonala")
    args = parser.parse_args()
    try:
        stamp, saved = update(args.dev, args.version, install=args.install, restore_from=args.restore_from)
        if saved:
            print(f"Telepítve: {stamp}. A korábbi példány megmaradt itt: {saved}")
        elif stamp == args.version:
            print(f"A kért kiadás már telepítve van ({stamp}).")
        else:
            print(f"A telepített verzió {stamp}. A kért archívum ép. Csere és indítás nem történt.")
        return 0
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError,
            zipfile.BadZipFile, plistlib.InvalidFileException) as exc:
        print(f"A frissítés ellenőrzése sikertelen. {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
