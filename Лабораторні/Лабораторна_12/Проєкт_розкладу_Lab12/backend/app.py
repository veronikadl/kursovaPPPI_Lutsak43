from flask import Flask, request, jsonify, send_from_directory, make_response
from pathlib import Path
import sqlite3, os, hashlib, hmac, base64, json, time, csv, io
from patterns import create_strategy, export_schedule

BASE = Path(__file__).resolve().parent
DB = Path(os.getenv('SCHEDULE_DB', BASE / 'schedule.sqlite'))
FRONT = BASE.parent / 'frontend'
SECRET = os.getenv('SCHEDULE_SECRET', 'local-demo-secret-change-before-deployment').encode()
app = Flask(__name__)

def connect():
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row; con.execute('PRAGMA foreign_keys=ON'); return con

def init_db():
    con=connect(); con.executescript((BASE/'schema.sql').read_text(encoding='utf-8'))
    if not con.execute('SELECT 1 FROM users LIMIT 1').fetchone():
        con.execute('INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)',('Адміністратор демонстраційний','admin@example.test',hash_password('Admin123!'),'admin'))
        con.execute('INSERT INTO study_groups(group_name,student_count) VALUES(?,?)',('ІПЗ-43',24))
        con.execute('INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)',('Олена Петренко','teacher@example.test',hash_password('Teacher123!'),'teacher'))
        con.execute('INSERT INTO teachers(user_id,department) VALUES(2,?)',('Інформаційних технологій',))
        con.execute('INSERT INTO courses(course_code,title,department) VALUES(?,?,?)',('SE101','Програмна інженерія','ІТ'))
        con.execute('INSERT INTO rooms(room_code,capacity,building,room_type) VALUES(?,?,?,?)',('301',30,'Корпус А','lecture'))
        con.execute("INSERT INTO time_slots(weekday,start_time,end_time) VALUES(1,'08:30','10:00')")
        con.execute("INSERT INTO course_offerings(group_id,course_id,teacher_id,lesson_type,weekly_count,duration_minutes,min_capacity) VALUES(1,1,1,'lecture',1,90,24)")
        con.commit()
    con.close()

def hash_password(password,salt=None):
    salt=salt or os.urandom(16).hex(); digest=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),180000).hex(); return salt+'$'+digest

def verify_password(password,stored):
    try:
        salt,_=stored.split('$',1); return hmac.compare_digest(hash_password(password,salt).split('$',1)[1],stored.split('$',1)[1])
    except Exception:return False

def make_token(user):
    payload=base64.urlsafe_b64encode(json.dumps({'id':user['user_id'],'role':user['role'],'exp':int(time.time())+8*3600}).encode()).decode().rstrip('='); sig=base64.urlsafe_b64encode(hmac.new(SECRET,payload.encode(),hashlib.sha256).digest()).decode().rstrip('='); return payload+'.'+sig

def current_user():
    h=request.headers.get('Authorization','')
    if not h.startswith('Bearer '):return None
    try:
        payload,sig=h[7:].split('.'); expected=base64.urlsafe_b64encode(hmac.new(SECRET,payload.encode(),hashlib.sha256).digest()).decode().rstrip('=')
        if not hmac.compare_digest(sig,expected):return None
        data=json.loads(base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)))
        if data['exp']<time.time():return None
        return data
    except Exception:return None

def fail(status,msg):return jsonify(error={'status':status,'message':msg}),status

def rows(sql,args=()):
    con=connect(); result=[dict(x) for x in con.execute(sql,args).fetchall()];con.close();return result

