import sqlite3

SCHEMA='''CREATE TABLE study_groups(group_id INTEGER PRIMARY KEY, group_name TEXT NOT NULL UNIQUE);
CREATE TABLE courses(course_id INTEGER PRIMARY KEY, title TEXT NOT NULL);
CREATE TABLE teachers(teacher_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE rooms(room_id INTEGER PRIMARY KEY, room_code TEXT NOT NULL UNIQUE);
CREATE TABLE schedule_entries(entry_id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES study_groups, course_id INTEGER NOT NULL REFERENCES courses, teacher_id INTEGER NOT NULL REFERENCES teachers, room_id INTEGER NOT NULL REFERENCES rooms, weekday INTEGER NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, lesson_type TEXT NOT NULL);'''
class ScheduleRepository:
    def __init__(self, db=':memory:'):
        self.db=db;self.con=sqlite3.connect(db);self.con.row_factory=sqlite3.Row;self.con.execute('PRAGMA foreign_keys=ON');self.con.executescript(SCHEMA)
    def add_group(self,name):
        cur=self.con.execute('INSERT INTO study_groups(group_name) VALUES(?)',(name,));self.con.commit();return cur.lastrowid
    def add_course(self,title):
        cur=self.con.execute('INSERT INTO courses(title) VALUES(?)',(title,));self.con.commit();return cur.lastrowid
    def add_teacher(self,name):
        cur=self.con.execute('INSERT INTO teachers(name) VALUES(?)',(name,));self.con.commit();return cur.lastrowid
    def add_room(self,code):
        cur=self.con.execute('INSERT INTO rooms(room_code) VALUES(?)',(code,));self.con.commit();return cur.lastrowid
    def add_entry(self,data):
        cur=self.con.execute('''INSERT INTO schedule_entries(group_id,course_id,teacher_id,room_id,weekday,start_time,end_time,lesson_type) VALUES(?,?,?,?,?,?,?,?)''',(data['group_id'],data['course_id'],data['teacher_id'],data['room_id'],data['weekday'],data['start_time'],data['end_time'],data['lesson_type']));self.con.commit();return cur.lastrowid
    def get_entries(self):return [dict(x) for x in self.con.execute('SELECT * FROM schedule_entries ORDER BY weekday,start_time')]
    def close(self):self.con.close()
