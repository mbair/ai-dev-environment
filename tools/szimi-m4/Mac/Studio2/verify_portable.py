"""Reproducible, offline Studio 2 regression subset for Linux checkout review.

This is not a macOS release gate. It runs only in its own Python process and
never modifies application configuration, queue, credentials or user projects.
"""
from pathlib import Path
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def forbid(*args, **kwargs):
    raise AssertionError("A hálózati és hitelesítési műveletek tiltva vannak a tesztben.")


def fake_imports():
    # Interface placeholders for test_channel_delivery's MagicMock service.
    # No credential loader, OAuth session or Google API client is created.
    dependencies = {}
    for name, field in (
        ("google.auth.transport.requests", "Request"),
        ("google.auth.exceptions", "RefreshError"),
        ("google.oauth2.credentials", "Credentials"),
        ("google_auth_oauthlib.flow", "InstalledAppFlow"),
        ("googleapiclient.discovery", "build"),
        ("googleapiclient.http", "MediaFileUpload"),
        ("googleapiclient.errors", "HttpError"),
        ("keyring.backends.macOS", "Keyring"),
    ):
        module = types.ModuleType(name)
        value = forbid
        if field == "MediaFileUpload":
            value = lambda path, **kwargs: Path(path).read_bytes()
        elif field in ("RefreshError", "HttpError"):
            value = type(field, (Exception,), {})
        setattr(module, field, value)
        dependencies[name] = module
    return dependencies


def run():
    # Use the same explicit unit-test manifest as the Mac, minus the real SDK
    # adapter, Swift binary bridge and native hardware fault injector.
    import re
    import engine
    import test_dispatch
    pattern = r"^\S+ Mac/Studio2/(test_[a-z_]+)\.py$"
    names = re.findall(pattern, (HERE / "verify-studio.sh").read_text(), re.M)
    names = [name for name in names if name != "test_youtube_adapter_dry_run"]
    required = {"test_update_studio", "test_channel_delivery", "test_engine", "test_export_trial", "test_receipts"}
    if not required.issubset(names) or len(set(names)) != len(names):
        raise RuntimeError("Hiányos tesztlista.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not shutil.which("ffprobe"):
        raise RuntimeError("A próbához FFmpeg és FFprobe szükséges.")
    engine.BIN = Path(ffmpeg).resolve().parent
    original = engine.command

    def portable_command(args, **kw):
        if str(args[0]) != "/usr/bin/sips":
            return original(args, **kw)
        # Test fixture PNG dimensions. Never substitute this in the worker.
        from PIL import Image
        with Image.open(args[-1]) as image:
            image.load()
            info = f"pixelWidth: {image.width}\npixelHeight: {image.height}".encode()
        return subprocess.CompletedProcess(args, 0, stdout=info)

    native = test_dispatch.Dispatch.test_submit_with_real_isolated_supervisor
    def skip_supervisor(self):
        self.skipTest("macOS caffeinate")
    with patch.object(engine, "command", portable_command), \
         patch.object(test_dispatch.Dispatch, native.__name__, skip_supervisor):
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        print(f"Sikeres: {result.testsRun-len(result.errors)-len(result.failures)-len(result.skipped)}. "
              f"Kihagyott: {len(result.skipped)}.")
        print("Linux · tesztképek mérete Pillow-val, Google és Kulcskarika helyettesítve, hálózat tiltva.")
        print("Külön Mac-próba szükséges az eszközökhöz, Swifthez, tényleges kódoláshoz, aláíráshoz, "
              "a grafikus felülethez és a valódi SDK hálózatmentes próbájához.")
        return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    if not sys.platform.startswith("linux"):
        sys.exit("A Macen a teljes verify-studio.sh futtatandó.")
    with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home), \
         patch.object(socket.socket, "connect", forbid), patch.object(socket, "create_connection", forbid), \
         patch.object(socket, "getaddrinfo", forbid), patch.dict(sys.modules, fake_imports()):
        sys.exit(run())
