import unittest
from source_catalog import capture_date,groups,coverage

def clip(i,t,d=320.32,device="Ismeretlen"):
    return dict(id=str(i)+t,name=f"PC2200{i:02}.MOV",captureDate=t,duration=d,device=device,verified=True,role="video",media=[dict(codec_type="video",codec_name="h264",width=3840,height=2160,r_frame_rate="30000/1001",pix_fmt="yuv420p")])
class CatalogTest(unittest.TestCase):
    def test_timezone_and_privacy(self):
        self.assertEqual(capture_date({"com.apple.quicktime.creationdate":"2026-12-22T13:58:51+0100","location":"private"}),"2026-12-22T12:58:51+00:00")
        self.assertIsNone(capture_date({"creation_time":"2026-12-22T15:03:19"}))
    def test_consecutive_group_not_proof(self):
        a=clip(61,"2026-12-22T15:03:19+00:00");b=clip(62,"2026-12-22T15:08:39+00:00")
        c=clip(63,"2026-12-22T15:13:59+00:00");d=clip(64,"2026-12-22T15:19:19+00:00",220.7205)
        g=groups([d,a,c,b]);self.assertEqual(len(g),1);self.assertEqual(g[0]["names"],[x["name"] for x in (a,b,c,d)])
        self.assertEqual(g[0]["gapSeconds"],[-.32]*3);self.assertTrue(g[0]["requiresReview"])
    def test_coverage_requires_all_intervals_and_preserves_gaps(self):
        group=[dict(id="a",role="video",verified=True,duration=10),dict(id="b",role="video",verified=True,duration=10)]
        ref=dict(id="ref",role="video",verified=True,duration=25)
        def pair(id,offset):
            return dict(first="ref",second=id,strongCorrelation=True,points=[[0,offset,.8],[4,offset,.8],[8,offset,.8]],offsetSeconds=offset,drift=0,maxResidualSeconds=0)
        data=[pair("a",2),pair("b",12)]
        result=coverage([ref,*group],[dict(ids=["a","b"])],data)[0]
        self.assertTrue(result["allStrong"]);self.assertTrue(result["withinOneFrame"]);self.assertEqual(result["gapMilliseconds"],[0])
        data[1]=pair("b",12.5)
        result=coverage([ref,*group],[dict(ids=["a","b"])],data)[0]
        self.assertFalse(result["withinOneFrame"]);self.assertEqual(result["gapMilliseconds"],[500])
        result=coverage([ref,*group],[dict(ids=["a","b"])],data[:1])[0]
        self.assertFalse(result["allStrong"]);self.assertEqual(result["missing"],["b"])
    def test_no_guessing(self):
        a=clip(61,"2026-12-22T15:03:19+00:00");b=clip(62,"2026-12-22T15:10:39+00:00")
        self.assertEqual(groups([a,b]),[])
        b["captureDate"]="2026-12-22T15:08:39+00:00";b["device"]="Other"
        self.assertEqual(groups([a,b]),[])
        b["device"]=a["device"];b["media"]=[{**a["media"][0],"width":1920}]
        self.assertEqual(groups([a,b]),[])
        b["media"]=a["media"];self.assertEqual(groups([a,b,{**b,"id":"duplicate"}]),[])
if __name__=="__main__":unittest.main()
