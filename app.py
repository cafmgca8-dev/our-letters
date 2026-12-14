import os, sys, secrets, hashlib, hmac, time, html, re, csv, io, argparse
from pathlib import Path
from urllib.parse import parse_qs
import psycopg
from psycopg.rows import dict_row
from flask import Flask
import threading

SECURE = True
TTL = 60 * 60 * 8
STYLE = ":root{color-scheme:light;--ink:#263530;--muted:#64716b;--paper:#f7f5ef;--white:#fffdfa;--green:#345c4c;--line:#e4e5dc;--soft:#eaf0e8}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 system-ui,-apple-system,BlinkMacSystemFont,'Malgun Gothic',sans-serif}a{color:var(--green);text-decoration:none}header{border-bottom:1px solid var(--line);background:var(--white)}.top{max-width:1000px;margin:auto;padding:17px 24px;display:flex;justify-content:space-between;align-items:center;gap:14px}.brand{font-weight:800;letter-spacing:-.06em;display:flex;align-items:center;gap:9px;color:var(--ink)}.logo{display:grid;place-items:center;width:33px;height:33px;border-radius:10px;background:var(--green);color:white;font-size:19px}nav{display:flex;gap:14px;align-items:center;font-size:14px}main{max-width:900px;margin:0 auto;padding:36px 24px 60px;min-height:75vh}h1,h2,p{margin:0}h1{font-size:clamp(29px,5vw,48px);line-height:1.27;letter-spacing:-.065em}h2{font-size:22px;letter-spacing:-.04em}p{color:var(--muted);margin-top:10px;word-break:keep-all}.hero{text-align:center;padding:42px 10px 46px;background:radial-gradient(ellipse at 50% 45%,#e4ebe0 0%,transparent 72%)}.eyebrow{font-size:11px;font-weight:750;letter-spacing:.15em;color:var(--green);display:block;margin-bottom:12px}.hero-icon{font-size:48px;line-height:1.1;margin:16px 0 18px;color:var(--green)}.hero p{font-size:15px;margin-top:19px}.choices{display:grid;grid-template-columns:1fr 1fr;gap:16px}.choice,.panel,.letter,.empty{background:var(--white);border:1px solid var(--line);border-radius:20px;padding:26px;box-shadow:0 5px 18px #26353005}.choice{display:block;transition:transform .16s,border-color .16s;color:var(--ink)}.choice:hover{transform:translateY(-3px);border-color:#a5b9aa}.tag{display:inline-block;background:var(--soft);border-radius:100px;padding:4px 11px;font-size:12px;color:var(--green);font-weight:700;margin-bottom:15px}.cta{display:block;font-weight:700;color:var(--green);margin-top:24px}.adminlink{text-align:center;margin-top:28px;font-size:13px}.narrow{max-width:470px;margin:24px auto}.narrow h1,.intro h1{font-size:clamp(28px,4vw,38px)}.intro{margin:10px 0 24px}.panel{margin-bottom:18px}.panel h2{margin-bottom:12px}form{display:grid;gap:15px;margin-top:20px}label{display:grid;gap:6px;font-size:14px;font-weight:650}input,textarea{width:100%;border:1px solid #d6dcd3;border-radius:10px;background:#fff;padding:12px 13px;font:inherit;font-weight:400;color:var(--ink);outline-offset:2px}textarea{resize:vertical;line-height:1.7}button{border:0;border-radius:10px;background:var(--green);color:white;font:inherit;font-weight:700;padding:12px 15px;cursor:pointer}button:hover{background:#28483b}button:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid #729380;outline-offset:3px}.inline{display:inline-flex;margin:0;gap:0}.inline button{font-size:13px;padding:6px 11px;border:1px solid var(--line);color:var(--green);background:var(--white)}.danger{margin-top:18px}.danger button{color:#9a4035}.letters{display:grid;gap:15px}.letter{position:relative;border-top:3px solid #aabfa9}.letterbody{white-space:pre-wrap;overflow-wrap:anywhere;font-size:16px;line-height:1.85}.empty{text-align:center;color:var(--muted);padding:45px 20px}.notice{padding:14px 18px;border:1px solid #c7d7c6;background:#eaf2e8;border-radius:12px;margin-bottom:18px;overflow-wrap:anywhere}.notice.error{background:#fff0ec;border-color:#edd0c7;color:#813b31}.sectiontitle{margin:30px 0 14px}.admin-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.subpanel{padding:16px;border:1px solid var(--line);border-radius:12px}.subpanel form{margin-top:8px}.studentrow{display:flex;justify-content:space-between;align-items:center;gap:12px;border-top:1px solid var(--line);padding:12px 0}.issue{border:2px solid #91ad95}footer{text-align:center;color:var(--muted);font-size:13px;padding:25px 12px 34px;border-top:1px solid var(--line)}footer small{font-size:11px}@media(max-width:620px){main{padding:24px 15px 40px}.top{padding:12px 15px}.choices,.admin-grid{grid-template-columns:1fr}.hero{padding:24px 0 32px}.choice,.panel,.letter{padding:20px}.studentrow{flex-wrap:wrap}}\n"

