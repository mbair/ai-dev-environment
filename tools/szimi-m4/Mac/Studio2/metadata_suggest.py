"""Conservative local metadata proposals: only confirmed scene evidence, no invented claims."""
import re
import price_timeline as prices

def clean(text,n):
    return " ".join(str(text).split())[:n].strip()

def timecode(t):
    h,m=divmod(t//60,60);s=t%60
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"

def propose(s,r,brand=None):
    title=clean(s["title"],100) or "Új videó"
    events=sorted([x for x in prices.current(s,r["id"]) if x["verified"]],key=lambda x:x["startMs"])
    stores=list(dict.fromkeys(clean(x["store"],60) for x in events if clean(x["store"],60)))
    items=list(dict.fromkeys(clean(x["name"],70) for x in events if clean(x["name"],70)))
    options=[title]
    if stores:
        label=" és ".join(stores[:2])
        for option in (f"{title} · {label}",f"{label} – {title}"):
            if len(option)<=100 and option not in options:options.append(option)
    description=""
    if items:
        description="A videóban bemutatott, ellenőrzött tételek: "+", ".join(items[:12])+"."
        if stores:description+="\nÜzletek: "+", ".join(stores)+"."
    chapters=[(0,"Bevezetés")]
    limit=int(brand["duration"]/60) if brand else int(r["duration"])
    for ev in events:
        ms=ev["startMs"]
        if brand:
            frame=round(ms*60/1000)
            frame+=brand["introFrames"]+(brand["hookFrames"] if brand.get("teaser") else 0) if brand.get("teaser") or frame>=brand["hookFrames"] else 0
            start=frame//60
        else:start=ms//1000
        if start-chapters[-1][0]>=10 and limit-start>=10:
            chapters.append((start,clean(ev["name"],60)))
    chapter_text="\n".join(f"{timecode(t)} {name}" for t,name in chapters) if len(chapters)>=3 else ""
    return dict(title=title,titleAlternatives=options,description=description,chapters=chapter_text,
                suggestionNote="Helyi javaslat ellenőrzött jelenetekből; a cím, szöveg és fejezetek átnézendők." if events else "Nincs ellenőrzött termékjelenet; nem találtam ki terméknevet, árat vagy fejezetet.")