def conflicts(offering_id,slot_id,room_id,skip=None):
    con=connect(); offering=con.execute('SELECT group_id,teacher_id,min_capacity FROM course_offerings WHERE offering_id=?',(offering_id,)).fetchone(); slot=con.execute('SELECT weekday,start_time,end_time FROM time_slots WHERE slot_id=?',(slot_id,)).fetchone(); room=con.execute('SELECT capacity FROM rooms WHERE room_id=?',(room_id,)).fetchone()
    if not offering or not slot or not room: con.close();return ['Не знайдено заняття, слот або аудиторію']
    errs=[]
    if room['capacity']<offering['min_capacity']:errs.append('Недостатня місткість аудиторії')
    q='''SELECT se.entry_id,co.group_id,co.teacher_id,se.room_id FROM schedule_entries se JOIN course_offerings co USING(offering_id) JOIN time_slots ts USING(slot_id) WHERE ts.weekday=? AND ts.start_time=? AND ts.end_time=?'''; args=[slot['weekday'],slot['start_time'],slot['end_time']]
    if skip:q+=' AND se.entry_id<>?';args.append(skip)
    for x in con.execute(q,args):
        if x['group_id']==offering['group_id']:errs.append('Група вже має заняття у цей час')
        if x['teacher_id']==offering['teacher_id']:errs.append('Викладач вже зайнятий у цей час')
        if x['room_id']==room_id:errs.append('Аудиторія вже зайнята у цей час')
    con.close();return errs

@app.get('/')
def home():return send_from_directory(FRONT,'index.html')
@app.get('/<path:name>')
def static_files(name):
    if name.startswith('api/'):return fail(404,'Маршрут не знайдено')
    return send_from_directory(FRONT,name)
@app.get('/api/health')
def health():return jsonify(status='ok',service='schedule-api',database='sqlite')
@app.post('/api/auth/login')
def login():
    data=request.get_json(silent=True) or {}; email=str(data.get('email','')).strip().lower(); password=str(data.get('password',''))
    con=connect();user=con.execute('SELECT * FROM users WHERE lower(email)=?',(email,)).fetchone();con.close()
    if not user or not verify_password(password,user['password_hash']):return fail(401,'Неправильна електронна адреса або пароль')
    return jsonify(token=make_token(user),user={'id':user['user_id'],'name':user['full_name'],'role':user['role']})
@app.get('/api/groups')
def groups():return jsonify(data=rows('SELECT * FROM study_groups ORDER BY group_name'))
@app.get('/api/teachers')
def teachers():return jsonify(data=rows("SELECT t.teacher_id,u.full_name FROM teachers t JOIN users u USING(user_id) ORDER BY u.full_name"))
@app.get('/api/courses')
def courses():return jsonify(data=rows('SELECT * FROM courses ORDER BY title'))
@app.get('/api/rooms')
def rooms():return jsonify(data=rows('SELECT * FROM rooms ORDER BY room_code'))
@app.get('/api/time-slots')
def slots():return jsonify(data=rows('SELECT * FROM time_slots ORDER BY weekday,start_time'))
@app.get('/api/schedule')
def get_schedule():
    q='''SELECT se.entry_id,se.offering_id,ts.weekday,ts.start_time,ts.end_time,c.title AS course,g.group_name,t.full_name AS teacher,r.room_code AS room,co.lesson_type FROM schedule_entries se JOIN course_offerings co USING(offering_id) JOIN time_slots ts USING(slot_id) JOIN courses c USING(course_id) JOIN study_groups g USING(group_id) JOIN teachers te USING(teacher_id) JOIN users t USING(user_id) JOIN rooms r USING(room_id) ORDER BY ts.weekday,ts.start_time'''
    return jsonify(data=rows(q))
@app.post('/api/schedule')
def add_entry():
    user=current_user()
    if not user:return fail(401,'Потрібна автентифікація')
    if user['role']!='admin':return fail(403,'Операція доступна адміністратору')
    data=request.get_json(silent=True) or {}
    try: offering=int(data['offering_id']); slot=int(data['slot_id']); room=int(data['room_id'])
    except Exception:return fail(400,'Потрібні числові offering_id, slot_id і room_id')
    err=conflicts(offering,slot,room)
    if err:return jsonify(error={'status':409,'message':'; '.join(err)}),409
    con=connect()
    try:
        idx=con.execute('SELECT COALESCE(MAX(entry_index),0)+1 FROM schedule_entries WHERE offering_id=?',(offering,)).fetchone()[0]
        cur=con.execute('INSERT INTO schedule_entries(offering_id,slot_id,room_id,entry_index) VALUES(?,?,?,?)',(offering,slot,room,idx));con.commit();entry_id=cur.lastrowid
    except sqlite3.IntegrityError as e:con.close();return fail(409,str(e))
    con.close();return jsonify(data={'entry_id':entry_id}),201