class DBAdapter:
    def __init__(self):
        self.conn = psycopg.connect(os.environ['DATABASE_URL'], sslmode='require', connect_timeout=8, row_factory=dict_row, prepare_threshold=None)
    def __enter__(self):
        return self
    def __exit__(self, typ, val, tb):
        try:
            if typ is None: self.conn.commit()
            else: self.conn.rollback()
        finally: self.conn.close()
    def execute(self, sql, params=()):
        if isinstance(params, dict):
            sql = re.sub(r':(\w+)', r'%(\1)s', sql)
        else:
            sql = sql.replace('?', '%s')
        sql = sql.replace('role="writer"', "role='writer'").replace('role="student"', "role='student'").replace('role="admin"', "role='admin'")
        return self.conn.execute(sql, params)
    def executescript(self, sql):
        for statement in sql.split(';'):
            if statement.strip(): self.conn.execute(statement)

def db():
    c=DBAdapter()
    try:
        c.conn.execute('SET LOCAL search_path = our_letters, pg_catalog')
        return c
    except Exception:
        c.conn.close(); raise

def hashed(value):
    salt = secrets.token_hex(16)
    return salt + ':' + hashlib.pbkdf2_hmac('sha256', value.encode(), bytes.fromhex(salt), 300000).hex()

def check(value, encoded):
    salt, expected = encoded.split(':')
    actual = hashlib.pbkdf2_hmac('sha256', value.encode(), bytes.fromhex(salt), 300000).hex()
    return hmac.compare_digest(actual, expected)

def token(n=24): return secrets.token_urlsafe(n)
def esc(v): return html.escape(str(v), quote=True)
def now(): return int(time.time())
def valid_id(v): return bool(re.fullmatch(r'[0-9]{1,20}',v))
def valid_name(v): return 1 <= len(v) <= 50 and not any(ord(ch)<32 for ch in v)
class SetupError(RuntimeError):
    pass

def init():
    with db() as c:
        c.conn.execute('SELECT pg_advisory_xact_lock(918247561)')
        c.conn.execute('CREATE SCHEMA IF NOT EXISTS our_letters')
        c.conn.execute('REVOKE ALL ON SCHEMA our_letters FROM PUBLIC')
        c.executescript('''
        CREATE TABLE IF NOT EXISTS staff(id TEXT PRIMARY KEY, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','writer')));
        CREATE TABLE IF NOT EXISTS students(id TEXT PRIMARY KEY, name TEXT NOT NULL, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS letters(id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, author TEXT NOT NULL REFERENCES staff(id), student TEXT NOT NULL REFERENCES students(id), body TEXT NOT NULL, created BIGINT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(sid TEXT PRIMARY KEY, csrf TEXT NOT NULL, role TEXT NOT NULL, uid TEXT NOT NULL, expires BIGINT NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(k TEXT PRIMARY KEY, count INTEGER NOT NULL, until BIGINT NOT NULL);
        ''')
        c.conn.execute('REVOKE ALL ON ALL TABLES IN SCHEMA our_letters FROM PUBLIC')
        if c.execute('SELECT 1 FROM staff LIMIT 1').fetchone(): return []
        if True:
            values=[os.environ.get('LETTER_INITIAL_'+uid,'') for uid in ['ADMIN','WRITER1','WRITER2','WRITER3','WRITER4','WRITER5']]
            if any(not v for v in values): raise SetupError('INIT_MISSING_PASSWORD')
            if any(not 20<=len(v)<=100 or v!=v.strip() for v in values): raise SetupError('INIT_PASSWORD_LENGTH')
            if len(set(values))!=6: raise SetupError('INIT_DUPLICATE_PASSWORD')
        creds=[]
        for uid, name, role in [('admin','관리자','admin')]+[(f'writer{i}',f'작성자 {i}','writer') for i in range(1,6)]:
            pw=os.environ.get('LETTER_INITIAL_'+uid.upper())
            if True and (not pw or len(pw)<20 or len(pw)>100): raise RuntimeError('Initial account passwords must be 20-100 characters.')
            c.execute('INSERT INTO staff VALUES(?,?,?,?)',(uid,name,hashed(pw),role)); creds.append((uid,pw))
        return creds

