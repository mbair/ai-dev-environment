"""Private, synthetic-only checks for portrait output and failure isolation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import reels_render as r

TEXT = "1\n00:00:00,000 --> 00:00:02,300\nKörtét vettünk.\n\n2\n00:00:02,500 --> 00:00:05,900\nMindenki örült!\n"


class ReelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.out = self.root / "export"
        self.movie = self.root / "a.mp4"
        self.movie.write_bytes(b"synthetic-video")
        self.srt = self.root / "a.hu.srt"
        self.srt.write_text(TEXT)
        self.streams = ({"duration":"6.000"}, {"duration":"6.000"})

    def test_subtitle_boundaries_and_original_text(self):
        trimmed = r._clip("\ufeff"+TEXT, 6000, 1000, 5100)
        self.assertEqual(trimmed, [(0,1300,"Körtét vettünk."),(1500,4100,"Mindenki örült!")])
        self.assertEqual(r.parse_srt(r._srt(trimmed),4100),trimmed)
        self.assertEqual(len(r._clip(TEXT,6000,2300,2600)),1)
        for text in (TEXT.replace("02,500","02,200"), TEXT.replace("05,900","09,000"), ""):
            with self.assertRaises(ValueError):r._clip(text,6000,1000,5100)
        with self.assertRaises(ValueError):r._clip(TEXT,6000,2300,2500)

    @unittest.skipUnless(Path(r.FONT).exists(), "macOS Arial Bold")
    def test_burn_bounds_and_escaping(self):
        text = ("Árvíztűrő tükörfúrógép, magyar tesztszöveg. " * 3 +
                r"{\pos(1,1)}\N " + "Ő"*65)
        font=r.ImageFont.truetype(r.FONT,56)
        pages=r._pages(text,font)
        self.assertGreater(len(pages),1)
        self.assertTrue(all(1<=len(page)<=2 for page in pages))
        self.assertTrue(all(font.getlength(line)<=r.WIDTH for page in pages for line in page))
        block=r._ass([(0,7200,text)])
        self.assertNotIn(r"\pos(1,1)",block)
        self.assertIn("0:00:07.20",block)
        self.assertIn("Árvíztűrő",block)
        self.assertEqual(block.count("Dialogue:"),len(pages))

    def test_reject_invalid_interval_destination_and_settings(self):
        for a,b in [(0,2999),(-1,3100),(0,90001),(True,4000),(1.2,4000)]:
            with self.assertRaises(ValueError):r.render(self.movie,self.srt,self.out,a,b)
        for options in [dict(layout="bad"),dict(burn=1),dict(technical=None),dict(encoder="custom")]:
            with self.assertRaises(ValueError):r.render(self.movie,self.srt,self.out,0,5000,**options)
        self.out.mkdir()
        original=self.out/"reel.mp4"
        original.write_bytes(b"keep")
        with self.assertRaises(ValueError):r.render(self.movie,self.srt,self.out,0,5000)
        self.assertEqual(original.read_bytes(),b"keep")
        link=self.root/"alias"
        link.symlink_to(self.out)
        with self.assertRaises(ValueError):r.render(self.movie,self.srt,link/"new",0,5000)

    def test_technical_label_and_full_frame(self):
        fit=r._graph("fit",False,True)
        self.assertIn("TECHNIKAI PRÓBA",fit)
        self.assertIn("force_original_aspect_ratio=decrease",fit)
        self.assertNotIn("ass=caption",fit)
        crop=r._graph("crop",True,False)
        self.assertNotIn("drawtext",crop)
        self.assertIn("ass=caption",crop)
        self.assertNotIn("overlay",crop)

    def test_hw_retry_progress_and_fresh_destination(self):
        events=[]
        def encode(src,stage,target,start,duration,graph,codec,progress):
            self.assertFalse(target.exists())
            self.assertFalse(self.out.exists())
            progress(.42 if codec==r.VT else .23)
            target.write_bytes(codec.encode())
            return codec==r.CPU
        def cover(args,**kw):
            r.Image.new("RGB",(1080,1920)).save(args[-1])
        with patch.object(r,"_streams",return_value=self.streams), patch.object(r,"_encode",side_effect=encode) as enc, \
             patch.object(r,"_verify"), patch.object(r.e,"command",side_effect=cover):
            report=r.render(self.movie,self.srt,self.out,0,5000,burn=False,progress=events.append)
        self.assertEqual(enc.call_count,2)
        self.assertEqual(report["encoder"],r.CPU)
        self.assertEqual((self.out/"reel.mp4").read_bytes(),r.CPU.encode())
        self.assertEqual(events,sorted(set(events)))
        self.assertEqual(events[-1],1.)
        self.assertTrue((self.out/"cover.jpg").is_file())
        self.assertEqual(self.srt.read_text(),TEXT)

    def test_never_retry_media_failure_or_expose_partial_output(self):
        with patch.object(r,"_streams",return_value=self.streams), patch.object(r,"_encode",side_effect=RuntimeError("bad input")) as enc:
            with self.assertRaises(RuntimeError):r.render(self.movie,self.srt,self.out,0,5000,burn=False)
        self.assertEqual(enc.call_count,1)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.movie.read_bytes(),b"synthetic-video")

    def test_mismatch_and_changed_original(self):
        def encode(src,stage,target,*args):
            target.write_bytes(b"test")
            self.srt.write_text("changed")
            return True
        def cover(args,**kw):
            r.Image.new("RGB",(1080,1920)).save(args[-1])
        with patch.object(r,"_streams",return_value=self.streams), patch.object(r,"_encode",side_effect=encode), \
             patch.object(r,"_verify"), patch.object(r.e,"command",side_effect=cover):
            with self.assertRaises(ValueError):r.render(self.movie,self.srt,self.out,0,7400,burn=False)
            with self.assertRaisesRegex(ValueError,"megváltozott"):r.render(self.movie,self.srt,self.out,0,5000,burn=False)
        self.assertFalse(self.out.exists())


if __name__=="__main__":unittest.main()
