"""Offline frame-by-frame comparison using a local reviewed technical project."""
import argparse
from pathlib import Path
import engine as e
import branded_master_trial as master
from brand_sections import ranges
from master_plan import filter_graph

def verify(p):
    state=e.load(p)
    plan,body,review,snapshot,_=master.exact_review(p,state,state["activeRevision"])
    files={}
    for file in e.child(p,"work/graphic-cache").glob("*/*.mov"):
        digest=e.digest(e.child(p,file.relative_to(p)))
        for key,expected in review["graphicHashes"].items():
            if expected==digest:
                files[key]=file
    master.verify_shared_graphics(review,files)
    args=master.compose_args(plan,e.child(p,body["video"]),snapshot/"public/intro.mp4",
                             files,e.child(p,review["video"]),1280,720)
    inputs=args[:args.index("-filter_complex")]
    index=inputs.index("-progress")
    del inputs[index:index+2]
    def frames(window):
        command=inputs+["-filter_complex",filter_graph(plan,1280,720,window),
                        "-map","[final]","-an","-f","framehash","-hash","sha256","-"]
        data=e.command(command,capture_output=True).stdout.splitlines()
        return [line.rsplit(b",",1)[-1].strip() for line in data if line.startswith(b"0,")]
    reference=frames(None)
    if len(reference)!=plan["frames"]:
        raise ValueError("A teljes referencia képkockaszáma eltér.")
    for start,end in ranges(len(reference)):
        section=frames((start,end))
        if section!=reference[start:end]:
            raise ValueError(f"Eltérő képszakasz: {start}–{end-1}")
        print(f"{start}–{end-1} OK",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    verify(parser.parse_args().project.resolve(strict=True))
