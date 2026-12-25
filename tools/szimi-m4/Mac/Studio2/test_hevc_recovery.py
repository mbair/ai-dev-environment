"""Opt-in Linux integration test. Isolated silent source, never a production encoder."""
import json
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import engine as e
import export_trial as m


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux software encoder control only')
class SilentRecovery(unittest.TestCase):
    def test_interrupted_4k(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work).resolve()
            self.assertTrue(shutil.which('ffmpeg') and shutil.which('ffprobe'))
            with patch.object(e, 'BIN', Path(shutil.which('ffmpeg')).resolve().parent):
                self.exercise(base)

    def exercise(self, base):
        state = e.create(base, 'Isolated test')
        p = e.project(base, state['id'])
        source = p / 'sources' / 'test.mp4'
        sub = p / 'work' / 'test.hu.srt'
        sub.write_text('1\n00:00:00,000 --> 00:00:01,000\nPróba\n', encoding='utf-8')
        e.command([e.BIN/'ffmpeg','-nostdin','-v','error','-n','-f','lavfi','-i',
                   'testsrc2=size=160x90:rate=30:duration=2','-f','lavfi','-i',
                   'anullsrc=r=48000:cl=stereo:d=2','-c:v','libx264','-c:a','aac',source])
        original = e.digest(source)
        state['assets'] = [dict(id='camera',path=str(source.relative_to(p)),role='video',
                                media=e.probe(source)['streams'],sha256=original,verified=True)]
        state['revisions'] = [dict(id=1,plan=dict(asset='camera',spans=[[0,333],[500,834],[1200,1533]]),
                                  artifacts=[dict(kind='draftSubtitle',verified=True,sha256=e.digest(sub),
                                                  path=str(sub.relative_to(p)))])]
        state['activeRevision'] = 1
        e.save(p,state)
        command = e.command
        render = m.render_chunk
        encoded = []
        completed = []

        def software(args, **kw):
            if 'hevc_videotoolbox' in args:
                i = args.index('hevc_videotoolbox')
                self.assertEqual(args[i+1:i+3], ['-allow_sw','0'])
                self.assertTrue(Path(args[-1]).resolve().is_relative_to(p))
                encoded.append(args[args.index('-ss')+1])
                args = args[:i] + ['libx265','-preset','ultrafast','-x265-params',
                                  'pools=2:frame-threads=1:bframes=0:log-level=error'] + args[i+3:]
            try:
                return command(args, **kw)
            except subprocess.CalledProcessError as err:
                raise RuntimeError(err.stderr) from err

        def stop(*args, **kw):
            part, hit = render(*args, **kw)
            self.assertFalse(hit)
            completed.append(part)
            if len(completed) == 2:
                raise KeyboardInterrupt
            return part, hit

        with patch.object(e,'command',software), patch.dict(m.PROFILE,video='libx265-test'):
            with patch.object(m,'render_chunk',stop), self.assertRaises(KeyboardInterrupt):
                m.render(p,state,1)
            state = e.load(p)
            with e.lock(p):
                self.assertTrue(e.recover_jobs(p,state))
            failed = state['jobs'][-1]
            self.assertEqual(failed['status'],'interrupted')
            self.assertEqual(len(encoded),2)
            damaged = completed[1]
            damaged.write_bytes(b'broken')
            encoded.clear()
            m.render(p,state,1,resume_job=failed['id'])
            self.assertEqual(encoded,['0.500000000','1.200000000'])
            self.assertEqual(damaged.read_bytes(),b'broken')
            for hits in (1,3):
                job = e.load(p)['jobs'][-1]
                self.assertEqual(job['status'],'succeeded')
                out, caption, metrics = [e.child(p,x['path']) for x in job['outputs']]
                data = json.loads(metrics.read_text())
                self.assertEqual((data['cachedSections'],data['sections'],data['frames']),(hits,3,60))
                self.assertEqual(caption.read_bytes(),sub.read_bytes())
                self.assertEqual(e.digest(source),original)
                m.frame_info(out,60)
                m.packet_grid(out,60)
                print('Linux libx265',hits,'cached',data['seconds'],'s',data['avDifference'],'s A/V')
                if hits == 1:
                    encoded.clear()
                    m.render(p,state,1)
                    self.assertFalse(encoded)


if __name__ == '__main__':
    unittest.main()
