"""Find a working Linux browser or provision Chrome for Testing without sudo."""
import ctypes
import fcntl
import re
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


def version(binary):
    output = subprocess.check_output([str(binary), '--version'], text=True, timeout=10)
    match = re.fullmatch(r'Google Chrome for Testing (\d+\.\d+\.\d+\.\d+)', output.strip())
    if not match:
        raise ValueError('Not a managed Chrome for Testing binary')
    return tuple(map(int, match[1].split('.')))


def exchange(a, b):
    # Linux RENAME_EXCHANGE keeps the configured path valid throughout the switch.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.renameat2(-100, os.fsencode(a), -100, os.fsencode(b), 2):
        raise OSError(ctypes.get_errno(), 'Cannot atomically swap browser directories')


def refresh(update=False):
    BASE.parent.mkdir(parents=True, exist_ok=True)
    with (BASE.parent / '.browser.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return provision(update)


def provision(update):
    if BASE.is_symlink() or (BASE / 'chrome').is_symlink():
        raise ValueError('Refusing to replace linked browser')
    current = version(BASE / 'chrome') if update else None
    arch = {'x86_64': 'linux64', 'aarch64': 'linux-arm64'}.get(platform.machine())
    if not arch or not shutil.which('curl') or not shutil.which('unzip'):
        raise SystemExit('Automatic Chrome installation needs Linux x64/arm64, curl and unzip. Alternatively set CHROME_PATH.')
    curl = ['curl', '-q', '--proto', '=https', '-fsS', '--retry', '2', '--connect-timeout', '15']
    stable = json.loads(subprocess.check_output(curl + ['--max-time', '60', FEED]))['channels']['Stable']
    url = f"https://storage.googleapis.com/chrome-for-testing-public/{stable['version']}/{arch}/chrome-{arch}.zip"
    if not any(item['url'] == url for item in stable['downloads']['chrome']):
        raise SystemExit('No matching stable Chrome for Testing download.')
    BASE.parent.mkdir(parents=True, exist_ok=True)
    target = tuple(map(int, stable['version'].split('.')))
    if current and current >= target:
        print('Managed browser already current.')
        return BASE / 'chrome'
    if not update and BASE.exists():
        raise SystemExit(f'Existing browser directory is unusable: {BASE}. Check Linux libraries or set CHROME_PATH.')
    with tempfile.TemporaryDirectory(dir=BASE.parent) as tmp:
        subprocess.run(curl + ['--max-time', '600', '-o', 'chrome.zip', url], cwd=tmp, check=True)
        subprocess.run(['unzip', '-q', 'chrome.zip'], cwd=tmp, check=True)
        folder = Path(tmp) / ('chrome-' + arch)
        if not working(folder / 'chrome'):
            raise SystemExit('Chrome cannot start. Check Linux runtime libraries.')
        if version(folder / 'chrome') != target:
            raise ValueError('Downloaded version mismatch')
        if not update:
            folder.rename(BASE)
        else:
            exchange(folder, BASE)
            try:
                if version(BASE / 'chrome') != target:
                    raise ValueError('Version mismatch after switch')
                subprocess.run([str(BASE / 'chrome'), '--headless', '--disable-background-networking',
                                '--user-data-dir=' + tmp + '/probe', '--dump-dom', 'about:blank'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=30, check=True)
            except BaseException:
                exchange(folder, BASE)
                raise
            print('Updated managed Chrome to', stable['version'])
    return BASE / 'chrome'


def schedule():
    # Keep a private copy so moving the checkout does not break the timer.
    if not shutil.which('systemctl') or subprocess.run(
            ['systemctl', '--user', 'show-environment'], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL).returncode:
        print('No user systemd session. Updates run during setup --apply only.')
        return
    units = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'systemd/user'
    units.mkdir(parents=True, exist_ok=True)
    name = 'mbair-chrome-update'
    marker = '# Managed by mbair ai-dev-environment\n'
    helper = BASE.parent / 'browser-update.py'
    def quote(path):
        return json.dumps(str(path).replace('%', '%%'), ensure_ascii=False)
    service = ('[Unit]\nDescription=Update managed Chrome for Testing\n'
               '[Service]\nType=oneshot\nTimeoutStartSec=15min\n'
               f'ExecStart=:{quote(sys.executable)} {quote(helper)} --update-managed {quote(CACHE.absolute())}\n')
    timer = ('[Unit]\nDescription=Daily Chrome for Testing update\n'
             '[Timer]\nOnCalendar=daily\nPersistent=true\nRandomizedDelaySec=30min\n'
             '[Install]\nWantedBy=timers.target\n')
    files = {units / (name + '.service'): marker + service, units / (name + '.timer'): marker + timer}
    for path in files:
        if path.is_symlink() or (path.exists() and not path.read_text().startswith(marker)):
            raise ValueError('Preserving custom unit: ' + str(path))
    files[helper] = Path(__file__).read_text()
    for path, content in files.items():
        if not path.exists() or path.read_text() != content:
            with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as out:
                out.write(content)
            os.replace(out.name, path)
    subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
    subprocess.run(['systemctl', '--user', 'enable', '--now', name + '.timer'], check=True)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--update-managed':
        CACHE = Path(sys.argv[2])
        BASE = CACHE / 'mbair-dev' / 'chrome'
        if (BASE / 'chrome').is_file():
            refresh(True)
        sys.exit(0)
    found = discover()
    if not found and '--install-browser' in sys.argv and '--apply' in sys.argv:
        found = refresh()
        schedule()
    elif found == BASE / 'chrome':
        if '--apply' in sys.argv:
            schedule()
            try:
                refresh(True)
            except (Exception, SystemExit) as exc:
                if not working(found):
                    raise
                print('Update skipped, existing browser retained:', exc, file=sys.stderr)
        else:
            print('PLAN: check managed Chrome for updates and configure daily user timer')
    if found:
        print('Browser:', found)
    elif '--install-browser' in sys.argv:
        print('PLAN: install stable Chrome for Testing in', BASE)
    else:
        print('Browser missing. Optional: bash scripts/setup.sh --apply --install-browser')
