"""Official Sign in with ChatGPT OAuth + direct, subscription-authorized Responses.
No Codex token reuse, no API key or alternate billing mechanism.
"""
import base64, hashlib, hmac, http.server, json, os, secrets, subprocess, tempfile, time, urllib.parse, uuid
from pathlib import Path
import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

AUTH='https://auth.openai.com'
RESOURCE='https://api.openai.com/v1'
SCOPE='openid profile email offline_access resource.invoke chatgpt.tokens.use.direct'
DIRECT_SCOPE='chatgpt.tokens.use.direct'
DIR=Path(__file__).resolve().parent.parent/'.local'/'ai-direct-private'
HOST=DIR/'host.json'; PROFILE=DIR/'profile.json'; REGISTRATION=DIR/'registration.json'

def session():
    s=requests.Session(); s.trust_env=False; return s

def load(p):
    if not p.exists():return {}
    return json.loads(p.read_text())

def save(p, data):
    DIR.mkdir(mode=0o700,parents=True,exist_ok=True); os.chmod(DIR,0o700)
    fd,n=tempfile.mkstemp(dir=DIR,prefix='.private-')
    try:
        with os.fdopen(fd,'w') as f: json.dump(data,f);f.flush();os.fsync(f.fileno())
        os.chmod(n,0o600);os.replace(n,p)
    finally:
        if os.path.exists(n):os.unlink(n)

def b64(b):return base64.urlsafe_b64encode(b).decode().rstrip('=')
def unb64(s):return base64.urlsafe_b64decode(s+'='*(-len(s)%4))

def checked(r):
    if 200<=r.status_code<300:return r
    try:
        body=r.json(); e=body.get('error'); code=e.get('code') if isinstance(e,dict) else e
        code=code if isinstance(code,str) and len(code)<100 and all(c.isalnum() or c in '_-' for c in code) else 'ismeretlen'
    except (ValueError,AttributeError):code='ismeretlen'
    req=r.headers.get('x-request-id','')
    raise RuntimeError(f'ChatGPT közvetlen kapcsolat: HTTP {r.status_code}, {code}. '+(f'Kérés: {req}. ' if req else '')+'Nem váltottunk fizetős API-ra.')

def verify_id(token,client,nonce):
    a,b,c=token.split('.');header=json.loads(unb64(a));claims=json.loads(unb64(b))
    if header.get('alg')!='RS256':raise RuntimeError('Nem támogatott ID-token aláírás.')
    with session() as s:
        keys=checked(s.get(AUTH+'/.well-known/jwks.json',timeout=15,allow_redirects=False)).json()['keys']
    matches=[k for k in keys if k.get('kid')==header.get('kid') and k.get('kty')=='RSA' and k.get('use','sig')=='sig' and k.get('alg','RS256')=='RS256']
    if len(matches)!=1:raise RuntimeError('A ChatGPT aláírókulcsa nem ellenőrizhető.')
    k=matches[0]; key=rsa.RSAPublicNumbers(int.from_bytes(unb64(k['e']),'big'),int.from_bytes(unb64(k['n']),'big')).public_key()
    key.verify(unb64(c),(a+'.'+b).encode(),padding.PKCS1v15(),hashes.SHA256())
    aud=claims.get('aud'); audiences=[aud] if isinstance(aud,str) else aud if isinstance(aud,list) else []
    now=time.time()
    if (claims.get('iss')!=AUTH or client not in audiences or (len(audiences)>1 and claims.get('azp')!=client) or
        claims.get('azp',client)!=client or claims.get('exp',0)<now-30 or claims.get('iat',0)>now+30 or
        claims.get('nonce')!=nonce or not claims.get('sub')):
        raise RuntimeError('A ChatGPT-azonosság ellenőrzése sikertelen.')
    return claims

def exchange(params):
    with session() as s:
        return checked(s.post(AUTH+'/api/accounts/oauth/token',data=params,timeout=25,allow_redirects=False)).json()

def token_data(data,prev=None):
    prev=prev or {}; scopes=data.get('scope',' '.join(prev.get('scopes',[]))).split()
    if DIRECT_SCOPE not in scopes or 'resource.invoke' not in scopes:raise RuntimeError('A fiók nem engedélyezte a közvetlen előfizetéses AI-használatot.')
    if data.get('token_type','').lower()!='bearer' or not data.get('access_token'):raise RuntimeError('Hiányos OAuth válasz.')
    return dict(access_token=data['access_token'],refresh_token=data.get('refresh_token',prev.get('refresh_token')),id_token=data.get('id_token',prev.get('id_token')),scopes=scopes,expires_at=time.time()+int(data['expires_in']))

