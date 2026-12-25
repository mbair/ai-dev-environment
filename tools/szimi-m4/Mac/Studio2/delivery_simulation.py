"""Persistent, strictly offline publication rehearsal for Studio 2 developer builds.
No real channel, credentials, Google client, media upload or network.
"""
import engine as e
import delivery_trial as d
from export_trial import current_export

TARGET="STUDIO2-LOCAL-MOCK"
CHECKS={"quality4K":True,"rights":True,"monetization":True,"adSuitability":True}

class LocalMock:
    def __init__(self,record,save):
        if record.get("simulationOnly") is not True:raise ValueError("Csak helyi szimuláció.")
        self.r=record;self.save=save
    def channel(self):return TARGET
    def call(self,kind):self.r.setdefault("calls",[]).append(kind)
    def create_private(self,package,key):
        if package.get("simulationOnly") is not True:raise ValueError("Nem tesztcsomag.")
        if self.r.get("remote"):raise ValueError("Már létezik szimulált videó.")
        self.call("video")
        self.r["remote"]=dict(id="LOCAL-"+key[:12],channel=TARGET,privacy="private",processed=True,captionReady=False,scheduled=False,key=key)
        self.save();return self.r["remote"]["id"]
    def status(self,video):
        r=self.r.get("remote")
        if not r or r["id"]!=video:raise ValueError("Ismeretlen tesztvideó.")
        return dict(r)
    def thumbnail(self,video,package,key):
        if self.status(video).get("thumbnail"):return
        self.call("thumbnail");self.r["remote"]["thumbnail"]=True;self.save()
    def caption(self,video,package,key):
        self.status(video)
        if self.r["remote"].get("captionReady"):raise ValueError("Már van tesztfelirat.")
        self.call("caption");self.r["remote"].update(captionReady=True,captionID="LOCAL-SRT-"+key[:8]);self.save()
        return self.r["remote"]["captionID"]
    def make_public(self,video):
        r=self.status(video)
        if r["privacy"]!="private":raise ValueError("A tesztvideó már nyilvános.")
        self.call("public");self.r["remote"]["privacy"]="public";self.save()
    def find_by_key(self,key):
        remote=self.r.get("remote")
        return remote if remote and remote["key"]==key else None
    def find_caption(self,video,key):
        remote=self.status(video)
        return remote.get("captionID") if remote["key"]==key else None

def matching_master(s,r,proposal):
    if not proposal:return None
    matching=[x for x in reversed(s.get("brandMasters",[])) if x["revision"]==r["id"] and x["key"]==proposal["key"]]
    if not matching:return None
    for master in matching:
        if current_export(master):return master
    raise ValueError("A korábbi 4K-próba másik exportprofillal készült. Készíts új 4K-próbát.")

def exact_package(s,r,p=None):
    # Synthetic manifest: hashes bind the rehearsal to the local draft version and metadata,
    # never mark a technical preview as an actual uploadable master.
    package=next((x for x in reversed(s.get("packages",[])) if x["revision"]==r["id"]),None)
    # A rehearsal with an available master is bound to the exact files, even though
    # the mock still never receives their bytes. Older rehearsal-only projects are supported.
    proposal=next((x for x in reversed(s.get("brandProposals",[])) if x["revision"]==r["id"] and not x.get("stale")),None)
    master=matching_master(s,r,proposal)
    if proposal:
        review=next((x for x in reversed(s.get("brandReviews",[])) if x["revision"]==r["id"] and x["key"]==proposal["key"]),None)
        if not review or review.get("alphaAuditPassed") is not True or not master or master.get("alphaAuditPassed") is not True or not review.get("videoHash") or master.get("reviewVideoHash")!=review["videoHash"]:
            raise ValueError("Az aktuális arculati előzetes és 4K próba még nincs közösen ellenőrizve.")
        if not review.get("graphicHashes") or review["graphicHashes"]!=master.get("graphicHashes") or review.get("alphaProfile")!=master.get("alphaProfile"):
            raise ValueError("Az arculati rétegek nem azonosak.")
    if master and p:
        for record in (master,review):
            for k in ("video","subtitle"):
                if not record.get(k+"Hash") or not record.get(k) or e.digest(e.child(p,record[k]))!=record[k+"Hash"]:raise ValueError("Az előzetes vagy a 4K próbacsomag megváltozott.")
        if not package or package.get("brandKey")!=master["key"]:raise ValueError("Készítsd el az aktuális arculati próbához tartozó adatlapot.")
        if not package.get("metadataPath") or not package.get("thumbnailPath"):raise ValueError("Mentsd a címet, fejezeteket és a kiválasztott indexképet.")
        from package_trial import check_fields
        check_fields(package["title"],package["description"],package["chapters"],proposal["props"]["duration"]/60)
        # The existing YouTube helper requires three chapters, even if an
        # unfinished local draft may temporarily omit them. No green mock
        # readiness for a real-file package that the legacy adapter rejects.
        import re
        description=package["description"]+"\n\n"+package["chapters"]
        chapters=[int(m)*60+int(sec) for m,sec in re.findall(r"(?m)^(\d+):([0-5]\d)[ \t]+\S",description.strip())]
        if not (0<len(package["title"].strip())<=100 and 0<len(description.strip().encode())<=5000 and not re.search("[<>]",package["title"]+description)):
            raise ValueError("A YouTube-adatlap címe vagy leírása nem felel meg a feltöltő ellenőrzésének.")
        if len(chapters)<3 or chapters[0]!=0 or any(b-a<10 for a,b in zip(chapters,chapters[1:])) or chapters[-1]+10>proposal["props"]["duration"]/60:
            raise ValueError("A YouTube-próbához legalább három, 0:00-kor induló, minimum tíz másodperces fejezet szükséges.")
        chosen=package.get("chosen",-1);images=package.get("images",[])
        if type(chosen) is not int or not 0<=chosen<len(images):raise ValueError("Nincs kiválasztott indexkép.")
        selected=images[chosen]
        for path in (selected["path"],package["thumbnailPath"]):
            if e.digest(e.child(p,path))!=selected["sha256"]:raise ValueError("Az indexkép megváltozott.")
        expected=package["title"]+"\n"+package["description"]+"\n\n"+package["chapters"]+"\n"
        if e.child(p,package["metadataPath"]).read_text()!=expected:raise ValueError("A mentett adatlap megváltozott.")
    data={"project":s["id"],"revision":r["id"],"draft":r.get("inputHash"),"package":package}
    if master:data["master"]=master
    identity=e.fingerprint(data)
    return dict(technicalOnly=False,simulationOnly=True,artifacts=[dict(kind=k,verified=True,sha256=e.fingerprint(["MOCK",identity,k])) for k in ("video","subtitle","thumbnail","metadata")])

