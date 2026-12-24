"""Offline-only bridge probe: original YouTube helper + real SDK request builder.
Never accesses account(), Keychain, real network or a publication state file.
Run with .local/tools/venv/bin/python. No production dispatch/UI entry point.
"""
import json
from email import policy
from email.parser import BytesParser
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import youtube_studio as legacy

class DeniedHTTP:
    def request(self,*args,**kwargs):
        raise AssertionError("A dry-run nem indíthat hálózati kérést.")

class LocalResult:
    def __init__(self,result):self.result=result
    def execute(self,**_):return self.result
    def next_chunk(self,**_):return None,self.result

class BuilderOnly:
    """Construct SDK requests with a transport that cannot send anything."""
    def __init__(self):
        self.sdk=legacy.build("youtube","v3",http=DeniedHTTP(),static_discovery=True)
        self.calls=[]
    def videos(self):return self
    def captions(self):return self
    def thumbnails(self):return self
    def insert(self,**params):
        kind="video" if params.get("part")=="snippet,status,paidProductPlacementDetails" else "caption"
        resource=self.sdk.videos() if kind=="video" else self.sdk.captions()
        req=resource.insert(**params)
        if kind=="video":
            body=json.loads(req.body)
        else:
            raw=req.body.encode() if isinstance(req.body,str) else req.body
            content_type=next(v for k,v in req.headers.items() if k.lower()=="content-type")
            message=BytesParser(policy=policy.default).parsebytes(("Content-Type: "+content_type+"\r\nMIME-Version: 1.0\r\n\r\n").encode()+raw)
            body=json.loads(next(part.get_payload(decode=True) for part in message.iter_parts() if part.get_content_type()=="application/json"))
        if kind=="video":
            if body["status"]["privacyStatus"]!="private":raise ValueError("A próba csak privát kérés lehet.")
            result={"id":"LOCAL-VIDEO"}
        else:
            if body["snippet"]["videoId"]!="LOCAL-VIDEO" or body["snippet"]["language"]!="hu":
                raise ValueError("Hibás próba felirat.")
            result={"id":"LOCAL-CAPTION"}
        self.calls.append(kind)
        return LocalResult(result)
    def set(self,**params):
        if params["videoId"]!="LOCAL-VIDEO":raise ValueError("Nem helyi próbaazonosító.")
        self.sdk.thumbnails().set(**params)
        self.calls.append("thumbnail")
        return LocalResult({})

def exercise(files,duration,d):
    """Validate metadata/SRT and exercise legacy deliver, entirely in memory/temp.
    Media format/hash checks are intentionally the caller's separate responsibility.
    """
    if not all(type(d.get(k)) is bool for k in ("kids","synthetic","paid")):
        raise ValueError("A három próbanyilatkozat szükséges.")
    snippet,chapters=legacy.metadata(d)
    if chapters[-1]+10>duration:raise ValueError("Túl rövid az utolsó fejezet.")
    video,srt,img=map(Path,files)
    count=legacy.validate_srt(srt,duration)
    api=BuilderOnly()
    with tempfile.TemporaryDirectory(prefix="studio-youtube-local-") as t:
        store=Path(t)/"local-record.json"
        state={}
        args=(video,srt,img,snippet)
        vid=legacy.deliver(api,store,state,d,args)
        restored=json.loads(store.read_text())
        legacy.deliver(api,store,restored,d,args)
        if vid!="LOCAL-VIDEO" or api.calls!=["video","thumbnail","caption"]:
            raise AssertionError("A privát dry-run nem idempotens.")
    return {"offlineOnly":True,"networkRequests":0,"publicUpdates":0,"calls":api.calls,"chapterCount":len(chapters),"captionCount":count}
