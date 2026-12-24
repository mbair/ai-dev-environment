"""Portable update rehearsals. Never use /Applications or launch an app."""
import fcntl
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import update_studio as u
import verify_dock as v

OLD, NEW = "20010101001000", "20010101002000"
native_exchange = u.exchange


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.dev = self.root / "dev"
        self.projects = self.dev / "projects"
        self.projects.mkdir(parents=True)
        self.lock = self.projects / ".studio-worker.lock"
        self.lock.touch()
        self.target = self.root / v.APP.name
        self.reserve = self.root / "Szimi Studio.app"
        self.reserve.mkdir()
        (self.reserve / "original").write_bytes(b"untouched")
        self.project = self.projects / "2001-01-01-a1b2c3d4"
        self.project.mkdir()
        self.state = self.project / "state.json"
        self.state.write_text(json.dumps(dict(id=self.project.name, jobs=[], schema=1)))
        self.saved = self.state.read_bytes()
        self.before = self.archive(OLD)
        self.after = self.archive(NEW)
        self.extract(self.before, self.root)
        self.cnt = 0
        self.enterContext(patch.object(u, "APP", self.target))
        self.enterContext(patch.object(u.sys, "platform", "darwin"))
        self.enterContext(patch.object(u, "exchange", self.swap))
        self.enterContext(patch.object(u, "unpack", self.extract))
        self.processes = b"/sbin/launchd\n"
        self.enterContext(patch.object(u.subprocess, "run", side_effect=self.native))

    def native(self, args, **kwargs):
        if args[0] == "/bin/ps":
            return subprocess.CompletedProcess(args, 0, stdout=self.processes)
        self.assertEqual(args[:4], ["/usr/bin/codesign","--verify","--deep","--strict"])
        self.assertTrue(Path(args[-1]).is_relative_to(self.root))
        return subprocess.CompletedProcess(args, 0)

    def tearDown(self):
        self.assertEqual((self.reserve / "original").read_bytes(), b"untouched")
        self.assertTrue(self.before.is_file() and self.after.is_file())

    def archive(self, stamp):
        path = self.dev / f"Szimi Studio 2-Dock-{stamp}.zip"
        info = dict(CFBundleIdentifier=v.PREVIEW, CFBundleExecutable="Studio2",
                    CFBundlePackageType="APPL", CFBundleVersion=stamp)
        config = dict(root=str(Path(v.__file__).resolve().parents[2]), projects=str(self.projects))
        parts = {p: stamp.encode() for p in v.PARTS}
        parts["Info.plist"] = plistlib.dumps(info)
        parts["Resources/StudioConfig.plist"] = plistlib.dumps(config)
        with zipfile.ZipFile(path, "x") as archive:
            for name, data in parts.items():
                archive.writestr(f"{v.APP.name}/Contents/{name}", data)
        return path

    def extract(self, path, directory):
        with zipfile.ZipFile(path) as archive:
            archive.extractall(directory)
        (directory / v.APP.name / "Contents/MacOS/Studio2").chmod(0o755)

    def swap(self, a, b):
        # Only the OS primitive is replaced, and only for this private fixture.
        self.assertEqual(a, self.target)
        self.assertTrue(b.is_relative_to(self.dev))
        intermediate = self.root / "swap"
        a.rename(intermediate)
        b.rename(a)
        intermediate.rename(b)
        self.cnt += 1

    def install(self):
        return u.update(self.dev, NEW, install=True)

    def test_check_only(self):
        self.assertEqual(u.update(self.dev, NEW), (OLD, None))
        self.assertEqual(self.cnt, 0)
        self.assertEqual(u.app_version(self.target), OLD)
        self.assertFalse(list(self.dev.glob(".studio-update-*")))

    def test_install_and_repeat(self):
        stamp, saved = self.install()
        self.assertEqual(stamp, NEW)
        self.assertEqual(u.app_version(saved), OLD)
        self.assertEqual(u.app_version(self.target), NEW)
        self.assertEqual(self.install(), (NEW, None))
        self.assertEqual(self.cnt, 1)
        self.assertEqual(self.state.read_bytes(), self.saved)

    def test_restore_after_failed_launch_preserves_both_apps(self):
        _, saved = self.install()
        self.assertEqual(u.update(self.dev, OLD, restore_from=saved), (OLD, saved))
        self.assertEqual(u.app_version(saved), NEW)
        self.assertEqual(u.app_version(self.target), OLD)
        self.assertEqual(self.state.read_bytes(), self.saved)
        with self.assertRaises(ValueError):
            u.update(self.dev, OLD, restore_from=saved)
        self.assertEqual(self.cnt, 2)

    def test_restore_refuses_unrelated_or_changed_backup(self):
        _, saved = self.install()
        with self.assertRaises(ValueError):
            u.update(self.dev, OLD, restore_from=self.reserve)
        (saved / "Contents/MacOS/Studio2").write_bytes(b"x" * len(OLD))
        with self.assertRaises(ValueError):
            u.update(self.dev, OLD, restore_from=saved)
        self.assertEqual(self.cnt, 1)
        self.assertEqual(u.app_version(self.target), NEW)

    def test_restore_requires_idle_worker(self):
        _, saved = self.install()
        with self.lock.open("r+") as writer:
            fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(ValueError):
                u.update(self.dev, OLD, restore_from=saved)
        self.assertEqual(self.cnt, 1)

    @unittest.skipUnless(u.sys.platform == "darwin", "macOS renamex_np")
    def test_native_exchange_in_temporary_directory(self):
        with patch.object(u, "exchange", native_exchange):
            _, saved = self.install()
            self.assertEqual(u.app_version(self.target), NEW)
            self.assertEqual(u.app_version(saved), OLD)
            u.update(self.dev, OLD, restore_from=saved)
            self.assertEqual(u.app_version(self.target), OLD)
            self.assertEqual(u.app_version(saved), NEW)

    def test_post_check_rollback(self):
        original = u.check_bundle
        def fail(dev, app, **kwargs):
            if app == self.target and self.cnt == 1:
                raise ValueError("simulated failure")
            return original(dev, app, **kwargs)
        with patch.object(u, "check_bundle", side_effect=fail):
            with self.assertRaisesRegex(ValueError, "simulated"):
                self.install()
        self.assertEqual(self.cnt, 2)
        self.assertEqual(u.app_version(self.target), OLD)
        self.assertEqual(self.state.read_bytes(), self.saved)

    def test_running_app(self):
        for name in (b"/fixture/MacOS/Studio2", b"SzimiStudio", b""):
            self.processes = name
            with self.assertRaises(ValueError):
                self.install()
        self.assertEqual(self.cnt, 0)

    def test_busy_or_unreadable(self):
        for record in (b"{", b"{}", json.dumps(dict(id=self.project.name, schema=1,
                                                       jobs=[dict(status="running")])).encode()):
            self.state.write_bytes(record)
            with self.assertRaises(ValueError):
                self.install()
            self.assertEqual(self.state.read_bytes(), record)
        self.assertEqual(self.cnt, 0)

    def test_pending_supervisor(self):
        job = self.projects / ".dispatch" / ("a"*32)
        job.mkdir(parents=True)
        (job / "status.json").write_text('{"phase":"queued"}')
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.cnt, 0)

    def test_other_worker(self):
        with self.lock.open("r+") as writer:
            fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError,"háttérfolyamat"):
                self.install()
        self.assertEqual(self.cnt, 0)

    def test_app_starts_while_preparing(self):
        def launch(path, folder):
            self.extract(path, folder)
            self.processes = b"Studio2"
        with patch.object(u, "unpack", side_effect=launch):
            with self.assertRaises(ValueError):
                self.install()
        self.assertEqual(self.cnt, 0)

    def test_newer_build(self):
        self.archive("20010101003000")
        with self.assertRaisesRegex(ValueError,"legfrissebb"):
            self.install()
        self.assertEqual(self.cnt, 0)

    def test_unexpected_member(self):
        with zipfile.ZipFile(self.after, "a") as archive:
            archive.writestr("../outside", b"never extracted")
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse((self.dev / "outside").exists())
        self.assertEqual(self.cnt, 0)

    def test_changed_installed_file(self):
        file = self.target / "Contents/Resources/SzimiStudio.icns"
        file.write_bytes(b"x" * len(OLD))
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(file.read_bytes(), b"x" * len(OLD))
        self.assertEqual(self.cnt, 0)

    def test_staged_file_change(self):
        def damage(path, folder):
            self.extract(path, folder)
            (folder / v.APP.name / "Contents/MacOS/Studio2").write_bytes(b"bad")
        with patch.object(u,"unpack",side_effect=damage):
            with self.assertRaises(ValueError):
                self.install()
        self.assertEqual(self.cnt, 0)

    def test_linked_zip(self):
        actual = self.after.rename(self.root / "other.zip")
        self.after.symlink_to(actual)
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.cnt, 0)


if __name__ == "__main__":
    unittest.main()
