import plistlib
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from verify_dock import APP, OLD, PARTS, PREVIEW, check_bundle, dock_issues


def pin(bundle=PREVIEW, path=APP):
    return {"tile-data": {"bundle-identifier": bundle, "file-data": {"_CFURLString": path.as_uri() + "/"}}}


class DockChecks(unittest.TestCase):
    def test_ignore_unrelated_and_recent(self):
        self.assertEqual(dock_issues({"persistent-apps": [pin(), pin("com.apple.mail", Path("/Mail.app")), {}],
                                      "recent-apps": [pin(OLD)]}), [])

    def test_missing_and_duplicate(self):
        for pins in ([], [pin(), pin()], [pin(), pin(OLD, Path("/Szimi Studio.app"))],
                     [pin(), pin(OLD + ".development.b2026", Path("/temporary.app"))]):
            with self.subTest(pins=pins):
                self.assertTrue(dock_issues({"persistent-apps": pins}))

    def test_staged_copy_does_not_count(self):
        self.assertTrue(dock_issues({"persistent-apps": [pin(path=Path("/tmp") / APP.name)]}))

    def test_wrong_identity_and_remote_path(self):
        remote = pin()
        remote["tile-data"]["file-data"]["_CFURLString"] = "file://elsewhere/Applications/Szimi%20Studio%202.app"
        for tile in (remote, pin(OLD), {"tile-data": {"file-label": "Szimi Studio 2"}}):
            self.assertTrue(dock_issues({"persistent-apps": [tile]}))

    def test_malformed(self):
        for prefs in (None, {}, {"persistent-apps": [None, {"tile-data": False}]}):
            self.assertTrue(dock_issues(prefs))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dev = Path(tmp.name)
        (self.dev / "projects").mkdir()
        self.app = self.dev / APP.name
        self.stamp = "20261224010203"
        self.payload = {part: b"x" for part in PARTS}
        self.payload["Info.plist"] = plistlib.dumps(dict(CFBundleIdentifier=PREVIEW, CFBundleVersion=self.stamp))
        self.payload["Resources/StudioConfig.plist"] = plistlib.dumps(
            dict(root=str(Path(__file__).resolve().parents[2]), projects=str((self.dev / "projects").resolve())))
        with zipfile.ZipFile(self.dev / f"Szimi Studio 2-Dock-{self.stamp}.zip", "x") as archive:
            for part, data in self.payload.items():
                target = self.app / "Contents" / part
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                archive.writestr(f"{APP.name}/Contents/{part}", data)

    @patch("verify_dock.subprocess.run")
    def test_matching_archive_and_signature(self, run):
        self.assertEqual(check_bundle(self.dev, self.app), self.stamp)
        self.assertEqual(run.call_args.args[0][:4], ["/usr/bin/codesign", "--verify", "--deep", "--strict"])
        self.assertTrue(run.call_args.kwargs["check"])

    @patch("verify_dock.subprocess.run", side_effect=subprocess.CalledProcessError(1, "codesign"))
    def test_bad_signature(self, run):
        with self.assertRaises(subprocess.CalledProcessError):
            check_bundle(self.dev, self.app)

    def test_stale_install(self):
        (self.dev / "Szimi Studio 2-Dock-20261224010204.zip").touch()
        with self.assertRaisesRegex(ValueError, "legfrissebb"):
            check_bundle(self.dev, self.app)

    def test_equal_size_wrong_file(self):
        (self.app / "Contents/MacOS/Studio2").write_bytes(b"y")
        with self.assertRaisesRegex(ValueError, "MacOS/Studio2"):
            check_bundle(self.dev, self.app)


if __name__ == "__main__":
    unittest.main()
