"""Read-only post-install checks. Never start, install, unpin or modify an app."""
import argparse
import plistlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

APP = Path("/Applications/Szimi Studio 2.app")
OLD = "hu.beautybyszimi.desktop"
PREVIEW = OLD + ".preview"
ARCHIVE = re.compile(r"Szimi Studio 2-Dock-([0-9]{14})[.]zip")
PARTS = ("Info.plist", "MacOS/Studio2", "Resources/SzimiStudio.icns",
         "Resources/StudioConfig.plist", "_CodeSignature/CodeResources")


def dock_issues(prefs, app=APP):
    """Match persistent shortcuts only, ignoring running and recent apps."""
    entries = prefs.get("persistent-apps") if isinstance(prefs, dict) else None
    if not isinstance(entries, list):
        return ["A Dock rögzített elemei nem olvashatók."]
    matches = extras = 0
    for tile in entries:
        data = tile.get("tile-data") if isinstance(tile, dict) else None
        if not isinstance(data, dict):
            continue
        bundle = str(data.get("bundle-identifier", ""))
        label = str(data.get("file-label", ""))
        file_data = data.get("file-data")
        raw = file_data.get("_CFURLString") if isinstance(file_data, dict) else None
        try:
            url = urlsplit(raw if isinstance(raw, str) else "")
            path = Path(unquote(url.path))
            local = url.scheme == "file" and url.netloc in ("", "localhost") and not url.query and not url.fragment
        except ValueError:
            local, path = False, Path()
        if bundle == PREVIEW and local and path == app:
            matches += 1
        elif (bundle in (OLD, PREVIEW) or bundle.startswith(OLD + ".development.")
              or label in ("Szimi Studio", "Szimi Studio 2") or path == app):
            extras += 1
    issues = []
    if matches != 1:
        issues.append(f"A telepített Szimi Studio 2 rögzített ikonjainak száma {matches}. Pontosan egy kell.")
    if extras:
        issues.append(f"További régi vagy eltérő Studio-ikon a Dockon ({extras}). A Szimi Studio 2 ikont használd.")
    return issues


def check_bundle(dev, app=APP, *, version=None):
    archives = sorted(p for p in dev.glob("Szimi Studio 2-Dock-*.zip") if ARCHIVE.fullmatch(p.name))
    if version is not None:
        archives = [p for p in archives if ARCHIVE.fullmatch(p.name).group(1) == version]
    if not archives:
        raise ValueError("Nincs ellenőrizhető Dock-archívum.")
    archive = archives[-1]
    if not archive.is_file() or archive.is_symlink():
        raise ValueError("Érvénytelen Dock-archívum.")
    expected = ARCHIVE.fullmatch(archive.name).group(1)
    if not app.is_dir() or app.is_symlink():
        raise ValueError("Az önálló Szimi Studio 2 alkalmazás hiányzik az Alkalmazások mappából.")
    contents = app / "Contents"
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    if not isinstance(info, dict) or info.get("CFBundleIdentifier") != PREVIEW:
        raise ValueError("Az alkalmazás azonosítója eltér.")
    if info.get("CFBundleVersion") != expected:
        raise ValueError(f"A telepített változat eltér a legfrissebb Dock-archívumtól ({expected}).")
    with zipfile.ZipFile(archive) as z:
        for part in PARTS:
            member = f"{APP.name}/Contents/{part}"
            path = contents / part
            if (not path.is_file() or path.is_symlink() or z.namelist().count(member) != 1
                    or z.getinfo(member).file_size != path.stat().st_size
                    or z.read(member) != path.read_bytes()):
                raise ValueError(f"Eltérés a Dock-archívumhoz képest ({part}).")
    config = plistlib.loads((contents / "Resources/StudioConfig.plist").read_bytes())
    if (not isinstance(config, dict) or config.get("projects") != str((dev / "projects").resolve())
            or not (dev / "projects").is_dir() or not isinstance(config.get("root"), str)
            or Path(config["root"]).resolve() != Path(__file__).resolve().parents[2]):
        raise ValueError("Eltérő Studio-gyökér vagy projektmappa.")
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)],
                   check=True, capture_output=True, timeout=30)
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dev", type=Path, help="A fejlesztői projektek és az archívumok közös mappája")
    args = parser.parse_args()
    try:
        version = check_bundle(args.dev)
        print(f"A telepített Szimi Studio 2 egyezik az archívummal ({version}). Az aláírás érvényes.", flush=True)
        raw = subprocess.check_output(["/usr/bin/defaults", "export", "com.apple.dock", "-"],
                                      stderr=subprocess.PIPE, timeout=10)
        issues = dock_issues(plistlib.loads(raw))
    except (OSError, ValueError, plistlib.InvalidFileException, zipfile.BadZipFile,
            subprocess.SubprocessError, RuntimeError) as exc:
        print(str(exc) if type(exc) is ValueError else "A telepítés vagy a Dock ellenőrzése sikertelen.", file=sys.stderr)
        return 1
    for issue in issues:
        print(issue, file=sys.stderr)
    if issues:
        return 2
    print("A Dock egyetlen Studio-ikonja a telepített Szimi Studio 2 példányra mutat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
