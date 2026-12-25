"""Find a working Linux browser or provision Chrome for Testing without sudo."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

CACHE = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache')
BASE = CACHE / 'mbair-dev' / 'chrome'
FEED = 'https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json'


def working(path):
    if not path or not path.is_absolute() or not path.is_file():
        return False
    try:
        version = subprocess.check_output([str(path), '--version'], text=True,
                                          stderr=subprocess.DEVNULL, timeout=10)
        return 'Chrome' in version or 'Chromium' in version
    except (OSError, subprocess.SubprocessError):
        return False


def discover():
    if os.getenv('CHROME_PATH'):
        path = Path(os.environ['CHROME_PATH'])
        if not working(path):
            raise SystemExit('Invalid CHROME_PATH. Specify a working absolute Chrome or Chromium executable.')
        return path
    for name in ('google-chrome-stable', 'google-chrome', 'chromium', 'chromium-browser'):
        path = shutil.which(name)
        if path and working(Path(path)):
            return Path(path)
    for path in (Path('/opt/google/chrome/chrome'), Path('/snap/bin/chromium'), BASE / 'chrome'):
        if working(path):
            return path
    for folder, pattern in ((CACHE / 'ms-playwright', 'chromium-*/chrome-linux*/chrome'),
                            (CACHE / 'puppeteer', 'chrome/linux*/chrome-linux*/chrome')):
        for path in sorted(folder.glob(pattern), reverse=True):
            if working(path):
                return path


def install():
    arch = {'x86_64': 'linux64', 'aarch64': 'linux-arm64'}.get(platform.machine())
    if not arch or not shutil.which('curl') or not shutil.which('unzip'):
        raise SystemExit('Automatic Chrome installation needs Linux x64/arm64, curl and unzip. Alternatively set CHROME_PATH.')
    curl = ['curl', '-q', '--proto', '=https', '-fsS', '--retry', '2', '--connect-timeout', '15']
    stable = json.loads(subprocess.check_output(curl + ['--max-time', '60', FEED]))['channels']['Stable']
    url = f"https://storage.googleapis.com/chrome-for-testing-public/{stable['version']}/{arch}/chrome-{arch}.zip"
    if not any(item['url'] == url for item in stable['downloads']['chrome']):
        raise SystemExit('No matching stable Chrome for Testing download.')
    BASE.parent.mkdir(parents=True, exist_ok=True)
    if BASE.exists():
        raise SystemExit(f'Existing browser directory is unusable: {BASE}. Check Linux libraries or set CHROME_PATH.')
    with tempfile.TemporaryDirectory(dir=BASE.parent) as tmp:
        subprocess.run(curl + ['--max-time', '600', '-o', 'chrome.zip', url], cwd=tmp, check=True)
        subprocess.run(['unzip', '-q', 'chrome.zip'], cwd=tmp, check=True)
        folder = Path(tmp) / ('chrome-' + arch)
        if not working(folder / 'chrome'):
            raise SystemExit('Chrome cannot start. Check Linux runtime libraries.')
        folder.rename(BASE)
    return BASE / 'chrome'


if __name__ == '__main__':
    found = discover()
    if not found and '--install-browser' in sys.argv and '--apply' in sys.argv:
        found = install()
    if found:
        print('Browser:', found)
    elif '--install-browser' in sys.argv:
        print('PLAN: install stable Chrome for Testing in', BASE)
    else:
        print('Browser missing. Optional: bash scripts/setup.sh --apply --install-browser')
