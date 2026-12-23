"""One subscription-funded visual ranking pass; return IDs only, never alter pixels."""
import json,re,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ai_router,ai_usage
from thumbnail_ai import references

def parse(text, allowed):
    match=re.search(r'\[\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\]',text)
    if not match: raise ValueError('Nincs érvényes képkockaválasztás.')
    ids=json.loads(match.group())
    if len(set(ids))!=3 or not set(ids)<=allowed: raise ValueError('Érvénytelen jelöltek.')
    return ids

def main():
    root,dest=map(Path,sys.argv[1:3])
    path=dest/'ai-plan.json';plan=json.loads(path.read_text())
    rows={r['id']:r for r in plan['portraitCandidates']}
    ai_router.auth_status()
    env=ai_router.safe_env();cli=ai_router.CLI;before=ai_usage.snapshot(cli,env)
    with tempfile.TemporaryDirectory(prefix='szimi-rank-',dir=dest) as tmp:
        result=Path(tmp)/'result.txt'
        cmd=[str(cli),'exec','--ignore-user-config','--strict-config','-c','forced_login_method="chatgpt"','-c','model_provider="openai"','-c','approval_policy="never"','--no-subagents','--no-read-memories','--web-search','disabled','--sandbox','read-only','--ephemeral','--skip-git-repo-check','--model','gpt-6.2-sol','--effort','low','--output-last-message',str(result),'--color','never','--json']
        cmd+=['--image',str(dest/'portrait-candidates.jpg')]
        for ref in references(root,plan['references']):cmd+=['--image',str(ref)]
        cmd+=['-']
        prompt=f"""The first image is a numbered contact sheet of original video frames. Subsequent images are the channel's published thumbnail style references. Assess the contact sheet visually, not by reading files. Choose three DISTINCT frame IDs from 1 to {len(rows)} with the most flattering, naturally expressive, camera-facing portraits for YouTube. Favor authentic smiles, bright eyes, clear natural expression, attractive pose as in the published reference covers. Reject awkward mid-speech expressions, closed eyes, strange mouth shape, side glances, and unflattering poses. Choose A: polished portrait, B: engaging facial expression, C: engaging portrait with clearly visible relevant products if possible. Do not edit or generate any image, use tools or publish anything. Return only JSON array [A,B,C] with numeric IDs."""
        p=subprocess.run(cmd,input=prompt,env=env,cwd=tmp,capture_output=True,text=True,timeout=150)
        after=ai_usage.snapshot(cli,env);ok=False
        try:
            if p.returncode:raise ValueError('A ChatGPT-választás sikertelen.')
            ids=parse(result.read_text(),set(rows));ok=True
        finally:ai_usage.record('gpt-6.2-sol','low',ai_usage.parse_usage(p.stdout),before,after,ok)
    plan['frames']=[{k:rows[i][k] for k in ('videoSeconds','sourceSeconds')} for i in ids]
    plan['portraitSelection']='chatgpt-visual';plan['portraitSelectedIds']=ids
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(plan,ensure_ascii=False));temp.replace(path)
    print('ChatGPT három portrét választott.')
if __name__=='__main__':
    try:main()
    except Exception:print('Indexkép: A ChatGPT portrérangsor nem érhető el; helyi jelöltek maradnak.',file=sys.stderr);sys.exit(1)
