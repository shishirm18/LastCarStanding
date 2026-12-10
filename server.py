import os, sqlite3, secrets, json, csv, io, socket, random, hmac, re, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
from contextlib import closing
BASE=Path(__file__).resolve().parent
PORT=int(os.getenv('PORT','8000')); LIMIT=int(os.getenv('PLAYER_LIMIT','500'))
if not 1<=LIMIT<=10000: raise ValueError('PLAYER_LIMIT must be 1–10000')
DATA=Path(os.getenv('DATA_DIR',str(BASE/'data'))); DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'registrations.sqlite3'
KEY=os.getenv('ADMIN_KEY')
if not KEY:
 if os.getenv('PUBLIC_URL'): raise RuntimeError('Set ADMIN_KEY for public hosting')
 keyfile=DATA/'admin.key'
 if not keyfile.exists(): keyfile.write_text(secrets.token_urlsafe(24)); keyfile.chmod(0o600)
 KEY=keyfile.read_text().strip()
if len(KEY)<16: raise ValueError('ADMIN_KEY must be at least 16 characters')
VEHICLES = [
    # Jeep
    ('Jeep', 'Wrangler', 'suv'),
    ('Jeep', 'Gladiator', 'truck'),
    ('Jeep', 'Grand Cherokee', 'suv'),
    ('Jeep', 'Compass', 'suv'),
    ('Jeep', 'Cherokee', 'suv'),

    # RAM
    ('RAM', '1500 Classic 5.7L HEMI V8', 'truck'),
    ('RAM', '1500 TRX 6.2L Supercharged', 'truck'),
    ('RAM', '1500 RHO 3.0L Hurricane', 'truck'),
    ('RAM', '2500', 'truck'),
    ('RAM', '3500', 'truck'),
    ('RAM', 'ProMaster', 'van'),

    # Dodge
    ('Dodge', 'Charger Scat Pack', 'sedan'),
    ('Dodge', 'Charger Daytona', 'sedan'),
    ('Dodge', 'Challenger', 'sedan'),
    ('Dodge', 'Durango', 'suv'),
    ('Dodge', 'Hornet', 'suv'),
    ('Dodge', 'Journey', 'suv'),

    # Chrysler
    ('Chrysler', 'Pacifica', 'van'),
    ('Chrysler', '300', 'sedan'),
    ('Chrysler', 'Voyager', 'van'),
    ('Chrysler', '200', 'sedan'),

    # Alfa Romeo
    ('Alfa Romeo', 'Stelvio', 'suv'),
    ('Alfa Romeo', 'Giulia', 'sedan'),
    ('Alfa Romeo', 'Tonale', 'suv'),
    ('Alfa Romeo', 'Giulietta', 'sedan'),

    # Ford
    ('Ford', 'F-150', 'truck'),
    ('Ford', 'Mustang', 'sedan'),

    # Toyota
    ('Toyota', 'Camry', 'sedan'),
    ('Toyota', 'RAV4', 'suv'),

    # Honda
    ('Honda', 'Civic', 'sedan'),

    # Chevrolet
    ('Chevrolet', 'Silverado', 'truck'),

    # Hyundai
    ('Hyundai', 'Tucson', 'suv'),

    # Nissan
    ('Nissan', 'Rogue', 'suv'),

]
# Historical and current models are game labels, not a current sales catalogue.
RNG=secrets.SystemRandom()
def connect():
 c=sqlite3.connect(DB,timeout=30); c.row_factory=sqlite3.Row; c.execute('PRAGMA busy_timeout=30000'); return c
with closing(connect()) as c:
 c.execute('PRAGMA journal_mode=WAL'); c.execute('CREATE TABLE IF NOT EXISTS players (id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, vehicle INTEGER NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)'); c.commit()
with closing(connect()) as c:
 c.execute('CREATE TABLE IF NOT EXISTS event_state (id INTEGER PRIMARY KEY CHECK(id=1), is_open INTEGER NOT NULL, generation TEXT NOT NULL)')
 c.execute('INSERT OR IGNORE INTO event_state VALUES(1,1,?)',(secrets.token_hex(16),)); c.commit()
def state(c):
 r=c.execute('SELECT * FROM event_state WHERE id=1').fetchone(); return {'open':bool(r['is_open']),'generation':r['generation']}
def player(r,admin=False):
 b,m,s=VEHICLES[r['vehicle']]; d=dict(id=r['id'],name=r['name'],brand=b,model=m,shape=s,created=r['created']);
 if admin: d['email']=r['email']
 return d
def safe_csv(v):
 return "'"+v if v.lstrip().startswith(('=','+','-','@')) or v.startswith(('\t','\r','\n')) else v
class Server(ThreadingHTTPServer):
 request_queue_size=512; daemon_threads=True