def selection_binding(s,r):
    """Cheap UI identity only; exact_package still rehashes the real files."""
    package=next((x for x in reversed(s.get("packages",[])) if x["revision"]==r["id"]),{})
    proposal=next((x for x in reversed(s.get("brandProposals",[])) if x["revision"]==r["id"] and not x.get("stale")),{})
    master=matching_master(s,r,proposal) or {}
    return dict(project=s["id"],revision=r["id"],inputHash=r.get("inputHash"),packageID=package.get("id"),brandKey=proposal.get("key"),
                masterVideoHash=master.get("videoHash"),masterSubtitleHash=master.get("subtitleHash"),reviewVideoHash=master.get("reviewVideoHash"))

def active(s,revision):
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A kiválasztott változat elavult.")
    return r

def record_for(s,revision):
    return next((x for x in reversed(s.get("deliverySimulations",[])) if x["revision"]==revision and not x.get("archived")),None)

def simulate(p,s,revision,action,values,confirmation):
    r=active(s,revision)
    if confirmation!="confirmed":raise ValueError("A felhasználó szimulációs megerősítése szükséges.")
    record=record_for(s,revision)
    if action=="reset":
        if record:record["archived"]=True;e.save(p,s)
        return
    package=exact_package(s,r,p)
    binding=selection_binding(s,r)
    if record is not None and record.get('binding')!=binding:
        raise ValueError('A kiválasztott csomag változott. A régi próba megmarad, indíts új szimulációt.')
    if action=="private":
        if len(values)!=4 or any(x not in {"yes","no"} for x in values[:3]) or values[3]!="yes":raise ValueError("A három próbanyilatkozat és a jogok jelölése szükséges.")
        declarations=dict(zip(("kids","paid","synthetic"),[x=="yes" for x in values[:3]]))
        if record is None:
            record=dict(revision=revision,simulationOnly=True,state={},calls=[],declarations=declarations,rights=True,package=package,binding=binding)
            s.setdefault("deliverySimulations",[]).append(record);e.save(p,s)
        if record["package"]!=package or record["declarations"]!=declarations:raise ValueError("A próba adatai megváltoztak. Indíts új szimulációt.")
    elif record is None:raise ValueError("Előbb privát szimulációt készíts.")
    if record.get("simulationOnly") is not True or record["package"]!=package:raise ValueError("Elavult szimuláció; indíts újat.")
    # Do not let a saved mock record supply its own approval. Rebuild the
    # binding from the active package and the original reviewed declarations.
    saved=record.get("declarations")
    if (record.get("rights") is not True or not isinstance(saved,dict)
        or set(saved)!={"kids","paid","synthetic"} or any(type(v) is not bool for v in saved.values())):
        raise ValueError("A mentett próbanyilatkozatok hiányosak.")
    approval=e.fingerprint(d.approved_payload(package,saved,True,TARGET))
    state=record["state"]
    if state and (state.get("key")!=approval or state.get("target")!=TARGET):
        raise ValueError("A privát próba jóváhagyása eltér a kiválasztott csomagtól.")
    client=LocalMock(record,lambda:e.save(p,s))
    save=lambda _:e.save(p,s)
    if action=="private":
        d.upload(state,package,declarations,True,TARGET,approval,client,save)
    elif action=="reconcile":
        d.reconcile(state,client,save)
    elif action=="public":
        if values!=["yes","yes","yes","yes"]:raise ValueError("A négy próbaellenőrzés szükséges.")
        if state.get("phase")!="private":raise ValueError("A privát szimuláció még nem teljes.")
        remote=client.status(state["video"])
        if (remote.get("scheduled") is not False or remote.get("processed") is not True
            or remote.get("captionReady") is not True or not state.get("captionID")
            or remote.get("captionID")!=state["captionID"]):
            raise ValueError("A próba feldolgozása, időzítése vagy felirata nem igazolt.")
        confirm=e.fingerprint(dict(key=state["key"],video=state["video"],target=TARGET,manual=CHECKS))
        d.publish(state,TARGET,confirm,CHECKS,client,save)
    else:raise ValueError("Ismeretlen szimulációs művelet.")
    e.save(p,s)
