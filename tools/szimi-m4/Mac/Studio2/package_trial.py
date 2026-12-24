"""Local version-specific YouTube draft. Technical exports cannot become real uploads."""
from pathlib import Path
import re, json, shutil, uuid
import engine as e

def check_fields(title,description,chapters,duration):
    if not title.strip() or len(title)>100 or "\n" in title:raise ValueError("A cím 1–100 karakteres legyen.")
    if len(description)>4500:raise ValueError("A leírás túl hosszú.")
    times=[]
    for line in chapters.splitlines():
        if not line.strip():continue
        match=re.fullmatch(r"(\d{1,2}:)?(\d{1,2}):(\d{2})\s+(.+)",line.strip())
        if not match:raise ValueError("Fejezetformátum: 0:00 Bevezetés")
        hours,minutes,seconds,_=match.groups()
        if int(seconds)>59 or (hours and int(minutes)>59):raise ValueError("Hibás fejezetidő.")
        times.append(int((hours or "0:")[:-1])*3600+int(minutes)*60+int(seconds))
    if times and (len(times)<3 or times[0]!=0 or any(b-a<10 for a,b in zip(times,times[1:])) or duration-times[-1]<10):
        raise ValueError("Fejezethez legalább három, 0:00-kor induló, minimum tíz másodperces rész kell. Rövid videónál hagyd üresen.")
    if len(description+"\n\n"+chapters)>5000:raise ValueError("A teljes leírás 5000 karakterig megengedett.")

def active(s,revision):
    r=next((x for x in s["revisions"] if x["id"]==revision and s["activeRevision"]==revision),None)
    if not r:raise ValueError("A kijelölt változat már nem aktív")
    return r

def artifacts(p,r):
    a={x["kind"]:x for x in r["artifacts"]}
    for kind in ("technicalPreview","draftSubtitle"):
        if not a[kind]["verified"] or e.digest(e.child(p,a[kind]["path"]))!=a[kind]["sha256"]:raise ValueError("A kiválasztott változat fájlja megváltozott.")
    return a

def brand_context(p,s,r):
    """Only a hash-verified matching review may determine final chapter timecodes."""
    from price_timeline import current
    proposal=next((x for x in reversed(s.get("brandProposals",[])) if x["revision"]==r["id"] and not x.get("stale")),None)
    if not proposal or proposal["evidenceHash"]!=e.fingerprint(current(s,r["id"])):return None,None
    review=next((x for x in reversed(s.get("brandReviews",[])) if x["revision"]==r["id"] and x["key"]==proposal["key"]),None)
    if not review or review.get("alphaAuditPassed") is not True:return None,None
    for k in ("video","subtitle"):
        if e.digest(e.child(p,review[k]))!=review[k+"Hash"]:raise ValueError("Megváltozott a márkázott előzetes.")
    return proposal["key"],proposal["props"]

def prepare(p,s,revision):
    r=active(s,revision);a=artifacts(p,r);brand_key,brand=brand_context(p,s,r)
    def run(j):
        folder=e.child(p,"work/package-"+j["id"]);folder.mkdir()
        preview=e.child(p,a["technicalPreview"]["path"])
        images=[]
        for i,portion in enumerate((.17,.43,.70)):
            t=r["duration"]*portion
            e.progress(p,s,j,f"Változatlan videóképkocka {i+1}/3",i,4)
            dest=folder/f"thumbnail-{i+1}.jpg"
            e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-n","-ss",str(t),"-i",preview,"-frames:v","1","-vf","scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2","-q:v","2",dest],capture_output=True)
            if not dest.is_file() or dest.stat().st_size==0:raise ValueError("Nem készült kép.")
            images.append(dict(path=str(dest.relative_to(p)),seconds=round(t,3),sha256=e.digest(dest),kind="original"))
        from metadata_suggest import propose
        draft=dict(id=j["id"],revision=revision,**propose(s,r,brand),brandKey=brand_key,images=images,chosen=0,technicalOnly=True,sourceHashes={k:v["sha256"] for k,v in a.items()})
        e.atomic(folder/"draft.json",draft)
        s.setdefault("packages",[]).append(draft)
        j["outputs"]=[{"path":x["path"],"sha256":x["sha256"]} for x in images]
        e.progress(p,s,j,"3 képkocka kész",4,4)
        return "Három változatlan videóképkocka elkészült. Ez helyi piszkozat, nem publikálható csomag."
    # Existing manual draft can be opened rather than overwritten.
    if any(x["revision"]==revision for x in s.get("packages",[])):return
    e.task(p,s,"package-trial",{"revision":revision,"artifacts":[v["sha256"] for v in a.values()],"brandKey":brand_key},run)

