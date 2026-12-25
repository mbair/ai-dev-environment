"""Read-only comparison of project state, sources and revision artifacts."""
import argparse
from pathlib import Path
import engine as e

def compare(original, restored):
    if original.is_symlink() or restored.is_symlink() or original.samefile(restored):
        raise ValueError("Két külön projektmappa szükséges.")
    state = e.load(original)
    if state != e.load(restored):
        raise ValueError("Eltérő projektállapot.")
    records = list(state["assets"])
    for revision in state["revisions"]:
        records.extend(revision["artifacts"])
    seen = {}
    for item in records:
        name = item["path"]
        if not name or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Hibás relatív útvonal.")
        expected = (item["size"], item["sha256"])
        if name in seen:
            if seen[name] != expected:
                raise ValueError("Ellentmondó fájlazonosítók.")
            continue
        a, b = (e.child(root, name) for root in (original, restored))
        if not a.is_file() or not b.is_file() or a.samefile(b):
            raise ValueError("Hiányzik az önálló fájlmásolat.")
        for path in (a, b):
            if path.stat().st_size != expected[0] or e.digest(path) != expected[1]:
                raise ValueError("Hibás méret vagy ellenőrzőösszeg.")
        seen[name] = expected
    if state != e.load(original) or state != e.load(restored):
        raise ValueError("Az ellenőrzés közben megváltozott a projekt.")
    return len(seen), sum(size for size, _ in seen.values())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("restored", type=Path)
    args = parser.parse_args()
    print(compare(args.original, args.restored))
