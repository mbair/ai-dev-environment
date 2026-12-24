import os
import shutil
import tempfile
import unittest
from pathlib import Path
import engine as e
from verify_restore import compare

class Restore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        state = e.create(base, "Próba")
        self.a = base / state["id"]
        self.b = base / "copy" / self.a.name
        source = self.a / "sources/item"
        source.write_bytes(b"abc")
        record = dict(path="sources/item", size=3, sha256=e.digest(source))
        state["assets"] = [record]
        state["revisions"] = [dict(artifacts=[record])]
        e.save(self.a, state)
        shutil.copytree(self.a, self.b)

    def test_distinct_copy(self):
        self.assertEqual(compare(self.a, self.b), (1, 3))

    def test_corrupt_same_size(self):
        (self.b / "sources/item").write_bytes(b"xyz")
        self.assertRaises(ValueError, compare, self.a, self.b)

    def test_linked_source(self):
        target = self.b / "sources/item"
        target.rename(target.with_suffix(".old"))
        os.link(self.a / "sources/item", target)
        self.assertRaises(ValueError, compare, self.a, self.b)

    def test_changed_state(self):
        state = e.load(self.b)
        state["title"] = "Más"
        e.save(self.b, state)
        self.assertRaises(ValueError, compare, self.a, self.b)

if __name__ == "__main__":
    unittest.main()
