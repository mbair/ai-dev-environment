"""Measure the decoded existing AAC after final mux; no audio generation."""
import json,math,re
import engine as e

PROFILE="decoded-aac-loudness-v1"

def parse(stderr):
    blocks=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',stderr)
    if not blocks:raise ValueError("A kész hang hangosságmérése hiányzik.")
    data=json.loads(blocks[-1])
    try:values={name:float(data[key]) for name,key in (("lufs","input_i"),("truePeakDBTP","input_tp"),("rangeLU","input_lra"))}
    except (ValueError,TypeError,KeyError) as exc:raise ValueError("Hibás hangosságmérés.") from exc
    if not all(math.isfinite(x) for x in values.values()) or values["rangeLU"]<0:
        raise ValueError("A kész hangsáv néma vagy a mérés érvénytelen.")
    # ±1.5 LUFS tolerance around -16; true peak measured after AAC decode.
    passed=-17.5<=values["lufs"]<=-14.5 and values["truePeakDBTP"]<=-1.0
    return dict(profile=PROFILE,**values,passed=passed)

def measure(path):
    result=e.command([e.BIN/"ffmpeg","-hide_banner","-nostdin","-i",path,"-map","0:a:0","-vn","-af","loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json","-f","null","-"],capture_output=True)
    return parse(result.stderr.decode(errors="replace"))

def gate(metrics):
    if metrics.get("profile")!=PROFILE or metrics.get("passed") is not True:
        raise ValueError("A kész AAC hangossága vagy true peak értéke eltér a célértéktől. A próba megmarad, de nem ellenőrzött kimenet.")
