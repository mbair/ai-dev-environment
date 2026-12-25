import os, json, unittest, tempfile
from pathlib import Path
from unittest.mock import patch,MagicMock
import project_storage as g

class Storage(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name).resolve()
        self.base=root/'dev/projects'
        self.base.mkdir(parents=True)
        (self.base/'.studio-worker.lock').touch()
        self.p=root/'Videok/2031-02-01'
        self.trash=root/'test-trash'
        self.trash.mkdir()
        self.volume=root/'volume'
        self.volume.mkdir()
        self.cache=self.p/'Munka/v2-benchmark'
        self.cache.mkdir(parents=True)
        (self.cache/'sample.mp4').write_bytes(b'test')
        self.source=self.p/'raw.mov'
        self.source.write_bytes(b'original')
        for f in g.paths(self.p,2):
            f.parent.mkdir(exist_ok=True)
            f.write_bytes(b'fixture')
        (self.p/'YouTube/v2.txt').write_text('title')
        for mod,attr,v in [(g,'root',root),(g,'trash',self.trash),(g.yt,'root',root),(g.yt,'home',root/'yt')]:
            obj=patch.object(mod,attr,v);obj.start();self.addCleanup(obj.stop)
        self.api=MagicMock()
        self.status={'privacyStatus':'public','uploadStatus':'processed'}
        self.vid='123456789ab'
        self.api.videos().list.return_value.execute.return_value={'items':[dict(id=self.vid,snippet={'channelId':'demo'},status=self.status)]}
        for mod,attr,v in [(g,'nas',self.volume),(g.yt,'account',(self.api,'demo','Test')),(g.delivery,'run',dict(video=self.vid))]:
            obj=patch.object(mod,attr,return_value=v);obj.start();self.addCleanup(obj.stop)
        self.row=g.describe(self.p,True)
    def action(self,op,**kw):
        d=dict(op=op,confirm=op,stamp=self.row['stamp'],id=self.row['id'],video=self.vid,policy='haul')
        d.update(kw)
        return g.main(self.base,d)
    def test_clean(self):
        self.action('clean')
        self.assertTrue(self.source.exists())
        self.assertFalse(self.cache.exists())
        self.assertEqual(next(self.trash.rglob('sample.mp4')).read_bytes(),b'test')
    def test_duplicates(self):
        os.link(self.source,self.p/'copy')
        self.assertEqual(g.describe(self.p,True)['bytes'],self.row['bytes'])
    def test_protect(self):
        for v in ('private','unlisted','deleted'):
            self.status['privacyStatus']=v
            with self.assertRaises(g.Blocked):self.action('close')
        self.assertTrue(self.source.exists())
        self.assertFalse(list(self.trash.iterdir()))
    def test_probe(self):
        (self.volume/'Studio').mkdir()
        g.probe()
        self.assertFalse(list((self.volume/'Studio').iterdir()))
    def test_sponsor(self):
        self.api.videos().list.return_value.execute.return_value['items'][0]['paidProductPlacementDetails']={'hasPaidProductPlacement':True}
        with self.assertRaises(g.Blocked):self.action('close')
        self.assertTrue(self.p.exists())
    def test_schedule(self):
        self.status['publishAt']='tomorrow'
        with self.assertRaises(g.Blocked):self.action('full')
    def test_confirmation(self):
        for args in [dict(confirm=''),dict(video='wrong'),dict(stamp='old'),dict(policy='sponsor'),dict(id='haul:../')]:
            with self.assertRaises(g.Blocked):self.action('close',**args)
    def test_links(self):
        (self.p/'external').symlink_to(self.volume)
        with self.assertRaises(g.Blocked):self.action('backup')
    def test_changed(self):
        self.source.write_bytes(b'changed')
        with self.assertRaises(g.Blocked):self.action('clean')
    def test_full(self):
        self.action('full',policy='sponsor')
        self.assertFalse(self.p.exists())
        self.assertEqual(next(self.volume.rglob('raw.mov')).read_bytes(),b'original')
        r=g.main(self.base,dict(op='list'))['rows'][0]
        self.assertEqual(r['video'],self.vid)
        self.assertTrue(Path(r['image']).is_file())
        self.assertTrue(next(Path(r['folder']).glob('*.srt')).is_file())
        self.assertEqual((Path(r['folder'])/'Adatlap.txt').read_text(),'title')
        self.api.videos().update.assert_not_called()
    def test_final(self):
        self.action('final')
        self.assertFalse(list(self.volume.rglob('raw.mov')))
        self.assertTrue(list(self.volume.rglob('*4K60.mp4')))
        self.assertTrue(list(self.trash.rglob('raw.mov')))
    def test_keep_card(self):
        self.action('close')
        self.assertTrue(list(self.trash.rglob('raw.mov')))
        self.assertFalse(list(self.volume.iterdir()))
    def test_backup(self):
        self.action('backup')
        self.assertTrue(self.source.exists())
        self.assertTrue(list(self.volume.rglob('raw.mov')))
    def test_offline(self):
        g.nas.return_value=None
        with self.assertRaises(g.Blocked):self.action('full')
        self.assertTrue(self.source.exists())
    def test_corrupt(self):
        with patch.object(g.shutil,'copyfileobj',return_value=None):
            with self.assertRaises(g.Blocked):self.action('full')
        self.assertTrue(self.source.exists())
    def test_recheck(self):
        with patch.object(g,'public',side_effect=[(self.vid,'title',False),g.Blocked()]):
            with self.assertRaises(g.Blocked):self.action('full')
        self.assertTrue(self.source.exists())
    def test_upload(self):
        g.yt.home.mkdir()
        (g.yt.home/'transfer.json').write_text('{"active":true}')
        with self.assertRaises(g.Blocked):self.action('clean')
    def test_protect_legacy_discard(self):
        with self.assertRaises(g.Blocked):self.action('discard',title=self.row['title'])
        self.assertTrue(self.source.exists())
    def test_discard(self):
        p=self.base/'2031-02-01-aaaaaaaa'
        p.mkdir()
        (p/'state.json').write_text(json.dumps(dict(id=p.name,title='Test',schema=1,jobs=[])))
        (p/'raw.mov').write_bytes(b'test-local')
        self.row=g.describe(p,False)
        for args in [dict(title='Other'),dict(title='Test',confirm=''),dict(title='Test',stamp='stale')]:
            with self.assertRaises(g.Blocked):self.action('discard',**args)
        self.action('discard',title='Test')
        self.assertFalse(p.exists())
        self.assertEqual(next(self.trash.rglob('raw.mov')).read_bytes(),b'test-local')
        self.assertTrue(self.source.exists())
    def batch(self):
        items=[]
        for suffix in ('aaaaaaaa','bbbbbbbb'):
            p=self.base/('2031-02-01-'+suffix)
            p.mkdir()
            (p/'state.json').write_text(json.dumps(dict(id=p.name,title=suffix,schema=1,jobs=[])))
            items.append(g.describe(p,False))
        return dict(op='batch',confirm='batch',items=items)
    def test_batch(self):
        d=self.batch()
        g.main(self.base,d)
        self.assertEqual(len(list(self.trash.iterdir())),1)
        self.assertEqual(len(list(self.trash.rglob('state.json'))),2)
        self.assertTrue(self.source.exists())
    def test_invalid_batch(self):
        d=self.batch()
        a,b=d['items']
        for items in ([],[a,a],[a,self.row],[a,dict(b,stamp='stale')],[a,dict(b,title='wrong')]):
            with self.assertRaises(g.Blocked):g.main(self.base,dict(d,items=items))
        with self.assertRaises(g.Blocked):g.main(self.base,dict(d,confirm=''))
        self.assertTrue(all(Path(r['folder']).exists() for r in d['items']))
        self.assertFalse(list(self.trash.iterdir()))
    def test_failed_group_move(self):
        d=self.batch()
        rename=Path.rename
        def fail(src,dst):
            if dst.parent==self.trash:raise PermissionError
            return rename(src,dst)
        with patch.object(Path,'rename',fail):
            with self.assertRaises(PermissionError):g.main(self.base,d)
        self.assertTrue(all(Path(r['folder']).exists() for r in d['items']))
        self.assertFalse(list(self.trash.iterdir()))
    def test_local(self):
        p=self.base/'2031-02-01-aaaaaaaa'
        (p/'work/cache4k').mkdir(parents=True)
        (p/'work/cache4k/a').write_bytes(b'a')
        (p/'state.json').write_text(json.dumps(dict(id=p.name,title='Test',schema=1,jobs=[])))
        self.row=g.describe(p,False)
        with self.assertRaises(g.Blocked):self.action('close')
        self.action('clean')
        self.assertTrue((p/'state.json').exists())
if __name__=='__main__':unittest.main()
