"""Offline Reels lifecycle tests. Only fabricated media under a private temp root."""
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import reels as r


TEXT = ("1\n00:00:01,000 --> 00:00:05,000\nMegérkezett a kosár.\n\n"
        "2\n00:00:06,000 --> 00:00:09,000\nKörtét is hoztam.\n")
CLIP = dict(id="a"*32, startMs=1000, endMs=9000, title="Színes gyümölcsök",
            caption="Mi van a kosárban?", reason="Kézi részlet", layout="fit",
            burn=True, archived=False)


class ReelsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.base = self.root/"dev"/"projects"
        self.base.mkdir(parents=True)
        self.legacy = self.root/"Videok"
        self.request = dict(project="2026-01-02", version=5, legacy=True, action="load")
        self.movie, self.sub = self.pair()
        self.probe = self.mock(r.e, "probe", return_value={"format":{"duration":"18.000"}})
        self.mock(r.e, "storage_check", return_value=2_000_000_000)
        import reels_render
        self.renderer = self.mock(reels_render, "render", side_effect=self.render)

    def mock(self, module, name, **kwargs):
        p = patch.object(module, name, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def pair(self, project="2026-01-02", version=5, preview=False):
        root = self.legacy/project
        file = (root/"04-Elozetes"/f"Szimi-Haul-v{version}.mp4" if preview
                else root/f"Final-v{version}"/f"Haul-v{version}-4K60.mp4")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"synthetic film")
        srt = file.with_suffix(".hu.srt")
        srt.write_text(TEXT)
        return file, srt

    def studio(self):
        state = r.e.create(self.base, "Csak helyi próba")
        root = self.base/state["id"]
        folder = root/"revisions"/"v1-0123abcd"
        folder.mkdir()
        artifacts = []
        for kind,name,contents in [("technicalPreview","technical-preview.mp4","mock cut"),
                                   ("draftSubtitle","technical-preview.hu.srt",TEXT)]:
            p = folder/name
            p.write_text(contents)
            artifacts.append(dict(kind=kind,path=str(p.relative_to(root)),verified=True,
                                  size=p.stat().st_size,sha256=r.e.digest(p)))
        state.update(activeRevision=1, revisions=[dict(id=1, parent=None, artifacts=artifacts)])
        r.e.atomic(root/"state.json",state)
        self.request.update(legacy=False, project=state["id"], version=1)
        return root,state

    def render(self, movie, sub, output, start, end, *, layout, burn, technical, progress):
        self.assertFalse(output.exists())
        self.assertTrue(output.is_relative_to(self.base.parent/"Reels"))
        output.mkdir()
        (output/"reel.mp4").write_bytes(b"mock portrait")
        (output/"cover.jpg").write_bytes(b"mock cover")
        (output/"reel.hu.srt").write_text(TEXT)
        if progress:
            progress(.42)
        return dict(encoder="stub", seconds=1.234)

    def call(self, state=None, action="load", report=None, **extra):
        req = dict(self.request, action=action)
        if state is not None:
            req.update({k:deepcopy(state[k]) for k in ("generation","identity","clips")})
        if action == "export":
            req["selected"] = CLIP["id"]
        return r.run(self.base, self.legacy, {**req, **extra}, report)

    def draft(self):
        return self.call(self.call(), "save", clips=[dict(CLIP)])

    def test_round_trip_archive_restore_stale_generation(self):
        before = [r.stamp(f) for f in (self.movie,self.sub)]
        suggestions = [dict(coverTitle=CLIP["title"], caption=CLIP["caption"],
                            reason="Próba", startMs=1000,endMs=9000)]
        with patch.object(r,"propose",return_value=suggestions) as suggest:
            first = self.call()
            self.assertEqual(self.call(),first)
        suggest.assert_called_once()
        self.probe.assert_called_once_with(self.movie)
        self.assertEqual(first["durationMs"],18000)
        self.assertEqual(first["cues"][1]["text"],"Körtét is hoztam.")
        self.assertFalse(first["technical"])
        saved = self.call(first,"save",clips=[*first["clips"],dict(CLIP,archived=True)])
        self.assertEqual(saved["generation"],2)
        with self.assertRaises(ValueError):
            self.call(first,"save")
        with self.assertRaises(ValueError):
            self.call(saved,"save",clips=first["clips"])
        with self.assertRaises(ValueError):
            self.call(saved,"export")
        self.assertEqual(self.call(),saved)
        restored = self.call(saved,"save",clips=[*first["clips"],dict(CLIP)])
        self.assertEqual(self.call(),restored)
        self.assertEqual(before,[r.stamp(f) for f in (self.movie,self.sub)])
        self.renderer.assert_not_called()

    def test_export_history_is_append_only_and_tracks_edits(self):
        events = []
        first = self.call(self.draft(),"export",report=events.append)
        self.assertEqual(events,[.42])
        self.assertEqual(first["skipped"],0)
        row, = first["exports"]
        self.assertTrue(row["current"])
        self.assertEqual((row["encoder"],row["seconds"]),("stub",1.23))
        path = Path(row["path"])
        self.assertEqual(path.parent.parent,Path(first["folder"]))
        notes = path.with_name("szoveg.txt")
        self.assertEqual(notes.read_text(),CLIP["title"]+"\n\n"+CLIP["caption"]+"\n")
        original = [r.stamp(f) for f in (notes,path)]
        changed = dict(CLIP,caption="Új szöveg",layout="crop",burn=False)
        edited = self.call(first,"save",clips=[changed])
        self.assertFalse(edited["exports"][0]["current"])
        second = self.call(edited,"export")
        self.assertEqual(self.renderer.call_args.args[:2],(self.movie,self.sub))
        self.assertFalse(self.renderer.call_args.kwargs["technical"])
        self.assertFalse(self.renderer.call_args.kwargs["burn"])
        self.assertEqual(self.renderer.call_args.kwargs["layout"],"crop")
        self.assertEqual(len({x["path"] for x in second["exports"]}),2)
        self.assertEqual([x["id"] for x in second["exports"] if not x["current"]],[row["id"]])
        self.assertEqual(original,[r.stamp(f) for f in (notes,path)])
        self.assertEqual(self.call(),second)

    def test_legacy_requires_same_version_and_matching_pair(self):
        self.pair(version=4)
        backup = self.sub.rename(self.sub.with_name("saved.srt"))
        with self.assertRaises(ValueError):
            self.call()
        preview,_ = self.pair(preview=True)
        trial = self.call(self.draft(),"export")
        self.assertEqual(trial["movie"],str(preview))
        self.assertTrue(trial["technical"])
        self.assertTrue(self.renderer.call_args.kwargs["technical"])
        notes = Path(trial["exports"][0]["path"]).with_name("szoveg.txt")
        self.assertTrue(notes.read_text().startswith("HELYI PRÓBA"))
        backup.rename(self.sub)
        final = self.call()
        self.assertFalse(final["technical"])
        self.assertEqual(final["exports"],[])
        with self.assertRaises(ValueError):
            self.call(trial,"export")
        self.assertTrue(notes.is_file())

    def test_isolated_projects_versions_and_stale_identity(self):
        self.pair(project="2026-01-03")
        self.pair(version=4)
        saved = self.draft()
        for other in (dict(project="2026-01-03"),dict(version=4)):
            with self.subTest(other=other):
                second = self.call(**other)
                self.assertNotEqual(second["folder"],saved["folder"])
                self.assertEqual(second["clips"],[])
                with self.assertRaises(ValueError):
                    self.call(saved,"export",**other)
        self.assertEqual(saved,self.call())
        self.renderer.assert_not_called()

    def test_finder_metadata_keeps_legacy_drafts_and_cached_reopens(self):
        saved = self.call(self.draft(), "export")
        before = (Path(saved["folder"])/"reszletek.json").read_bytes()
        original = r.stamp
        def reclassified(path):
            values = original(path)
            if path in (self.movie, self.sub):
                values[-1] += 100
            return values
        with patch.object(r, "stamp", side_effect=reclassified):
            with patch.object(r.e, "digest", wraps=r.e.digest) as digests:
                self.assertEqual(self.call(), saved)
                self.assertEqual(digests.call_count, 2)
                self.assertEqual(self.call(), saved)
                self.assertEqual(digests.call_count, 2)
            self.assertEqual((Path(saved["folder"])/"reszletek.json").read_bytes(), before)
            self.assertEqual(self.call(saved, "save")["generation"], saved["generation"]+1)

    def test_same_size_same_mtime_but_different_film_is_isolated(self):
        saved = self.draft()
        original = r.stamp
        before = original(self.movie)
        self.movie.write_bytes(b"X"*before[2])
        def changed(path):
            return before[:4]+[before[4]+1] if path == self.movie else original(path)
        with patch.object(r, "stamp", side_effect=changed):
            with self.assertRaises(ValueError):
                self.call(saved, "export")
            fresh = self.call()
            self.assertNotEqual(saved["identity"], fresh["identity"])
            self.assertFalse(fresh["clips"])
            self.assertEqual(r.read_json(Path(saved["folder"])/"reszletek.json")["clips"], saved["clips"])

    def test_old_library_without_cache_preserves_directory_and_exports(self):
        saved = self.call(self.draft(), "export")
        folder = Path(saved["folder"])
        cache = next(folder.parent.glob(".forras-*.json"))
        backup = cache.rename(self.root/"saved-index.json")
        self.assertEqual(self.call(), saved)
        self.assertEqual(cache.read_bytes(), backup.read_bytes())

    def test_source_changes_do_not_reuse_an_old_draft(self):
        for file in (self.movie,self.sub):
            with self.subTest(file=file.name):
                saved = self.draft()
                file.write_bytes(file.read_bytes()+b"\n")
                with self.assertRaises(ValueError):
                    self.call(saved,"save")
                with self.assertRaises(ValueError):
                    self.call(saved,"export")
                fresh = self.call()
                self.assertNotEqual(saved["identity"],fresh["identity"])
                self.assertEqual(fresh["clips"],[])
                db = Path(saved["folder"])/"reszletek.json"
                self.assertEqual(r.read_json(db)["clips"],saved["clips"])
        self.renderer.assert_not_called()

    def test_changed_during_render_is_never_complete(self):
        def replace(*args,**kwargs):
            result = self.render(*args,**kwargs)
            self.movie.write_bytes(b"different edit")
            return result
        self.renderer.side_effect = replace
        draft = self.draft()
        with self.assertRaises(ValueError):
            self.call(draft,"export")
        folder = Path(draft["folder"])
        self.assertEqual(r.history(folder,draft["clips"],draft["durationMs"]),([],1))
        self.assertEqual(r.read_json(folder/"reszletek.json")["generation"],draft["generation"])

    def test_render_error_can_be_retried_without_advancing_generation(self):
        state = self.draft()
        with patch.object(r.e,"storage_check",side_effect=ValueError("Nincs hely")), self.assertRaises(ValueError):
            self.call(state,"export")
        self.renderer.assert_not_called()
        self.assertEqual(self.call(),state)
        self.renderer.side_effect = RuntimeError("interrupted")
        with self.assertRaises(RuntimeError):
            self.call(state,"export")
        self.assertEqual(self.call(),state)
        self.renderer.side_effect = self.render
        self.assertEqual(len(self.call(state,"export")["exports"]),1)

    def test_reject_invalid_clip_and_missing_speech_before_renderer(self):
        state = self.draft()
        invalid = [dict(title="   "),dict(title="T"*151),dict(caption="X"*2201),
                   dict(startMs=True),dict(endMs=19000),dict(endMs=2300),
                   dict(startMs=10000,endMs=17000,burn=False),dict(layout="zoom"),
                   dict(burn=1),dict(path="../arbitrary")]
        for edit in invalid:
            with self.subTest(fields=edit.keys()), self.assertRaises(ValueError):
                self.call(state,"export",clips=[dict(CLIP,**edit)])
        with self.assertRaises(ValueError):
            self.call(state,"save",clips=[CLIP,CLIP])
        self.assertEqual(self.call(),state)
        self.renderer.assert_not_called()

    def test_export_metadata_only_changes_validate_content_without_rereading_unchanged_video(self):
        state = self.call(self.draft(),"export")
        out = Path(state["exports"][0]["path"]).parent
        with patch.object(r.e,"digest",wraps=r.e.digest) as digest:
            self.assertEqual(self.call(),state)
            digest.assert_not_called()
            manifest = out/"reels.json"
            record = r.read_json(manifest)
            record["marks"][2][-1] -= 1
            r.e.atomic(manifest,record)
            self.assertEqual(self.call(),state)
            digest.assert_called_once_with(out/"szoveg.txt")
        for mark in record["marks"]:
            mark[-1] -= 2
        r.e.atomic(manifest,record)
        self.assertEqual(self.call(),state)

    def test_export_same_size_edits_with_matching_mtime_are_rejected(self):
        state = self.call(self.draft(),"export")
        out = Path(state["exports"][0]["path"]).parent
        for name in ("reel.mp4","reel.hu.srt","cover.jpg","szoveg.txt"):
            with self.subTest(name=name):
                f = out/name
                old = f.read_bytes()
                stat = f.stat()
                times = (stat.st_atime_ns, stat.st_mtime_ns)
                f.write_bytes(b"X"*len(old))
                os.utime(f,ns=times)
                # Represent a file system preserving original mtime exactly.
                record = r.read_json(out/"reels.json")
                index = r.EXPORT_FILES.index(name)
                record["marks"][index] = r.stamp(f)
                record["marks"][index][-1] -= 1
                r.e.atomic(out/"reels.json",record)
                self.assertEqual(self.call()["skipped"],1)
                f.write_bytes(old)
                os.utime(f,ns=times)
                self.assertEqual(self.call(),state)

    def test_legacy_notes_allow_ctime_drift_only_with_exact_reconstructed_bytes(self):
        state = self.call(self.draft(),"export")
        out = Path(state["exports"][0]["path"]).parent
        record = r.read_json(out/"reels.json")
        for field in ("sha256","schema"):
            record.pop(field)
        record["marks"] = record["marks"][:3]
        record["marks"][2][-1] -= 1
        r.e.atomic(out/"reels.json",record)
        self.assertEqual(self.call(),state)
        for i in (0,1):
            record["marks"][i][-1] -= 1
            r.e.atomic(out/"reels.json",record)
            self.assertEqual(self.call()["skipped"],1)
            record["marks"][i][-1] += 1
        notes = out/"szoveg.txt"
        notes.write_bytes(b"X"*notes.stat().st_size)
        record["marks"][2] = r.stamp(notes)
        record["marks"][2][-1] -= 1
        r.e.atomic(out/"reels.json",record)
        self.assertEqual(self.call()["skipped"],1)

    def test_bad_history_is_skipped_and_unrelated_paths_are_ignored(self):
        first = self.call(self.draft(),"export")
        second = self.call(first,"export")
        folder = Path(second["folder"])
        (folder/("1"*32)).symlink_to(self.root, target_is_directory=True)
        (folder/"scratch").mkdir()
        path = Path(first["exports"][0]["path"])
        path.write_bytes(b"edited")
        current = self.call()
        self.assertEqual(current["skipped"],2)
        self.assertEqual(len(current["exports"]),1)
        self.assertNotEqual(current["exports"][0]["path"],str(path))
        Path(current["exports"][0]["path"]).with_name("szoveg.txt").rename(folder/"moved")
        latest = self.call()
        self.assertEqual(latest["exports"],[])
        self.assertEqual(latest["skipped"],3)

    def test_reject_project_escape_links_and_malformed_requests(self):
        (self.legacy/"2026-01-03").symlink_to(self.movie.parent.parent,target_is_directory=True)
        for invalid in [dict(project="../../outside"),dict(project="2026-01-03"),
                        dict(version=True),dict(legacy=1),dict(action="publish")]:
            with self.subTest(request=invalid), self.assertRaises(ValueError):
                self.call(**invalid)
        backup = self.sub.rename(self.root/"backup")
        self.sub.symlink_to(backup)
        with self.assertRaises(ValueError):
            self.call()
        self.sub.rename(self.root/"link")
        os.link(backup,self.sub)
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(backup.read_text(),TEXT)
        self.renderer.assert_not_called()

    def test_library_and_database_links_are_rejected(self):
        library = self.base.parent/"Reels"
        other = self.root/"unrelated"
        other.mkdir()
        library.symlink_to(other,target_is_directory=True)
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(list(other.iterdir()),[])
        library.rename(self.root/"alias")
        draft = self.draft()
        db = Path(draft["folder"])/"reszletek.json"
        moved = db.rename(other/"original")
        db.symlink_to(moved)
        before = moved.read_bytes()
        with self.assertRaises(ValueError):
            self.call(draft,"save")
        self.assertEqual(moved.read_bytes(),before)

    def test_busy_or_unreadable_state_never_reinitialized(self):
        draft = self.draft()
        folder = Path(draft["folder"])
        with r.e.lock(folder), self.assertRaises(BlockingIOError):
            self.call(draft,"save")
        db = folder/"reszletek.json"
        db.write_text('{"schema":')
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(db.read_text(),'{"schema":')

    def test_active_verified_studio_revision_only(self):
        root,state = self.studio()
        before = (root/"state.json").read_bytes()
        draft = self.draft()
        self.assertTrue(draft["technical"])
        with r.e.lock(root), self.assertRaises(BlockingIOError):
            self.call(draft,"export")
        result = self.call(draft,"export")
        self.assertTrue(self.renderer.call_args.kwargs["technical"])
        self.assertEqual((root/"state.json").read_bytes(),before)
        self.assertEqual(self.call(),result)
        state["activeRevision"] = 2
        r.e.atomic(root/"state.json",state)
        with self.assertRaises(ValueError):
            self.call(result,"export")
        state["activeRevision"] = 1
        art = state["revisions"][0]["artifacts"][0]
        art["verified"] = False
        r.e.atomic(root/"state.json",state)
        with self.assertRaises(ValueError):
            self.call()
        art["verified"] = True
        r.e.atomic(root/"state.json",state)
        (root/art["path"]).write_bytes(b"x"*art["size"])
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(self.renderer.call_count,1)

    def test_studio_cannot_use_another_project_even_with_matching_hash(self):
        root,state = self.studio()
        art = state["revisions"][0]["artifacts"][0]
        other = self.base/"2026-01-02-abcdef12"
        other.mkdir()
        video = (root/art["path"]).rename(other/"elsewhere.mp4")
        art["path"] = "../"+other.name+"/"+video.name
        r.e.atomic(root/"state.json",state)
        with self.assertRaises(ValueError):
            self.call()

    def test_studio_cannot_use_raw_or_ambiguous_revision_even_with_good_hash(self):
        root,state = self.studio()
        rev, = state["revisions"]
        r.e.atomic(root/"state.json",dict(state,revisions=[rev,deepcopy(rev)]))
        with self.assertRaises(ValueError):
            self.call()
        art = rev["artifacts"][0]
        video = (root/art["path"]).rename(root/"sources"/"take.mp4")
        art["path"] = str(video.relative_to(root))
        r.e.atomic(root/"state.json",state)
        with self.assertRaises(ValueError):
            self.call()
        self.renderer.assert_not_called()

    def test_caption_corrections_share_only_the_verified_parent_video(self):
        root,state = self.studio()
        old, = state["revisions"]
        revised = dict(deepcopy(old),id=2,parent=1)
        folder = root/"revisions"/"v2-89abcdef"
        folder.mkdir()
        srt = folder/"technical-preview.hu.srt"
        srt.write_text(TEXT.replace("Körtét","Barackot"))
        revised["artifacts"][1].update(path=str(srt.relative_to(root)),size=srt.stat().st_size,
                                       sha256=r.e.digest(srt))
        state.update(activeRevision=2,revisions=[old,revised])
        state["decisions"].append(dict(kind="captionCorrection",revision=1,result=2,sourceSegment=1))
        r.e.atomic(root/"state.json",state)
        self.request.update(version=2)
        result = self.call(self.draft(),"export")
        self.assertEqual(result["cues"][1]["text"],"Barackot is hoztam.")
        self.assertEqual(self.renderer.call_args.args[:2],(root/old["artifacts"][0]["path"],srt))
        old["artifacts"][0]["sha256"] = "0"*64
        r.e.atomic(root/"state.json",state)
        with self.assertRaises(ValueError):
            self.call()
        old["artifacts"][0] = deepcopy(revised["artifacts"][0])
        revised["artifacts"][1] = old["artifacts"][1]
        r.e.atomic(root/"state.json",state)
        with self.assertRaises(ValueError):
            self.call()

    def test_bad_history_times_do_not_break_json_output(self):
        state = self.call(self.draft(),"export")
        manifest = Path(state["exports"][0]["path"]).with_name("reels.json")
        data = r.read_json(manifest)
        for seconds in ("NaN","-Infinity",10**400,-1):
            with self.subTest(seconds=seconds):
                r.e.atomic(manifest,dict(data,seconds=seconds))
                result = self.call()
                self.assertEqual(result["skipped"],1)
                self.assertEqual(result["exports"],[])
                json.dumps(result,allow_nan=False)

    def test_cli_progress_and_results_stay_on_separate_streams(self):
        state = self.draft()
        request = dict(self.request,action="export",identity=state["identity"],
                       generation=state["generation"],clips=state["clips"],selected=CLIP["id"])
        with patch.object(r.sys,"stdin",StringIO(json.dumps(request))), \
             patch.object(r.sys,"stdout",new_callable=StringIO) as out, \
             patch.object(r.sys,"stderr",new_callable=StringIO) as err, \
             patch.object(r.sys,"argv",["reels.py",str(self.base)]), \
             patch.object(r.e,"ROOT",self.root), patch.object(r.os,"umask"):
            r.main()
        self.assertEqual(err.getvalue().splitlines(),["42"])
        self.assertEqual(json.loads(out.getvalue()),self.call())

    def test_cli_busy_returns_plain_json_error(self):
        with patch.object(r.sys,"stdin",StringIO(json.dumps(self.request))), \
             patch.object(r.sys,"stdout",new_callable=StringIO) as stream, \
             patch.object(r.sys,"argv",["reels.py",str(self.base)]), \
             patch.object(r,"run",side_effect=BlockingIOError("busy")), patch.object(r.os,"umask"):
            r.main()
        self.assertIn("dolgozik",json.loads(stream.getvalue())["error"])


if __name__ == "__main__":
    unittest.main()
