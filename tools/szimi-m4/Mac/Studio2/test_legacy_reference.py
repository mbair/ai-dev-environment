import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import engine as e
import verify_legacy_reference as ref

class ReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.rows=[]
        self.v=dict(codec_type="video",width=3840,height=2160,codec_name="hevc",avg_frame_rate="60/1",nb_frames="64950",duration="1082.5")
        self.a=dict(codec_type="audio",duration="1082.5")
        for name in ref.NAMES:
            path=self.root/name
            path.parent.mkdir(exist_ok=True)
            data="test" if name.endswith(".mp4") else "\n\n".join(
                f"{i+1}\n{e.timestamp(1000*i)} --> {e.timestamp(1000*i+900)}\nTeszt" for i in range(378))
            path.write_text(data)
            self.rows.append(dict(name=name,size=path.stat().st_size,sha256=e.digest(path)))
    def check(self):
        with patch.object(e,"probe",return_value=dict(streams=[self.v,self.a])):
            ref.check(self.root,dict(files=self.rows))
    def test_reference(self):
        self.check()
        self.v["nb_frames"]="64949"
        with self.assertRaises(ValueError):self.check()
    def test_same_size_replacement(self):
        (self.root/ref.NAMES[0]).write_text("TEST")
        with self.assertRaises(ValueError):self.check()
    def test_timing_and_identity(self):
        self.a["duration"]="1082"
        with self.assertRaises(ValueError):self.check()
        self.a["duration"]="1082.5"
        self.rows[-1]=self.rows[0]
        with self.assertRaises(ValueError):self.check()
    def test_changes_during_probe(self):
        def changed(_):
            path=self.root/ref.NAMES[0]
            path.write_bytes(b"changed while reading")
            return dict(streams=[self.v,self.a])
        with patch.object(e,"probe",side_effect=changed),self.assertRaises(ValueError):
            ref.check(self.root,dict(files=self.rows))

if __name__=="__main__":unittest.main()