class Handler(BaseHTTPRequestHandler):
 def setup(self): super().setup(); self.connection.settimeout(15)
 def send(self,code,data,ctype='application/json'):
  if isinstance(data,(dict,list)): data=json.dumps(data,ensure_ascii=False).encode()
  if isinstance(data,str): data=data.encode()
  self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"); self.end_headers()
  try: self.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError): pass
 def admin(self): return hmac.compare_digest(self.headers.get('X-Admin-Key','').encode(),KEY.encode())
 def token(self): return self.headers.get('X-Player-Token','')
 def do_GET(self):
  p=urlparse(self.path).path
  if p in ('/','/admin'): return self.send(200,(BASE/'index.html').read_bytes(),'text/html; charset=utf-8')
  if p=='/health': return self.send(200,{'ok':True})
  if p=='/api/config':
   with closing(connect()) as c: return self.send(200,{'limit':LIMIT,**state(c)})
  if p=='/api/me':
   with closing(connect()) as c:
    c.execute('BEGIN'); st=state(c); r=c.execute('SELECT * FROM players WHERE token=?',(self.token(),)).fetchone()
   return self.send(200,{'player':player(r) if r else None,**st})
  if p in ('/api/admin','/api/export','/api/qr'):
   if not self.admin(): return self.send(403,{'error':'Invalid organizer key.'})
   if p=='/api/qr':
    import qrcode
    out=io.BytesIO(); qrcode.make(JOIN_URL).save(out,format='PNG'); return self.send(200,out.getvalue(),'image/png')
   with closing(connect()) as c:
    c.execute('BEGIN'); st=state(c); rows=[player(r,True) for r in c.execute('SELECT * FROM players ORDER BY id')]
   if p=='/api/admin': return self.send(200,{'players':rows,'limit':LIMIT,'join_url':JOIN_URL,**st})
   out=io.StringIO(); w=csv.writer(out); w.writerow(['Player ID','Full Name','Email','Brand','Model','Registered UTC'])
   for r in rows: w.writerow([r['id'],safe_csv(r['name']),safe_csv(r['email']),r['brand'],r['model'],r['created']])
   return self.send(200,'\ufeff'+out.getvalue(),'text/csv; charset=utf-8')
  return self.send(404,{'error':'Not found'})
 def do_POST(self):
  if self.path=='/api/control':
   if not self.admin(): return self.send(403,{'error':'Invalid organizer key.'})
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=4096: raise ValueError()
    d=json.loads(self.rfile.read(n)); action=d['action']
    if action not in ('open','close','reset') or (action=='reset' and d.get('confirm')!='RESET'): raise ValueError()
   except (ValueError,KeyError,TypeError,AttributeError): return self.send(400,{'error':'Invalid action or confirmation.'})
   try:
    with closing(connect()) as c:
     c.execute('BEGIN IMMEDIATE'); st=state(c)
     if d.get('generation')!=st['generation']: return self.send(409,{'error':'Event changed. Refresh dashboard and retry.'})
     if action=='reset':
      if st['open']: return self.send(409,{'error':'Close registration before resetting.'})
      c.execute('DELETE FROM players'); c.execute('UPDATE event_state SET is_open=0,generation=? WHERE id=1',(secrets.token_hex(16),))
     else: c.execute('UPDATE event_state SET is_open=? WHERE id=1',(int(action=='open'),))
     st=state(c); c.commit()
    return self.send(200,st)
   except sqlite3.OperationalError: return self.send(503,{'error':'Server busy. Retry.'})
  if self.path!='/api/register': return self.send(404,{'error':'Not found'})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=4096: raise ValueError()
   d=json.loads(self.rfile.read(n)); name=' '.join(d['name'].split()); email=d['email'].strip().lower(); token=self.token()
   if not 1<=len(name)<=100 or any(ord(x)<32 for x in name) or not 3<=len(email)<=254 or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+",email) or not re.fullmatch('[a-f0-9]{48}',token): raise ValueError()
  except (ValueError,KeyError,AttributeError,TypeError): return self.send(400,{'error':'Enter a valid full name and email address.'})
  try:
   with closing(connect()) as c:
    c.execute('BEGIN IMMEDIATE'); st=state(c)
    if d.get('generation')!=st['generation']: return self.send(409,{'error':'Event has changed. Refresh and register again.'})
    r=c.execute('SELECT * FROM players WHERE token=?',(token,)).fetchone()
    if r: return self.send(200,{'player':player(r),**st})
    if not st['open']: return self.send(409,{'error':'Registration is currently closed.'})
    if c.execute('SELECT 1 FROM players WHERE email=?',(email,)).fetchone(): return self.send(409,{'error':'This email is already registered. Open the original browser or contact the organizer.'})
    count=c.execute('SELECT COUNT(*) FROM players').fetchone()[0]
    if count>=LIMIT: return self.send(409,{'error':'Registration is full. Please contact the organizer.'})
    # Each block of four has exactly three Stellantis assignments, in random order.
    group_start=count-count%4
    used=c.execute('SELECT COUNT(*) FROM players WHERE id>? AND vehicle<25',(group_start,)).fetchone()[0]
    other=count%4-used
    group=RNG.choice([True]*(3-used)+[False]*(1-other))
    # Randomize among least-used models to keep the later manual game balanced.
    candidates=list(range(25) if group else range(25,len(VEHICLES)))
    counts=dict(c.execute('SELECT vehicle,COUNT(*) FROM players GROUP BY vehicle').fetchall())
    low=min(counts.get(v,0) for v in candidates); v=RNG.choice([v for v in candidates if counts.get(v,0)==low])
    cur=c.execute('INSERT INTO players(token,name,email,vehicle) VALUES(?,?,?,?)',(token,name,email,v)); r=c.execute('SELECT * FROM players WHERE id=?',(cur.lastrowid,)).fetchone(); c.commit()
   return self.send(200,{'player':player(r),**st})
  except sqlite3.OperationalError: return self.send(503,{'error':'Server busy. Please retry; your registration will not be duplicated.'})
try:
 s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(('192.0.2.1',80)); ip=s.getsockname()[0]; s.close()
except OSError: ip='127.0.0.1'
JOIN_URL=os.getenv('PUBLIC_URL',f'http://{ip}:{PORT}').rstrip('/')
if __name__=='__main__':
 print(f'Participant link: {JOIN_URL}\nOrganizer: {JOIN_URL}/admin\nOrganizer key: {KEY if not os.getenv("PUBLIC_URL") else "configured in environment"}\nCapacity: {LIMIT}',flush=True)
 import qrcode
 qrcode.make(JOIN_URL).save(DATA/'join-qr.png')
 Server(('0.0.0.0',PORT),Handler).serve_forever()
