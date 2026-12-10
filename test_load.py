"""Run against a disposable local server; never against a real event."""
import concurrent.futures as cf, urllib.request as u, urllib.error, json, secrets, tempfile, subprocess, sys, os, time, socket, collections
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
 with socket.socket() as s: s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
 key='test-only-secret-123456789'; base=f'http://127.0.0.1:{port}'
 env={**os.environ,'PORT':str(port),'DATA_DIR':tmp,'ADMIN_KEY':key,'PLAYER_LIMIT':'500','PUBLIC_URL':base}
 p=subprocess.Popen([sys.executable,'server.py'],cwd=Path(__file__).parent,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 def request(path,token='',data=None,admin=False):
  req=u.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={'X-Player-Token':token,'X-Admin-Key':key if admin else '', 'Content-Type':'application/json'})
  try:
   with u.urlopen(req,timeout=40) as r: return r.status,r.read()
  except urllib.error.HTTPError as e: return e.code,e.read()
 generation=''
 def reg(i): return request('/api/register',tokens[i],{'name':f'Test Person {i}','email':f'person{i}@example.com','generation':generation})[0]
 try:
  for _ in range(100):
   try:
    if request('/health')[0]==200: break
   except OSError: time.sleep(.1)
  generation=json.loads(request('/api/config')[1])['generation']
  tokens=[secrets.token_hex(24) for _ in range(520)]; start=time.monotonic()
  with cf.ThreadPoolExecutor(max_workers=100) as pool: results=list(pool.map(reg,range(520)))
  elapsed=time.monotonic()-start; print('520 registration attempts, 100 worker threads:',dict(collections.Counter(results)),f'in {elapsed:.2f}s'); assert results.count(200)==500 and results.count(409)==20
  rows=json.loads(request('/api/admin',admin=True)[1])['players']; assert len(rows)==500 and len({r['email'] for r in rows})==500
  assert sum(r['brand'] in ['Jeep','RAM','Dodge','Chrysler','Alfa Romeo'] for r in rows)==375
  assert len({(r['brand'],r['model']) for r in rows})==33
  winner=next(i for i,r in enumerate(results) if r==200); assert reg(winner)==200
  assert request('/api/register',secrets.token_hex(24),{'name':'Duplicate','email':f'PERSON{winner}@EXAMPLE.COM','generation':generation})[0]==409
  assert request('/api/register',secrets.token_hex(24),{'name':'Bad','email':'bad'})[0]==400
  assert request('/api/admin')[0]==403 and request('/api/export')[0]==403
  assert 'email' not in json.loads(request('/api/me',tokens[winner])[1])['player']
  assert request('/api/qr',admin=True)[1].startswith(b'\x89PNG')
  assert len(request('/api/export',admin=True)[1].decode('utf-8-sig').splitlines())==501
  print('PASS: capacity, duplicate email, retry, validation, privacy, QR, CSV, 33 models, exact 75% allocation')
  def control(action,admin=True,confirm='RESET',gen=None): return request('/api/control',data={'action':action,'confirm':confirm,'generation':generation if gen is None else gen},admin=admin)
  assert control('close',False)[0]==403
  assert control('reset')[0]==409
  assert control('close')[0]==200
  assert reg(winner)==200
  assert control('reset',confirm='no')[0]==400
  assert control('reset')[0]==200
  d=json.loads(request('/api/admin',admin=True)[1]); assert not d['open'] and not d['players'] and d['generation']!=generation
  assert json.loads(request('/api/me',tokens[winner])[1])['player'] is None
  assert control('open')[0]==409
  old=generation; generation=d['generation']
  assert reg(winner)==409
  assert control('open')[0]==200
  assert request('/api/register',tokens[winner],{'name':'Old','email':'old@example.com','generation':old})[0]==409
  assert reg(winner)==200
  assert json.loads(request('/api/me',tokens[winner])[1])['player']['id']==1
  assert control('close')[0]==200
  assert reg((winner+1)%520)==409
  p.terminate(); p.wait(timeout=10)
  p=subprocess.Popen([sys.executable,'server.py'],cwd=Path(__file__).parent,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  for _ in range(100):
   try:
    if request('/health')[0]==200: break
   except OSError: time.sleep(.1)
  d=json.loads(request('/api/admin',admin=True)[1]); assert not d['open'] and len(d['players'])==1 and d['generation']==generation
  print('PASS: authenticated controls, close, confirmation, reset, stale requests, old sessions, same email reuse, IDs, restart persistence')
 finally: p.terminate(); p.wait(timeout=10)
