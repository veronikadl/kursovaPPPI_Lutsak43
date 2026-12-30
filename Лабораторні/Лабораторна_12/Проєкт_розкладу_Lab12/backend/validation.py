import re
from datetime import time

ALLOWED_ROLES={'admin','teacher','student'}
ALLOWED_TYPES={'lecture','practice','lab'}

def validate_lesson(data):
    if not isinstance(data,dict): raise TypeError('Дані заняття мають бути об’єктом')
    required=('group_id','course_id','teacher_id','room_id','weekday','start_time','end_time','lesson_type','duration_minutes','min_capacity')
    missing=[k for k in required if k not in data]
    if missing: raise ValueError('Відсутні поля: '+', '.join(missing))
    for key in ('group_id','course_id','teacher_id','room_id','weekday','duration_minutes','min_capacity'):
        if isinstance(data[key],bool) or not isinstance(data[key],int): raise TypeError(f'{key} має бути цілим числом')
    if min(data[k] for k in ('group_id','course_id','teacher_id','room_id','duration_minutes','min_capacity'))<=0: raise ValueError('Числові параметри мають бути додатними')
    if not 1<=data['weekday']<=5: raise ValueError('День тижня має бути від 1 до 5')
    if data['lesson_type'] not in ALLOWED_TYPES: raise ValueError('Невідомий тип заняття')
    if data['duration_minutes'] not in (45,90,135,180): raise ValueError('Недопустима тривалість заняття')
    try: start=time.fromisoformat(data['start_time']); end=time.fromisoformat(data['end_time'])
    except (TypeError,ValueError): raise ValueError('Час має бути у форматі HH:MM')
    if start>=end: raise ValueError('Час завершення має бути пізніше за початок')
    return True

def find_conflicts(candidate, existing):
    validate_lesson(candidate); conflicts=[]
    for row in existing:
        if row.get('weekday')!=candidate['weekday'] or row.get('start_time')!=candidate['start_time']: continue
        if row.get('group_id')==candidate['group_id']: conflicts.append('group')
        if row.get('teacher_id')==candidate['teacher_id']: conflicts.append('teacher')
        if row.get('room_id')==candidate['room_id']: conflicts.append('room')
    return conflicts

def filter_courses(courses, query):
    q=(query or '').strip().casefold()
    return [x for x in courses if q in x['title'].casefold()] if q else list(courses)