@app.post('/api/schedule/generate')
def generate():
    user=current_user()
    if not user:return fail(401,'Потрібна автентифікація')
    if user['role']!='admin':return fail(403,'Операція доступна адміністратору')
    data=request.get_json(silent=True) or {}; strategy_name=data.get('strategy','first_fit')
    try:strategy=create_strategy(strategy_name)
    except ValueError as e:return fail(400,str(e))
    con=connect();con.execute('DELETE FROM schedule_entries');con.commit()
    offerings=con.execute('SELECT * FROM course_offerings ORDER BY offering_id').fetchall()
    slots=[dict(x) for x in con.execute('SELECT * FROM time_slots ORDER BY weekday,start_time').fetchall()]
    rooms=[dict(x) for x in con.execute('SELECT * FROM rooms ORDER BY capacity').fetchall()]
    made=0;unplaced=[]
    for offering in offerings:
        placed=0
        for _ in range(offering['weekly_count']):
            def can_place(slot,room):
                return not conflicts(offering['offering_id'],slot['slot_id'],room['room_id'])
            selected=strategy.choose(dict(offering),slots,rooms,can_place)
            if not selected:
                unplaced.append({'offering_id':offering['offering_id'],'reason':'Немає доступного слота й аудиторії'});break
            slot,room=selected
            con.execute('INSERT INTO schedule_entries(offering_id,slot_id,room_id,entry_index) VALUES(?,?,?,?)',(offering['offering_id'],slot['slot_id'],room['room_id'],placed+1));con.commit();made+=1;placed+=1
    con.close();return jsonify(strategy=strategy_name,created=made,unplaced=unplaced)
@app.get('/api/schedule/export.csv')
def export_csv():
    data=rows("SELECT ts.weekday,ts.start_time,c.title,g.group_name,u.full_name,r.room_code FROM schedule_entries se JOIN course_offerings o USING(offering_id) JOIN time_slots ts USING(slot_id) JOIN courses c USING(course_id) JOIN study_groups g USING(group_id) JOIN teachers t USING(teacher_id) JOIN users u USING(user_id) JOIN rooms r USING(room_id) ORDER BY ts.weekday,ts.start_time")
    try:body=export_schedule(data,'csv')
    except ValueError as e:return fail(400,str(e))
    resp=make_response(body);resp.headers['Content-Type']='text/csv; charset=utf-8';resp.headers['Content-Disposition']='attachment; filename=schedule.csv';return resp
@app.get('/api/schedule/export')
def export_any():
    fmt=request.args.get('format','json')
    data=rows("SELECT ts.weekday,ts.start_time,c.title,g.group_name,u.full_name,r.room_code FROM schedule_entries se JOIN course_offerings o USING(offering_id) JOIN time_slots ts USING(slot_id) JOIN courses c USING(course_id) JOIN study_groups g USING(group_id) JOIN teachers t USING(teacher_id) JOIN users u USING(user_id) JOIN rooms r USING(room_id) ORDER BY ts.weekday,ts.start_time")
    try:body=export_schedule(data,fmt)
    except ValueError as e:return fail(400,str(e))
    if fmt=='csv':
        resp=make_response(body);resp.headers['Content-Type']='text/csv; charset=utf-8';return resp
    return app.response_class(body,mimetype='application/json')
@app.errorhandler(404)
def not_found(e):return fail(404,'Маршрут не знайдено')
@app.errorhandler(500)
def server_error(e):return fail(500,'Внутрішня помилка сервера')

if __name__=='__main__':
    init_db();app.run(host='127.0.0.1',port=8000,debug=False)
