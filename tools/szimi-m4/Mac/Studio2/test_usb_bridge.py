"""Integration with the compiled Swift USBStaging implementation, no device access."""
from pathlib import Path
import tempfile
import subprocess
import sys
import engine as e

def check(executable, chart):
    with tempfile.TemporaryDirectory() as work:
        base=Path(work).resolve()
        state=e.create(base,"USB bridge")
        project=e.project(base,state["id"])
        recovered=Path(subprocess.check_output([executable,project,chart],text=True).strip())
        if not recovered.resolve(strict=True).is_relative_to(project/"work"):
            raise ValueError("Invalid fixture path")
        budget,hashes=e.import_budget(project,state,[recovered])
        if budget["uniqueNew"]!=1 or hashes!=[e.digest(chart)]:
            raise ValueError("Swift receipt did not match worker input")
        e.import_one(project,state,recovered,expected_hash=hashes[0])
        copy=e.child(project,e.load(project)["assets"][0]["path"])
        if e.digest(copy)!=hashes[0] or e.import_budget(project,state,[recovered])[0]["uniqueNew"]!=0:
            raise ValueError("Imported copy or deduplication mismatch")
        # Corrupt only the isolated Swift-created fixture, then retry after deduplication.
        with recovered.open("r+b") as output:
            first=output.read(1)
            output.seek(0)
            output.write(bytes([first[0]^1]))
        try:
            e.import_budget(project,state,[recovered])
        except ValueError:
            if e.digest(copy)!=hashes[0]:raise ValueError("Previously imported clip changed")
        else:
            raise ValueError("Accepted a changed USB staging copy")
        print("Swift USB → Python import, recovery, deduplication and changed bytes OK")

if __name__=="__main__":
    check(Path(sys.argv[1]),Path(sys.argv[2]))