def save(p,s,revision,title,description,chapters,chosen):
    r=active(s,revision);a=artifacts(p,r)
    old=next((x for x in reversed(s.get("packages",[])) if x["revision"]==revision),None)
    if not old:raise ValueError("Előbb készítsd el az adatlapot.")
    key,brand=brand_context(p,s,r)
    if old.get("brandKey")!=key:raise ValueError("Az adatlap időzítése elavult; frissítsd az arculatos videóhoz.")
    check_fields(title,description,chapters,brand["duration"]/60 if brand else r["duration"])
    if not 0<=chosen<len(old["images"]):raise ValueError("Ismeretlen kép")
    selected=old["images"][chosen]
    if e.digest(e.child(p,selected["path"]))!=selected["sha256"]:raise ValueError("A választott kép sérült.")
    if old["sourceHashes"]!={k:v["sha256"] for k,v in a.items()}:raise ValueError("Az adatlap változata elavult.")
    draft={**old,"id":uuid.uuid4().hex,"title":title,"description":description,"chapters":chapters,"chosen":chosen}
    folder=e.child(p,"work/package-"+draft["id"]);folder.mkdir()
    e.atomic(folder/"draft.json",draft)
    (folder/"vN.txt").write_text(title+"\n"+description+"\n\n"+chapters+"\n",encoding="utf-8")
    shutil.copyfile(e.child(p,selected["path"]),folder/"thumbnail.jpg")
    draft["metadataPath"]=str((folder/"vN.txt").relative_to(p))
    draft["thumbnailPath"]=str((folder/"thumbnail.jpg").relative_to(p))
    s["packages"].append(draft)
    s["decisions"].append({"kind":"localPackage","revision":revision,"id":draft["id"],"time":e.now()})
    e.save(p,s)

def align_brand(p,s,revision):
    r=active(s,revision);a=artifacts(p,r);key,brand=brand_context(p,s,r)
    old=next((x for x in reversed(s.get("packages",[])) if x["revision"]==revision),None)
    if not old or not brand:raise ValueError("Előbb készítsd el az arculatos előzetest és a helyi adatlapot.")
    if old.get("sourceHashes")!={k:v["sha256"] for k,v in a.items()}:raise ValueError("A piszkozat forrása megváltozott.")
    if old.get("brandKey")==key:return
    from metadata_suggest import propose
    new={**old,"id":uuid.uuid4().hex,"brandKey":key,"chapters":propose(s,r,brand)["chapters"],"previousChapters":old.get("chapters",""),"suggestionNote":"A fejezetek az arculatos videó idővonalára frissültek; ellenőrizd őket. A korábbi piszkozat és a kézi cím/leírás megmaradt."}
    new.pop("metadataPath",None);new.pop("thumbnailPath",None)
    folder=e.child(p,"work/package-"+new["id"]);folder.mkdir();e.atomic(folder/"draft.json",new)
    s["packages"].append(new);e.save(p,s)

