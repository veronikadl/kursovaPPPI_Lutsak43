import unittest,json,csv,io
from patterns import create_strategy,export_schedule,FirstFitStrategy,SmallestSuitableRoomStrategy

O={'min_capacity':20};S=[{'slot_id':1,'weekday':1}];R=[{'room_id':1,'capacity':30},{'room_id':2,'capacity':24}]
class StrategyTests(unittest.TestCase):
 def test_first_fit_chooses_first_available(self):self.assertEqual(create_strategy('first_fit').choose(O,S,R,lambda s,r:True)[1]['room_id'],1)
 def test_first_fit_skips_conflict(self):self.assertEqual(create_strategy('first_fit').choose(O,S,R,lambda s,r:r['room_id']==2)[1]['room_id'],2)
 def test_first_fit_none_when_all_conflict(self):self.assertIsNone(create_strategy('first_fit').choose(O,S,R,lambda s,r:False))
 def test_smallest_room_strategy(self):self.assertEqual(create_strategy('smallest_room').choose(O,S,R,lambda s,r:True)[1]['capacity'],24)
 def test_smallest_skips_undersized(self):self.assertEqual(create_strategy('smallest_room').choose({'min_capacity':29},S,R,lambda s,r:True)[1]['capacity'],30)
 def test_smallest_none_no_suitable_room(self):self.assertIsNone(create_strategy('smallest_room').choose({'min_capacity':40},S,R,lambda s,r:True))
 def test_unknown_strategy_rejected(self):
  with self.assertRaises(ValueError):create_strategy('random')
class ExportFactoryTests(unittest.TestCase):
 def setUp(self):self.rows=[{'weekday':1,'start_time':'08:30','title':'Бази даних','group_name':'ІПЗ-43','full_name':'О. Петренко','room_code':'301'}]
 def test_csv_factory_has_header_and_record(self):
  out=export_schedule(self.rows,'csv');self.assertIn('weekday,start_time,course,group,teacher,room',out);self.assertIn('Бази даних',out)
 def test_json_factory_roundtrip(self):self.assertEqual(json.loads(export_schedule(self.rows,'json'))['count'],1)
 def test_json_has_data(self):self.assertEqual(json.loads(export_schedule(self.rows,'json'))['data'][0]['room_code'],'301')
 def test_summary_counts_unique_resources(self):
  x=json.loads(export_schedule(self.rows,'summary'));self.assertEqual((x['total_lessons'],x['groups'],x['teachers'],x['rooms']),(1,1,1,1))
 def test_empty_summary(self):self.assertEqual(json.loads(export_schedule([],'summary'))['total_lessons'],0)
 def test_unknown_export_rejected(self):
  with self.assertRaises(ValueError):export_schedule(self.rows,'xml')
if __name__=='__main__':unittest.main(verbosity=2)