def session(c, cookie):
    sid=''
    for part in cookie.split(';'):
        k,sep,v=part.strip().partition('=')
        if k=='letter_session' and sep: sid=v
    if len(sid)>100: sid=''
    row=c.execute('SELECT * FROM sessions WHERE sid=? AND expires>?',(sid,now())).fetchone()
    if row: return dict(row), False
    return new_session(c), True

def new_session(c, role='guest',uid=''):
    s=dict(sid=token(),csrf=token(),role=role,uid=uid,expires=now()+TTL)
    c.execute('DELETE FROM sessions WHERE expires<=?',(now(),))
    c.execute('INSERT INTO sessions VALUES(:sid,:csrf,:role,:uid,:expires)',s)
    return s

def replace(c,s,role='guest',uid=''):
    c.execute('DELETE FROM sessions WHERE sid=?',(s['sid'],))
    return new_session(c,role,uid)

def limited(c,k):
    a=c.execute('SELECT * FROM attempts WHERE k=? AND until>?',(k,now())).fetchone()
    return bool(a and a['count']>=8)

def fail(c,k):
    c.execute('DELETE FROM attempts WHERE until<=?',(now(),))
    c.execute('INSERT INTO attempts VALUES(?,1,?) ON CONFLICT(k) DO UPDATE SET count=attempts.count+1',(k,now()+600))

def field(name,label,placeholder='',kind='text',extra=''):
    return f'<label>{esc(label)}<input name="{esc(name)}" type="{kind}" placeholder="{esc(placeholder)}" required {extra}></label>'
def form(s,action,contents,button,cls=''):
    return f'<form method="post" action="{action}" class="{cls}"><input type="hidden" name="csrf" value="{esc(s["csrf"])}">{contents}<button type="submit">{esc(button)}</button></form>'