def visuals(p,s,revision):
    r=active(s,revision);a=artifacts(p,r)
    old=next((x for x in reversed(s.get("packages",[])) if x["revision"]==revision),None)
    if not old:raise ValueError("Előbb készítsd el az adatlapot.")
    if old["sourceHashes"]!={k:v["sha256"] for k,v in a.items()}:raise ValueError("Az adatlap változata elavult.")
    original=[x for x in old["images"] if x.get("kind","original")=="original"]
    if len(original)!=3:raise ValueError("Három eredeti képkocka szükséges.")
    for img in original:
        if e.digest(e.child(p,img["path"]))!=img["sha256"]:raise ValueError("Megváltozott eredeti képkocka.")
    source=e.ROOT/"Mac/Studio2/ThumbnailLayout.swift"
    from price_timeline import current
    stores=sorted({x["store"] for x in current(s,revision) if x["verified"]})
    key=e.fingerprint(dict(revision=revision,title=old["title"],images=[x["sha256"] for x in original],stores=stores,layout=e.digest(source)))
    if old.get("visualsKey")==key and len(old["images"])==6 and all(e.digest(e.child(p,x["path"]))==x["sha256"] for x in old["images"]):return
    def run(j):
        folder=e.child(p,"work/thumbnail-"+j["id"]);folder.mkdir()
        helper=folder/"thumbnail-layout"
        e.progress(p,s,j,"Három arculati indexkép · eredeti arc és kép változatlan",0,3)
        e.command(["/usr/bin/swiftc","-target","arm64-apple-macos14.0","-module-cache-path",folder/"cache",source,"-o",helper],capture_output=True)
        subtitle=" · ".join(stores[:2])
        e.command([helper,folder/"images",old["title"],subtitle,*[e.child(p,x["path"]) for x in original]],capture_output=True)
        branded=[]
        for i,img in enumerate(original,1):
            f=folder/"images"/f"brand-{i}.jpg"
            info=e.probe(f);v=next(x for x in info["streams"] if x["codec_type"]=="video")
            if (v["width"],v["height"])!=(1280,720) or not 0<f.stat().st_size<=2_000_000:raise ValueError("Hibás indexképméret.")
            branded.append(dict(path=str(f.relative_to(p)),sha256=e.digest(f),seconds=img["seconds"],kind="brand",sourceHash=img["sha256"],layout=i))
        images=original+branded
        previous=old["images"][old["chosen"]]
        chosen=next((i for i,x in enumerate(images) if x["sha256"]==previous["sha256"]),0)
        draft={**old,"id":j["id"],"images":images,"chosen":chosen,"visualsKey":key}
        # Existing saved thumbnail/metadata paths still refer to prior selection, not the new proposal.
        for k in ("thumbnailPath","metadataPath"):draft.pop(k,None)
        e.atomic(folder/"draft.json",draft)
        s["packages"].append(draft)
        j["outputs"]=[{"path":x["path"],"sha256":x["sha256"]} for x in branded]
        e.progress(p,s,j,"Három arculati kép elkészült; válassz egyet",3,3)
        return "Három helyi, 1280×720-as arculati javaslat. A korábbi képek és szöveg megmaradtak."
    e.task(p,s,"package-visuals",{"key":key},run)

def select_frame(p,s,revision,position_ms,slot):
    r=active(s,revision);a=artifacts(p,r)
    old=next((x for x in reversed(s.get("packages",[])) if x["revision"]==revision),None)
    if not old:raise ValueError("Előbb készítsd el az adatlapot.")
    if not 0<=slot<3 or not 0<=position_ms<round(r["duration"]*1000)-100:raise ValueError("Válassz érvényes képkockát a videón belül.")
    if old["sourceHashes"]!={k:v["sha256"] for k,v in a.items()}:raise ValueError("Elavult változat.")
    originals=[x for x in old["images"] if x.get("kind","original")=="original"]
    if len(originals)!=3:raise ValueError("Három eredeti képkocka szükséges.")
    for img in originals:
        if e.digest(e.child(p,img["path"]))!=img["sha256"]:raise ValueError("Megváltozott eredeti kép.")
    def run(j):
        folder=e.child(p,"work/frame-"+j["id"]);folder.mkdir()
        dest=folder/"frame.jpg"
        e.command([e.BIN/"ffmpeg","-v","error","-nostdin","-n","-ss",str(position_ms/1000),"-i",e.child(p,a["technicalPreview"]["path"]),"-frames:v","1","-vf","scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2","-q:v","2",dest],capture_output=True)
        if not dest.is_file() or dest.stat().st_size==0:raise ValueError("Nem készült kép.")
        originals[slot]=dict(path=str(dest.relative_to(p)),seconds=position_ms/1000,sha256=e.digest(dest),kind="original")
        draft={**old,"id":j["id"],"images":originals,"chosen":slot}
        for k in ("thumbnailPath","metadataPath","visualsKey"):draft.pop(k,None)
        e.atomic(folder/"draft.json",draft);s["packages"].append(draft)
        j["outputs"]=[{"path":originals[slot]["path"],"sha256":originals[slot]["sha256"]}]
        e.progress(p,s,j,"Kijelölt képkocka mentve; a régi változat megmaradt",1,1)
        return "Választott képkocka mentve. Kérhetsz új arculati változatokat."
    e.task(p,s,"package-frame",dict(draft=old["id"],position=position_ms,slot=slot),run)
