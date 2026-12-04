"""Portable video profile: no real accounts, downloads or app state required."""
import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
spec = importlib.util.spec_from_file_location('video', ROOT / 'scripts/video.py')
video = importlib.util.module_from_spec(spec)
spec.loader.exec_module(video)


class VideoTests(unittest.TestCase):
    def test_preview_and_backup_and_repeat(self):
        with tempfile.TemporaryDirectory(prefix='szimi ő ') as tmp, patch.object(video, 'external_archive', return_value={}), redirect_stdout(io.StringIO()) as output:
            dest = Path(tmp) / 'skills'
            video.install(ROOT, dest, apply=False)
            self.assertFalse(dest.exists())
            target = dest / 'design-system'
            target.mkdir(parents=True)
            (target / 'SKILL.md').write_text('my edits', encoding='utf8')
            config = dest.parent / 'auth.json'
            config.write_text('leave me alone', encoding='utf8')
            video.install(ROOT, dest, apply=True)
            backups = list(dest.parent.glob('video-backups/*/design-system/SKILL.md'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(), 'my edits')
            video.install(ROOT, dest, apply=True)
            self.assertEqual(len(list(dest.parent.glob('video-backups/*/design-system/SKILL.md'))), 1)
            self.assertEqual(config.read_text(), 'leave me alone')
            self.assertIn('unchanged:', output.getvalue())
            self.assertIn('szimi ő', output.getvalue())

    def test_lock_rejects_modified_and_unlisted_resources_before_copy(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / 'video', root / 'video')
            extra = root / 'video/skills/design-system/injected.py'
            extra.write_text('print(1)')
            with self.assertRaisesRegex(ValueError, 'Integrity'):
                video.install(root, root / 'dest', apply=True)
            self.assertFalse((root / 'dest').exists())
            extra.unlink()
            entry = root / 'video/skills/design-system/SKILL.md'
            entry.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Integrity'):
                video.verify(root)

    def test_runner_preserves_cwd_and_injects_portable_paths(self):
        env = video.tool_env(ROOT, {'PATH': '/bin', 'YTBE_LANGUAGE': 'en'})
        self.assertEqual(env['YTBE_LANGUAGE'], 'en')
        self.assertEqual(env['YTBE_WHISPER_MODEL'], 'small')
        self.assertTrue(Path(env['HYPERFRAMES_LAUNCHER']).is_file())
        self.assertEqual(env['DO_NOT_TRACK'], '1')
        self.assertEqual(video.resolve_tool(ROOT, 'edit', 'captions.py'), ROOT / 'video/toolkits/edit/tools/captions.py')
        with self.assertRaises(ValueError):
            video.resolve_tool(ROOT, 'edit', '../../profile.json')

    def test_child_path_resolves_executable_outside_parent_path(self):
        import os
        with tempfile.TemporaryDirectory(prefix='video tools ') as tmp:
            binary = Path(tmp) / ('ffmpeg.exe' if os.name == 'nt' else 'ffmpeg')
            binary.write_bytes(b'fixture')
            binary.chmod(0o755)
            self.assertEqual(Path(video.executable('ffmpeg', {'PATH': str(binary.parent)})), binary)

    def test_portable_bundle_has_no_machine_paths(self):
        for folder in ('skills', 'toolkits'):
            for path in (ROOT / 'video' / folder).rglob('*'):
                if path.suffix in ('.md', '.py', '.json'):
                    text = path.read_text(encoding='utf8')
                    for forbidden in ('D:/Szimi', '/mnt/d/Szimi', 'C:/Users/mbair', '/home/mbair/'):
                        self.assertNotIn(forbidden, text, str(path))

    def test_all_shipped_files_are_locked(self):
        self.assertGreater(video.verify(ROOT), 100)
        lock = json.loads((ROOT / 'video/files.lock.json').read_text())
        self.assertTrue(all('\\' not in key for key in lock))

    def test_locked_files_are_in_git_archive(self):
        import subprocess
        if not (ROOT / '.git').exists():
            self.skipTest('Source archive has no Git index')
        tracked = set(subprocess.check_output(['git', 'ls-files', '-z', 'video'], cwd=ROOT, text=True).split('\0'))
        locked = set(json.loads((ROOT / 'video/files.lock.json').read_text(encoding='utf8')))
        self.assertFalse(locked - tracked, 'Locked files missing from Git archive: ' + str(sorted(locked - tracked)))

    def test_caption_export_uses_creator_brand_and_unicode(self):
        import os
        import subprocess
        with tempfile.TemporaryDirectory(prefix='szimi ő ') as tmp:
            project = Path(tmp)
            (project / 'brand').mkdir()
            (project / 'brand/design.json').write_text(json.dumps({'text': '#422C3C', 'accent': '#A35477'}))
            audio = project / 'audio'
            audio.mkdir()
            words = [{'start': 0, 'end': 1, 'text': 'Őrölt tűz', 'words': [
                {'w': 'Őrölt', 's': 0, 'e': .4}, {'w': 'tűz', 's': .5, 'e': 1}]}]
            (audio / 'words.json').write_text(json.dumps(words), encoding='utf8')
            env = video.tool_env(ROOT, dict(os.environ, VIDEO_PROJECT_ROOT=str(project)))
            subprocess.run([sys.executable, str(video.resolve_tool(ROOT, 'edit', 'captions.py')),
                            'words.json', 'captions'], cwd=audio, env=env, check=True, capture_output=True)
            self.assertIn('Őrölt', (audio / 'captions.srt').read_text(encoding='utf8'))
            self.assertIn('tűz', (audio / 'captions.ass').read_text(encoding='utf8'))
            self.assertIn('3C2C42', (audio / 'captions.ass').read_text(encoding='utf8'))
            video.verify(ROOT)  # No files were written to the toolkit itself.

    def test_external_archive_integrity_and_path_traversal(self):
        import hashlib
        import io
        import zipfile
        for name, succeeds in [('repo/skills/example/SKILL.md', True), ('repo/skills/example/../SKILL.md', False)]:
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, 'w') as archive:
                archive.writestr(name, 'example')
            blob = stream.getvalue()
            spec = {'sha256': hashlib.sha256(blob).hexdigest(), 'skills': ['example']}
            if succeeds:
                self.assertEqual(video.external_files(blob, spec), {'example/SKILL.md': b'example'})
            else:
                with self.assertRaises(ValueError):
                    video.external_files(blob, spec)
            spec['sha256'] = 'bad'
            with self.assertRaisesRegex(ValueError, 'Integrity'):
                video.external_files(blob, spec)


if __name__ == '__main__':
    unittest.main()