def connect():
    host=load(HOST)
    if not host:
        host={'id':'urn:uuid:'+str(uuid.uuid4())};save(HOST,host)
    prev=load(PROFILE); registration=load(REGISTRATION)
    client=prev.get('client_id') or registration.get('client_id') or 'dynamic_agent_client'
    state=secrets.token_urlsafe(32); nonce=secrets.token_urlsafe(32); verifier=secrets.token_urlsafe(64); callback={}
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            target=urllib.parse.urlsplit(self.path); q=urllib.parse.parse_qs(target.query)
            if target.path!='/auth/callback' or len(q.get('state',[]))!=1 or not hmac.compare_digest(q['state'][0],state):self.send_error(400);return
            if 'error' in q: callback['error']=True
            elif len(q.get('code',[]))==1: callback.update(code=q['code'][0],client_id=q.get('client_id',[client])[0])
            else:self.send_error(400);return
            self.send_response(200);self.send_header('Content-Type','text/plain; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write('Szimi Studio: a bejelentkezési válasz megérkezett. Térj vissza az alkalmazásba.'.encode())
    with http.server.HTTPServer(('127.0.0.1',0),Handler) as server:
        uri=f'http://127.0.0.1:{server.server_port}/auth/callback';server.timeout=1
        params={'client_id':client,'ext_agent_host_id':host['id'],'response_type':'code','redirect_uri':uri,'scope':SCOPE,'resource':RESOURCE,'state':state,'nonce':nonce,'code_challenge_method':'S256','code_challenge':b64(hashlib.sha256(verifier.encode()).digest())}
        if client=='dynamic_agent_client':params['agent_name_hint']='Szimi Studio'
        elif prev.get('id_token'):params['id_token_hint']=prev['id_token']
        url=AUTH+'/api/accounts/authorize?'+urllib.parse.urlencode(params)
        subprocess.run(['/usr/bin/open',url],check=True,capture_output=True)
        end=time.monotonic()+240
        while not callback and time.monotonic()<end:server.handle_request()
    if not callback or callback.get('error'):raise RuntimeError('A ChatGPT-jóváhagyás megszakadt vagy lejárt.')
    issued=callback['client_id']
    if not issued.startswith('oaiapp_') or (client!='dynamic_agent_client' and issued!=client):raise RuntimeError('Érvénytelen OAuth kliensazonosító.')
    save(REGISTRATION,{'client_id':issued})
    data=exchange({'grant_type':'authorization_code','client_id':issued,'code':callback['code'],'code_verifier':verifier,'redirect_uri':uri,'resource':RESOURCE})
    identity=verify_id(data['id_token'],issued,nonce)
    if prev and prev.get('subject')!=identity['sub']:raise RuntimeError('Másik ChatGPT-fiók került kiválasztásra.')
    record=dict(token_data(data),client_id=issued,subject=identity['sub'],email=identity.get('email',''),issuer=identity['iss'])
    save(PROFILE,record)
    return record

def access():
    p=load(PROFILE)
    if not p or DIRECT_SCOPE not in p.get('scopes',[]):raise RuntimeError('Előbb csatlakoztasd a közvetlen ChatGPT-kapcsolatot.')
    if p['expires_at']<time.time()+30:
        if not p.get('refresh_token'):raise RuntimeError('Új ChatGPT-bejelentkezés szükséges.')
        data=exchange({'grant_type':'refresh_token','client_id':p['client_id'],'refresh_token':p['refresh_token'],'resource':RESOURCE})
        # Preserve verified identity from the original OAuth registration.
        t=token_data(data,p);t['id_token']=p.get('id_token');p.update(t);save(PROFILE,p)
    return p['access_token']

def models():
    with session() as s:
        data=checked(s.get(RESOURCE+'/models',headers={'Authorization':'Bearer '+access()},timeout=20,allow_redirects=False)).json()
    return [m['slug'] for m in data.get('models',[]) if m.get('visibility')=='list' and m.get('slug')]

def status():
    p=load(PROFILE)
    if not p or DIRECT_SCOPE not in p.get('scopes',[]):return 'Közvetlen kapcsolat: nincs engedélyezve.'
    return 'Közvetlen kapcsolat: '+(p.get('email') or 'ellenőrzött ChatGPT-fiók')+' · előfizetéses hozzáférés.'

def response_usage(u):
    if not isinstance(u,dict) or not all(type(u.get(k)) is int and u[k]>=0 for k in ('input_tokens','output_tokens')):return None
    return {'input_tokens':u['input_tokens'],'output_tokens':u['output_tokens'],'cached_input_tokens':(u.get('input_tokens_details') or {}).get('cached_tokens',0),'reasoning_output_tokens':(u.get('output_tokens_details') or {}).get('reasoning_tokens',0)}

def infer(model,effort,text,instructions):
    body={'model':model,'input':[{'role':'user','content':text}],'instructions':instructions,'reasoning':{'effort':effort},'store':False,'stream':True}
    chunks=[];completed=None
    with session() as s:
        with checked(s.post(RESOURCE+'/responses',headers={'Authorization':'Bearer '+access()},json=body,stream=True,timeout=(15,100),allow_redirects=False)) as r:
            for line in r.iter_lines():
                if not line.startswith(b'data:'):continue
                payload=line[5:].strip()
                if payload==b'[DONE]':break
                event=json.loads(payload); kind=event.get('type')
                if kind=='response.output_text.delta':chunks.append(event.get('delta',''))
                if kind=='response.completed':completed=event['response'];break
                if kind in ('response.failed','response.incomplete','error'):raise RuntimeError('A közvetlen ChatGPT kérés nem fejeződött be. Nem történt API-váltás.')
    if not completed:raise RuntimeError('Nem érkezett befejezett ChatGPT-válasz.')
    if completed.get('model')!=model:raise RuntimeError('A kiszolgáló eltérő modellt jelzett; a mérés nem hasonlítható össze.')
    result=''.join(chunks).strip()
    if not result:raise RuntimeError('A közvetlen válasz üres.')
    return result,response_usage(completed.get('usage'))
