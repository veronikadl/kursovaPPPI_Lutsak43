import unittest
from validation import validate_lesson,find_conflicts,filter_courses
from repository import ScheduleRepository

BASE={'group_id':1,'course_id':1,'teacher_id':1,'room_id':1,'weekday':1,'start_time':'08:30','end_time':'10:00','lesson_type':'lecture','duration_minutes':90,'min_capacity':20}
class ValidationUnitTests(unittest.TestCase):
 def test_valid_lesson(self):self.assertTrue(validate_lesson(BASE))
 def test_missing_required_field(self):
  with self.assertRaises(ValueError):validate_lesson({k:v for k,v in BASE.items() if k!='room_id'})
 def test_non_integer_id_rejected(self):
  with self.assertRaises(TypeError):validate_lesson({**BASE,'group_id':'1'})
 def test_nonpositive_capacity_rejected(self):
  with self.assertRaises(ValueError):validate_lesson({**BASE,'min_capacity':0})
 def test_weekend_day_rejected(self):
  with self.assertRaises(ValueError):validate_lesson({**BASE,'weekday':6})
 def test_invalid_lesson_type_rejected(self):
  with self.assertRaises(ValueError):validate_lesson({**BASE,'lesson_type':'exam'})
 def test_invalid_duration_rejected(self):
  with self.assertRaises(ValueError):validate_lesson({**BASE,'duration_minutes':75})
 def test_end_before_start_rejected(self):
  with self.assertRaises(ValueError):validate_lesson({**BASE,'start_time':'11:00','end_time':'10:00'})
 def test_same_group_conflict_found(self):
  row={**BASE,'entry_id':1};self.assertIn('group',find_conflicts({**BASE,'room_id':2,'teacher_id':2},[row]))
 def test_case_insensitive_search(self):self.assertEqual(len(filter_courses([{'title':'Бази даних'},{'title':'Алгоритми'}],'БАЗИ')),1)
class RepositoryIntegrationTests(unittest.TestCase):
 def setUp(self):
  self.repo=ScheduleRepository();self.g=self.repo.add_group('ІПЗ-43');self.c=self.repo.add_course('Програмна інженерія');self.t=self.repo.add_teacher('О. Петренко');self.r=self.repo.add_room('301')
 def tearDown(self):self.repo.close()
 def test_create_and_read_schedule_entry(self):
  row={**BASE,'group_id':self.g,'course_id':self.c,'teacher_id':self.t,'room_id':self.r};entry=self.repo.add_entry(row);self.assertEqual(self.repo.get_entries()[0]['entry_id'],entry)
 def test_foreign_key_rejects_unknown_group(self):
  row={**BASE,'group_id':999}
  with self.assertRaises(Exception):self.repo.add_entry(row)
 def test_schedule_entry_fields_persist(self):
  row={**BASE,'group_id':self.g,'course_id':self.c,'teacher_id':self.t,'room_id':self.r};self.repo.add_entry(row);saved=self.repo.get_entries()[0];self.assertEqual((saved['weekday'],saved['start_time'],saved['room_id']),(1,'08:30',self.r))
if __name__=='__main__':unittest.main(verbosity=2)