def link(href,label,cls=''): return f'<a class="{cls}" href="{href}">{esc(label)}</a>'
def page(s,title,content,notice='',error=False):
    nav=link('/','홈')
    if s['role']!='guest': nav+=form(s,'/logout','','로그아웃','inline')
    msg=f'<div class="notice {"error" if error else ""}" role="status">{esc(notice)}</div>' if notice else ''
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{esc(title)} · 우리들의 편지</title><link rel="stylesheet" href="/style.css"></head><body><header><div class="top"><a class="brand" href="/"><span class="logo">✉</span> 우리들의 편지</a><nav>{nav}</nav></div></header><main>{msg}{content}</main><footer>우리들의 편지 · 당신에게 전하는 이야기<br><small>개인 열람 코드와 편지 내용은 다른 사람에게 공유하지 마세요.</small></footer></body></html>'''

def home(s):
    return page(s,'홈','''<section class="hero"><span class="eyebrow">A LETTER FOR YOU</span><div class="hero-icon">✉</div><h1>너에게 전하고 싶은<br>이야기가 있어.</h1><p>다섯 명의 작성자가 남긴 마음을 확인해 보세요.<br>당신에게 도착한 편지만 열어볼 수 있어요.</p></section><section class="choices"><a class="choice" href="/student"><span class="tag">학생 전용</span><h2>내 편지함</h2><p>학번, 이름, 개인 열람 코드로 확인하기</p><span class="cta">편지 확인하기 →</span></a><a class="choice" href="/writer"><span class="tag">지정 작성자 전용</span><h2>편지 쓰기</h2><p>지정된 다섯 명만 글을 작성할 수 있어요.</p><span class="cta">작성자 로그인 →</span></a></section><p class="adminlink"><a href="/admin">관리자 로그인</a></p>''')

def login(s,role,notice=''):
    if role=='student':
        fields=field('id','학번','예: 20301',extra='inputmode="numeric" maxlength="20" autocomplete="username"')+field('name','이름','예: 김학생',extra='maxlength="50" autocomplete="off"')+field('password','개인 열람 코드','관리자가 전달한 코드','password','maxlength="100" autocomplete="current-password"')
        title='내 편지함 열기'; desc='학번과 이름, 개인 열람 코드를 입력해 주세요.'
    else:
        fields=field('id','계정 ID','관리자가 전달한 ID',extra='maxlength="50" autocomplete="username"')+field('password','비밀번호','비밀번호 입력','password','maxlength="100" autocomplete="current-password"')
        title='작성자 로그인' if role=='writer' else '관리자 로그인'; desc='허가된 계정으로만 로그인할 수 있어요.'
    return page(s,title,f'<section class="panel narrow"><span class="eyebrow">PRIVATE ACCESS</span><h1>{title}</h1><p>{desc}</p>{form(s,"/login/"+role,fields,"로그인" if role!="student" else "내 편지 확인하기")}</section>',notice,bool(notice))

def inbox(c,s):
    student=c.execute('SELECT name FROM students WHERE id=?',(s['uid'],)).fetchone()
    rows=c.execute('SELECT l.body,l.created,staff.name AS author FROM letters l JOIN staff ON staff.id=l.author WHERE l.student=? ORDER BY l.created DESC,l.id DESC',(s['uid'],)).fetchall()
    items=''.join(f'<article class="letter"><span class="eyebrow">FROM. {esc(r["author"])}</span><div class="letterbody">{esc(r["body"])}</div></article>' for r in rows)
    return page(s,'내 편지함',f'<section class="intro"><span class="eyebrow">YOUR MAILBOX</span><h1>{esc(student["name"])}님에게 온 편지</h1><p>총 {len(rows)}통의 편지가 도착했어요.</p></section><section class="letters">{items or "<div class=empty>아직 도착한 편지가 없어요.</div>"}</section>')

def writer(c,s,notice='',error=False):
    me=c.execute('SELECT name FROM staff WHERE id=?',(s['uid'],)).fetchone()
    rows=c.execute('SELECT l.id,l.body,st.id AS student_id,st.name FROM letters l JOIN students st ON st.id=l.student WHERE l.author=? ORDER BY l.id DESC',(s['uid'],)).fetchall()
    fields=field('id','받는 학생 학번','예: 20301',extra='inputmode="numeric" maxlength="20"')+field('name','받는 학생 이름','예: 김학생',extra='maxlength="50"')+'<label>편지 내용<textarea name="body" rows="8" maxlength="5000" required placeholder="전하고 싶은 이야기를 적어 주세요."></textarea></label>'
    items=''.join(f'<article class="letter"><span class="eyebrow">TO. {esc(r["student_id"])} {esc(r["name"])}</span><div class="letterbody">{esc(r["body"])}</div>{form(s,"/writer/delete",f"<input type=hidden name=letter_id value={r['id']}>","이 편지 삭제","inline danger")}</article>' for r in rows)
    return page(s,'편지 쓰기',f'<section class="intro"><span class="eyebrow">WRITER STUDIO</span><h1>{esc(me["name"])}님의 편지 쓰기</h1><p>받는 학생에게만 편지가 공개됩니다.</p></section><section class="panel">{form(s,"/writer/send",fields,"편지 보내기")}</section><h2 class="sectiontitle">내가 보낸 편지 · {len(rows)}통</h2><section class="letters">{items or "<div class=empty>아직 보낸 편지가 없어요.</div>"}</section>',notice,error)

def admin(c,s,notice='',error=False,issued=None):
    staff=c.execute("SELECT id,name FROM staff WHERE role='writer' ORDER BY id").fetchall()
    students=c.execute('SELECT id,name FROM students ORDER BY id').fetchall()
    authors=''.join(f'<div class="subpanel"><strong>{esc(r["id"])}</strong>'+form(s,'/admin/writer',f'<input type="hidden" name="id" value="{esc(r["id"])}"><label>표시 이름<input name="name" value="{esc(r["name"])}" maxlength="50" required></label><label>새 비밀번호 (변경할 때만)<input type="password" name="password" minlength="12" maxlength="100" autocomplete="new-password"></label>','저장')+'</div>' for r in staff)
    issued_html=''
    if issued:
        stream=io.StringIO(); w=csv.writer(stream); w.writerow(['학번','이름','개인 열람 코드']); w.writerows(issued)
        issued_html=f'<section class="panel issue"><h2>발급된 개인 열람 코드</h2><p>이번 화면에서만 확인할 수 있어요. 복사하여 해당 학생에게 개별 전달하세요.</p><textarea readonly rows="{min(12,len(issued)+2)}">{esc(stream.getvalue())}</textarea></section>'
    student_html=''.join(f'<div class="studentrow"><span>{esc(r["id"])} · {esc(r["name"])}</span>{form(s,"/admin/reset",f"<input type=hidden name=id value={esc(r['id'])}>","코드 재발급","inline")}</div>' for r in students)
    add='<label>학생 목록 (한 줄에 학번,이름)<textarea name="roster" rows="6" maxlength="20000" required placeholder="20301,김학생\n20302,이학생"></textarea></label>'
    return page(s,'관리자',f'<section class="intro"><span class="eyebrow">ADMINISTRATION</span><h1>관리자 페이지</h1><p>작성자 5명과 열람 대상 학생을 관리합니다. 편지 내용은 이 화면에 표시하지 않습니다.</p></section>{issued_html}<section class="panel"><h2>작성자 5명 관리</h2><div class="admin-grid">{authors}</div></section><section class="panel"><h2>학생 등록 및 코드 발급</h2><p>한 번에 최대 300명. 기존 학번은 수정되지 않습니다.</p>{form(s,"/admin/students",add,"학생 등록 및 코드 발급")}</section><section class="panel"><h2>등록 학생 · {len(students)}명</h2>{student_html or "<p>등록된 학생이 없습니다.</p>"}</section><section class="panel"><h2>관리자 비밀번호 변경</h2>{form(s,"/admin/password",field("old","현재 비밀번호",kind="password",extra="maxlength=100")+field("password","새 비밀번호 (12자 이상)",kind="password",extra="minlength=12 maxlength=100 autocomplete=new-password"),"변경")}</section>',notice,error)

DUMMY = hashed(token())

def _handle_request(environ,start_response):
    path=environ.get('PATH_INFO','/'); method=environ.get('REQUEST_METHOD','GET')
    def send(body,status='200 OK',cookie=None,location=None,ctype='text/html; charset=utf-8'):
        headers=[('Content-Type',ctype),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),('Content-Security-Policy',"default-src 'none'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"),('X-Robots-Tag','noindex, nofollow')]
        if SECURE: headers.append(('Strict-Transport-Security','max-age=31536000'))
        if cookie: headers.append(('Set-Cookie','letter_session='+cookie+'; Path=/; HttpOnly; SameSite=Lax; Max-Age='+str(TTL)+('; Secure' if SECURE else '')))
        if location: headers.append(('Location',location))
        data=body.encode('utf-8'); headers.append(('Content-Length',str(len(data)))); start_response(status,headers); return [data]
    if path=='/style.css' and method=='GET': return send(STYLE,ctype='text/css; charset=utf-8')
    if method not in ('GET','POST'): return send('Method not allowed','405 Method Not Allowed')
    with db() as c:
        s,fresh=session(c,environ.get('HTTP_COOKIE',''))
        def render(content,status='200 OK'): return send(content,status,s['sid'] if fresh else None)
        def redirect(target,new=None): return send('','303 See Other',(new or s)['sid'] if new or fresh else None,target)
        if method=='GET':
            if path=='/': return redirect('/'+s['role']) if s['role']!='guest' else render(home(s))
            if path in ('/student','/writer','/admin'):
                role=path[1:]
                if s['role']==role: return render({'student':inbox,'writer':writer,'admin':admin}[role](c,s))
                if s['role']!='guest': return redirect('/'+s['role'])
                return render(login(s,role))
            return render(page(s,'페이지 없음','<section class="panel"><h1>페이지를 찾을 수 없어요.</h1></section>'),'404 Not Found')
        try: size=int(environ.get('CONTENT_LENGTH') or '0')
        except ValueError: return send('Invalid request','400 Bad Request')
        if size<0 or size>100000: return send('Request too large','413 Payload Too Large')
        if not environ.get('CONTENT_TYPE','').startswith('application/x-www-form-urlencoded'): return send('Invalid request','400 Bad Request')
        try: data=parse_qs(environ['wsgi.input'].read(size).decode('utf-8'),keep_blank_values=True,max_num_fields=20)
        except (ValueError,UnicodeError): return send('Invalid request','400 Bad Request')
        def get(k): return data.get(k,[''])[0].strip()
        if not hmac.compare_digest(get('csrf').encode(),s['csrf'].encode()): return render(page(s,'요청 오류','<section class="panel"><h1>요청이 만료되었어요.</h1><p>홈에서 다시 시도해 주세요.</p></section>'),'403 Forbidden')
        if path=='/logout': return redirect('/',replace(c,s))
        if path in ('/login/student','/login/writer','/login/admin'):
            role=path.split('/')[-1]; uid=get('id'); pw=get('password'); name=get('name')
            # Account-level and client-level limits; proxy address is intentionally not trusted.
            keys=[role+':account:'+uid[:50],role+':ip:'+environ.get('REMOTE_ADDR','')]
            if any(limited(c,k) for k in keys): return render(login(s,role,'로그인 시도가 많습니다. 10분 후 다시 시도해 주세요.'),'429 Too Many Requests')
            row=c.execute('SELECT * FROM students WHERE id=?',(uid,)).fetchone() if role=='student' else c.execute('SELECT * FROM staff WHERE id=? AND role=?',(uid,role)).fetchone()
            ok=check(pw[:100],row['password'] if row else DUMMY)
            if not row or not ok or len(pw)>100 or (role=='student' and name!=row['name']):
                for k in keys: fail(c,k)
                return render(login(s,role,'입력 정보를 확인해 주세요.'),'401 Unauthorized')
            c.execute('DELETE FROM attempts WHERE k=?',(keys[0],))
            return redirect('/'+role,replace(c,s,role,uid))
        if path.startswith('/writer/') and s['role']=='writer':
            if path=='/writer/send':
                uid=get('id'); name=get('name'); body=get('body')
                if not c.execute('SELECT 1 FROM students WHERE id=? AND name=?',(uid,name)).fetchone() or not 1<=len(body)<=5000: return render(writer(c,s,'등록된 학생 정보와 편지 내용을 확인해 주세요.',True),'400 Bad Request')
                c.execute('INSERT INTO letters(author,student,body,created) VALUES(?,?,?,?)',(s['uid'],uid,body,now()))
                return redirect('/writer')
            if path=='/writer/delete':
                lid=get('letter_id')
                if lid.isascii() and lid.isdigit() and len(lid)<=18: c.execute('DELETE FROM letters WHERE id=? AND author=?',(int(lid),s['uid']))
                return redirect('/writer')
        if path.startswith('/admin/') and s['role']=='admin':
            if path=='/admin/writer':
                uid=get('id'); name=get('name'); pw=get('password')
                if not re.fullmatch(r'writer[1-5]',uid) or not valid_name(name) or (pw and not 12<=len(pw)<=100): return render(admin(c,s,'이름 또는 비밀번호를 확인해 주세요.',True),'400 Bad Request')
                c.execute('UPDATE staff SET name=? WHERE id=? AND role="writer"',(name,uid))
                if pw:
                    c.execute('UPDATE staff SET password=? WHERE id=?',(hashed(pw),uid)); c.execute('DELETE FROM sessions WHERE role="writer" AND uid=?',(uid,))
                return redirect('/admin')
            if path=='/admin/students':
                raw=get('roster'); rows=[]
                try:
                    for row in csv.reader(io.StringIO(raw),strict=True):
                        if not row or all(not x.strip() for x in row): continue
                        if len(row)!=2: raise ValueError()
                        uid,name=map(str.strip,row)
                        if not valid_id(uid) or not valid_name(name): raise ValueError()
                        rows.append((uid,name))
                    if not 1<=len(rows)<=300 or len({r[0] for r in rows})!=len(rows): raise ValueError()
                except (ValueError,csv.Error): return render(admin(c,s,'형식은 학번,이름입니다. 중복 없이 최대 300명까지 등록하세요.',True),'400 Bad Request')
                issued=[]
                for uid,name in rows:
                    if c.execute('SELECT 1 FROM students WHERE id=?',(uid,)).fetchone(): continue
                    pw=token(9); c.execute('INSERT INTO students VALUES(?,?,?)',(uid,name,hashed(pw))); issued.append((uid,name,pw))
                return render(admin(c,s,f'{len(issued)}명 등록, 기존 학번 {len(rows)-len(issued)}명 건너뜀.',issued=issued))
            if path=='/admin/reset':
                uid=get('id'); row=c.execute('SELECT name FROM students WHERE id=?',(uid,)).fetchone()
                if not row: return render(admin(c,s,'학생을 찾을 수 없습니다.',True),'400 Bad Request')
                pw=token(9); c.execute('UPDATE students SET password=? WHERE id=?',(hashed(pw),uid)); c.execute('DELETE FROM sessions WHERE role="student" AND uid=?',(uid,)); return render(admin(c,s,'열람 코드 재발급 완료.',issued=[(uid,row['name'],pw)]))
            if path=='/admin/password':
                old=get('old'); pw=get('password'); row=c.execute('SELECT password FROM staff WHERE id=?',(s['uid'],)).fetchone()
                if not 12<=len(pw)<=100 or not check(old[:100],row['password']): return render(admin(c,s,'현재 비밀번호 또는 새 비밀번호를 확인해 주세요.',True),'400 Bad Request')
                c.execute('UPDATE staff SET password=? WHERE id=?',(hashed(pw),s['uid'])); c.execute('DELETE FROM sessions WHERE role="admin" AND uid=?',(s['uid'],)); return redirect('/admin',new_session(c))
        return render(page(s,'접근 제한','<section class="panel"><h1>이 기능을 사용할 권한이 없어요.</h1></section>'),'403 Forbidden')


# Vercel's Flask runtime invokes this WSGI app. No SQLite or local file writes.
app = Flask(__name__)
_ready = False
_lock = threading.Lock()

def setup_page(start_response, status='503 Service Unavailable', code='SETUP_REQUIRED'):
    print('OUR_LETTERS_SETUP: '+code, file=sys.stderr, flush=True)
    content = ('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>우리들의 편지</title><style>'+STYLE+'</style><main><section class="hero"><span class="eyebrow">OUR LETTERS</span><div class="hero-icon">✉</div><h1>우리들의 편지</h1><p>서비스 준비 중입니다. 관리자 설정과 데이터베이스 연결이 완료되면 이용할 수 있어요.</p><p>현재 실제 학생 정보를 입력할 수 없습니다.</p><p>진단 코드: '+esc(code)+'</p></section></main></html>').encode('utf-8')
    start_response(status,[('Content-Type','text/html; charset=utf-8'),('Cache-Control','no-store'),('X-Robots-Tag','noindex, nofollow'),('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"),('Content-Length',str(len(content)))])
    return [content]

def dispatch(environ,start_response):
    global _ready
    if not os.environ.get('DATABASE_URL'):
        return setup_page(start_response, code='DB_URL_MISSING')
    try:
        if not _ready:
            with _lock:
                if not _ready:
                    init()
                    _ready=True
        return _handle_request(environ,start_response)
    except SetupError as exc:
        return setup_page(start_response, code=str(exc))
    except psycopg.Error as exc:
        state = getattr(exc, 'sqlstate', None) or 'UNKNOWN'
        state = state if re.fullmatch(r'[A-Z0-9]{5}|UNKNOWN', state) else 'UNKNOWN'
        return setup_page(start_response, code='DB_'+state)
    except RuntimeError:
        return setup_page(start_response, code='APP_INIT_ERROR')

app.wsgi_app = dispatch
application = app

