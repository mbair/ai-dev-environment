#!/usr/bin/env python3
"""Portable video skills and isolated Python tools. Preview unless --apply."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv
import zipfile

from environment import install_skill, tree_hash

ROOT = Path(__file__).resolve().parents[1]


def inventory(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((root / 'video').rglob('*'))
            if p.is_file() and p != root / 'video/files.lock.json' and '__pycache__' not in p.parts}


def verify(root):
    expected = json.loads((root / 'video/files.lock.json').read_text(encoding='utf8'))
    actual = inventory(root)
    if expected != actual:
        changed = sorted(k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k))
        raise ValueError('Integrity mismatch: ' + ', '.join(changed))
    return len(expected)


def external_files(blob, spec):
    if hashlib.sha256(blob).hexdigest() != spec['sha256']:
        raise ValueError('Integrity mismatch: external Remotion archive')
    files = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        if sum(item.file_size for item in archive.infolist()) > 50_000_000:
            raise ValueError('External archive is too large')
        for item in archive.infolist():
            parts = item.filename.split('/')
            if '..' in parts or '\\' in item.filename or item.filename.startswith('/'):
                raise ValueError('Unsafe archive path')
            if len(parts) < 4 or parts[1] != 'skills' or parts[2] not in spec['skills'] or item.is_dir():
                continue
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Archive symlinks are unsupported')
            files['/'.join(parts[2:])] = archive.read(item)
    if any(name + '/SKILL.md' not in files for name in spec['skills']):
        raise ValueError('Missing external skill entry')
    return files


def external_spec(root):
    return json.loads((root / 'video/external.json').read_text(encoding='utf8'))['remotion']


def external_archive(root, runtime, download=False):
    spec = external_spec(root)
    path = runtime / 'downloads' / (spec['sha256'] + '.zip')
    if not path.exists():
        if not download:
            return None
        with urllib.request.urlopen(spec['url'], timeout=45) as response:
            blob = response.read(20_000_001)
        if len(blob) > 20_000_000:
            raise ValueError('External archive download is too large')
        external_files(blob, spec)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
    return external_files(path.read_bytes(), spec)


def install(root, dest, apply=False, runtime=None):
    verify(root)
    sources = sorted((root / 'video/skills').iterdir())
    # A destination inside source would corrupt the trusted bundle.
    if dest.resolve().is_relative_to(root.resolve()):
        raise ValueError('Skill destination must be outside this repository')
    backup = dest.parent / 'video-backups' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    # Validate downloads before changing installed skills; preview performs no network I/O.
    external = external_archive(root, runtime or runtime_root(), download=True) if apply else None
    with tempfile.TemporaryDirectory(prefix='mbair-video-') as tmp:
        for relative, blob in (external or {}).items():
            path = Path(tmp) / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(blob)
        sources += sorted(Path(tmp).iterdir())
        for source in sources:
            if source.is_dir():
                state = install_skill(source, dest / source.name, backup) if apply else 'PLAN'
                print(f'{state}: {source.name} -> {dest / source.name}')
    if not apply:
        for name in external_spec(root)['skills']:
            print(f'PLAN: download pinned upstream {name} -> {dest / name}')


def runtime_root():
    if os.environ.get('MBAIR_VIDEO_RUNTIME'):
        return Path(os.environ['MBAIR_VIDEO_RUNTIME']).expanduser()
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local')))
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library/Application Support'
    else:
        base = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
    return base / 'mbair-video'


def python_path(runtime):
    return runtime / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def tool_env(root, base=None):
    env = dict(os.environ if base is None else base)
    env.update(PYTHONUTF8='1', DO_NOT_TRACK='1', HYPERFRAMES_NO_TELEMETRY='1', HYPERFRAMES_NO_UPDATE_CHECK='1')
    env.setdefault('YTBE_LANGUAGE', 'hu')
    env.setdefault('YTBE_WHISPER_MODEL', 'small')
    env.setdefault('VIDEO_PROJECT_ROOT', str(Path.cwd()))
    # Use the verified bundled launcher. No plugin manifest at this root means standalone mode.
    env['HYPERFRAMES_LAUNCHER'] = str(root / 'video/skills/hyperframes/scripts/plugin-cli.mjs')
    if os.name == 'nt':
        env['PATHEXT'] = '.COM;.EXE;.BAT;.CMD'
    bins = []
    for key in ('MBAIR_VIDEO_NODE_BIN', 'MBAIR_VIDEO_FFMPEG_BIN'):
        if env.get(key):
            bins.append(env[key])
    if sys.platform == 'darwin':
        bins += ['/opt/homebrew/opt/node@24/bin', '/opt/homebrew/bin', '/usr/local/opt/node@24/bin', '/usr/local/bin']
    elif os.name == 'nt':
        packages = Path(env.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local'))) / 'Microsoft/WinGet/Packages'
        candidates = sorted(packages.glob('Gyan.FFmpeg_*/ffmpeg-*-full_build/bin'))
        if candidates:
            bins.append(str(candidates[-1]))
        bins.append(str(Path(env.get('ProgramFiles', 'C:/Program Files')) / 'nodejs'))
    env['PATH'] = os.pathsep.join([*bins, env.get('PATH', '')])
    return env


def resolve_tool(root, toolkit, name):
    base = (root / 'video/toolkits' / toolkit / 'tools').resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base) or path.suffix != '.py' or not path.is_file():
        raise ValueError('Unknown tool or path outside toolkit: ' + name)
    return path


def setup_tools(root, runtime, apply):
    verify(root)
    if sys.version_info[:2] != (3, 12):
        raise ValueError('Use Python 3.12 for the video runtime (no change to engineering tools).')
    requirements = root / 'video/requirements.txt'
    marker = runtime / 'requirements.sha256'
    fingerprint = hashlib.sha256(requirements.read_bytes()).hexdigest()
    if not apply:
        print(f'PLAN: create isolated venv at {runtime}; install {requirements}')
        return
    py = python_path(runtime)
    if not py.exists():
        venv.EnvBuilder(with_pip=True).create(runtime / 'venv')
    env = tool_env(root)
    # Avoid machine-wide private/extra indexes without changing pip configuration.
    env = {k: v for k, v in env.items() if not k.startswith('PIP_')}
    env['PIP_CONFIG_FILE'] = os.devnull
    subprocess.run([str(py), '-m', 'pip', 'install', '--index-url', 'https://pypi.org/simple',
                    '-r', str(requirements)], env=env, check=True)
    subprocess.run([str(py), '-m', 'pip', 'check'], env=env, check=True)
    marker.write_text(fingerprint, encoding='ascii')
    with (runtime / 'resolved-requirements.txt').open('w', encoding='utf8') as out:
        subprocess.run([str(py), '-m', 'pip', 'freeze'], env=env, stdout=out, check=True)


def executable(name, env):
    # CreateProcess does not search the supplied child's PATH on Windows.
    if Path(name).is_absolute():
        return name
    if os.name == 'nt':
        for folder in env.get('PATH', '').split(os.pathsep):
            path = Path(folder.strip('"')) / (name if name.lower().endswith('.exe') else name + '.exe')
            if path.is_file():
                return str(path)
    return shutil.which(name, path=env.get('PATH')) or name


def probe(args, env=None):
    try:
        if env is not None:
            args = [executable(args[0], env), *args[1:]]
        result = subprocess.run(args, capture_output=True, text=True, encoding='utf8', errors='replace', timeout=20, env=env)
        return result.returncode == 0, (result.stdout or result.stderr).splitlines()[:2]
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, [str(error)]


def doctor(root, dest, runtime):
    verify(root)
    profile = json.loads((root / 'video/profile.json').read_text(encoding='utf8'))
    checks = []
    env = tool_env(root)
    ok, output = probe(['node', '--version'], env)
    checks.append({'name': 'Node 24', 'ok': ok and bool(output) and output[0].startswith('v24.'), 'observed': output})
    for binary in ('ffmpeg', 'ffprobe'):
        ok, output = probe([binary, '-version'], env)
        checks.append({'name': binary, 'ok': ok, 'observed': output})
    ok, output = probe(['ffmpeg', '-hide_banner', '-filters'], env)
    if ok:
        result = subprocess.run([executable('ffmpeg', env), '-hide_banner', '-filters'], capture_output=True, text=True, env=env)
        ok = all(f' {name} ' in result.stdout for name in ('fps', 'tile', 'silenceremove'))
    checks.append({'name': 'Full FFmpeg filters', 'ok': ok})
    py = python_path(runtime)
    ok, output = probe([str(py), '-c', 'import faster_whisper,googleapiclient,numpy,PIL; print("imports OK")'], env)
    marker = runtime / 'requirements.sha256'
    expected = hashlib.sha256((root / 'video/requirements.txt').read_bytes()).hexdigest()
    checks.append({'name': 'Python dependencies', 'ok': ok and marker.exists() and marker.read_text() == expected, 'observed': output})
    for source in sorted((root / 'video/skills').iterdir()):
        target = dest / source.name
        checks.append({'name': 'skill:' + source.name, 'ok': target.is_dir() and tree_hash(source) == tree_hash(target)})
    external = external_archive(root, runtime)
    for name in external_spec(root)['skills']:
        expected = {key[len(name) + 1:]: hashlib.sha256(blob).hexdigest()
                    for key, blob in (external or {}).items() if key.startswith(name + '/')}
        target = dest / name
        checks.append({'name': 'skill:' + name, 'ok': bool(expected) and target.is_dir() and tree_hash(target) == expected})
    report = {'version': profile['version'], 'checks': checks,
              'manual': ['ChatCut/HyperFrames Desktop installation and account sign-in are machine-local.',
                         'YouTube statistics require your own API key. Canva requires a connected account.',
                         'Whisper model downloads on first transcription. No automatic upload or publishing.',
                         'CLI checks do not verify Desktop apps, Apple Silicon rendering or an edited episode.']}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(c['ok'] for c in checks) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, default=Path.home() / '.agents/skills')
    parser.add_argument('--runtime', type=Path, default=runtime_root())
    sub = parser.add_subparsers(dest='action', required=True)
    for name in ('install', 'tools'):
        sub.add_parser(name).add_argument('--apply', action='store_true')
    sub.add_parser('verify')
    sub.add_parser('doctor')
    run = sub.add_parser('run')
    run.add_argument('toolkit', choices=['research', 'edit'])
    run.add_argument('tool')
    run.add_argument('args', nargs=argparse.REMAINDER)
    hf = sub.add_parser('hyperframes')
    hf.add_argument('args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    verify(ROOT)
    if args.action == 'verify':
        print(f'PASS: {verify(ROOT)} video bundle files')
    elif args.action == 'install':
        install(ROOT, args.dest.expanduser(), args.apply, args.runtime.expanduser())
    elif args.action == 'tools':
        setup_tools(ROOT, args.runtime.expanduser(), args.apply)
    elif args.action == 'doctor':
        return doctor(ROOT, args.dest.expanduser(), args.runtime.expanduser())
    elif args.action == 'run':
        tool = resolve_tool(ROOT, args.toolkit, args.tool)
        py = python_path(args.runtime.expanduser())
        if not py.exists():
            raise ValueError('Missing video Python environment; run tools --apply first.')
        env = tool_env(ROOT)
        env['PATH'] = str(py.parent) + os.pathsep + env['PATH']
        return subprocess.call([str(py), str(tool), *args.args], env=env)
    else:
        launcher = ROOT / 'video/skills/hyperframes/scripts/plugin-cli.mjs'
        env = tool_env(ROOT)
        return subprocess.call([executable('node', env), str(launcher), '--cli-version', '0.10.10', *args.args], env=env)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.stderr.reconfigure(encoding='utf8')
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
