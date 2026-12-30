from abc import ABC, abstractmethod
import csv, io, json

class SchedulingStrategy(ABC):
    @abstractmethod
    def choose(self, offering, slots, rooms, can_place):
        """Повертає допустиму пару (slot, room) або None."""

class FirstFitStrategy(SchedulingStrategy):
    """Обирає перший допустимий слот та аудиторію у визначеному порядку."""
    def choose(self, offering, slots, rooms, can_place):
        for slot in slots:
            for room in rooms:
                if room['capacity'] >= offering['min_capacity'] and can_place(slot, room):
                    return slot, room
        return None

class SmallestSuitableRoomStrategy(SchedulingStrategy):
    """Для кожного слоту шукає найменшу аудиторію достатньої місткості."""
    def choose(self, offering, slots, rooms, can_place):
        suitable=sorted((r for r in rooms if r['capacity']>=offering['min_capacity']),key=lambda r:r['capacity'])
        for slot in slots:
            for room in suitable:
                if can_place(slot,room):return slot,room
        return None

STRATEGIES={'first_fit':FirstFitStrategy,'smallest_room':SmallestSuitableRoomStrategy}
def create_strategy(name):
    try:return STRATEGIES[name]()
    except KeyError:raise ValueError(f'Невідома стратегія планування: {name}')

class ScheduleExporter(ABC):
    @abstractmethod
    def export(self, rows):pass
class CsvExporter(ScheduleExporter):
    def export(self,rows):
        out=io.StringIO();w=csv.writer(out);w.writerow(['weekday','start_time','course','group','teacher','room'])
        for x in rows:w.writerow([x['weekday'],x['start_time'],x['title'],x['group_name'],x['full_name'],x['room_code']])
        return '\ufeff'+out.getvalue()
class JsonExporter(ScheduleExporter):
    def export(self,rows):return json.dumps({'count':len(rows),'data':rows},ensure_ascii=False,indent=2)
class SummaryExporter(ScheduleExporter):
    def export(self,rows):
        return json.dumps({'total_lessons':len(rows),'groups':len({x['group_name'] for x in rows}),'teachers':len({x['full_name'] for x in rows}),'rooms':len({x['room_code'] for x in rows})},ensure_ascii=False)
class ExportCreator(ABC):
    @abstractmethod
    def create_exporter(self):pass
    def create(self,rows):return self.create_exporter().export(rows)
class CsvExportCreator(ExportCreator):
    def create_exporter(self):return CsvExporter()
class JsonExportCreator(ExportCreator):
    def create_exporter(self):return JsonExporter()
class SummaryExportCreator(ExportCreator):
    def create_exporter(self):return SummaryExporter()
EXPORT_CREATORS={'csv':CsvExportCreator,'json':JsonExportCreator,'summary':SummaryExportCreator}
def export_schedule(rows,fmt):
    try:creator=EXPORT_CREATORS[fmt]()
    except KeyError:raise ValueError(f'Невідомий формат експорту: {fmt}')
    return creator.create(rows)
