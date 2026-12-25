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

class SDKStateMachineMock:
    """Studio 2 state machine adapter, with SDK request construction only.
    All simulated remote data is local and can be reopened after an interruption.
    Never exposes a live adapter or an execution method.
    """
    target="STUDIO2-SDK-OFFLINE"
    def __init__(self,files,duration,metadata,remote,save,fail=None):
        self.video,self.srt,self.img=map(Path,files)
        self.snippet,chapters=legacy.metadata(metadata)
        if chapters[-1]+10>duration:raise ValueError("Túl rövid az utolsó fejezet.")
        legacy.validate_srt(self.srt,duration)
        self.metadata=metadata;self.remote=remote;self.save=save;self.fail=fail
        self.api=BuilderOnly()
    def channel(self):
        if self.fail=="auth":raise RuntimeError("Helyi lejárt engedély próba.")
        return self.target
    def verify(self,package,key):
        import engine as e
        if package.get("simulationOnly") is not True:raise ValueError("Csak helyi próba.")
        paths={"video":self.video,"subtitle":self.srt,"thumbnail":self.img}
        hashes={a["kind"]:a["sha256"] for a in package["artifacts"]}
        if any(e.digest(path)!=hashes.get(kind) for kind,path in paths.items()) or hashes.get("metadata")!=e.fingerprint(self.metadata):
            raise ValueError("Megváltozott a helyi SDK-próbacsomag.")
        if self.remote.get("key") not in (None,key):raise ValueError("Eltérő helyi csomag.")
    def preflight(self,package,key,declarations):
        if declarations!={k:self.metadata.get(k) for k in ("kids","paid","synthetic")}:
            raise ValueError("A jóváhagyott próbanyilatkozat eltér a kérés adataitól.")
        self.verify(package,key)
    def call(self,kind):
        self.remote.setdefault("calls",[]).append(kind);self.save()
        if self.fail==kind:
            from delivery_trial import Uncertain
            raise Uncertain("Szimulált válaszkiesés: "+kind)
    def create_private(self,package,key):
        self.verify(package,key)
        if self.remote.get("id"):raise ValueError("Duplikált helyi videó.")
        d=self.metadata
        if any(type(d.get(k)) is not bool for k in ("kids","synthetic","paid")):raise ValueError("Hiányzó próbanyilatkozat.")
        body=dict(snippet=self.snippet,status=dict(privacyStatus="private",selfDeclaredMadeForKids=d["kids"],containsSyntheticMedia=d["synthetic"],license="youtube"),paidProductPlacementDetails={"hasPaidProductPlacement":d["paid"]})
        _,result=self.api.videos().insert(part="snippet,status,paidProductPlacementDetails",body=body,media_body=legacy.MediaFileUpload(str(self.video),mimetype="video/mp4",chunksize=8388608,resumable=True)).next_chunk()
        self.remote.update(id=result["id"],key=key,channel=self.target,privacy="private",processed=True,captionReady=False,scheduled=False)
        self.call("video");return result["id"]
    def status(self,video):
        if video!=self.remote.get("id"):raise ValueError("Hibás helyi videó.")
        return dict(self.remote)
    def thumbnail(self,video,package,key):
        self.verify(package,key);self.status(video)
        # Replacing the same exact thumbnail is idempotent.
        self.api.thumbnails().set(videoId=video,media_body=legacy.MediaFileUpload(str(self.img))).execute()
        self.remote["thumbnail"]=True;self.call("thumbnail")
    def caption(self,video,package,key):
        self.verify(package,key);self.status(video)
        if self.remote.get("captionID"):raise ValueError("Duplikált helyi felirat.")
        result=self.api.captions().insert(part="snippet",body={"snippet":dict(videoId=video,language="hu",name="Magyar",isDraft=False)},media_body=legacy.MediaFileUpload(str(self.srt),mimetype="application/octet-stream")).execute()
        self.remote.update(captionID=result["id"],captionReady=True);self.call("caption")
        return result["id"]
    def make_public(self,video):
        if self.status(video)["privacy"]!="private":raise ValueError("Nem privát próba.")
        # Build, but NEVER execute the public update. DeniedHTTP is a second barrier.
        request=self.api.sdk.videos().update(part="status",body={"id":video,"status":{"privacyStatus":"public"}})
        if json.loads(request.body)["status"]["privacyStatus"]!="public":raise AssertionError("Hibás helyi public kérés.")
        self.remote["privacy"]="public";self.call("public")
    def find_by_key(self,key):
        return dict(self.remote) if self.remote.get("key")==key else None
    def find_caption(self,video,key):
        self.status(video)
        return self.remote.get("captionID") if self.remote.get("key")==key else None

def sdk_package(files,metadata):
    import engine as e
    kinds=("video","subtitle","thumbnail")
    return dict(technicalOnly=False,simulationOnly=True,artifacts=[dict(kind=k,sha256=e.digest(Path(path)),verified=True) for k,path in zip(kinds,files)]+[dict(kind="metadata",sha256=e.fingerprint(metadata),verified=True)])
