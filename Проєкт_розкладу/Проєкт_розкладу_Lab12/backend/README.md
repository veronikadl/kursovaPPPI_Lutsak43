# Backend — CampusPlan

Flask REST API для вебсистеми автоматизованого формування розкладу занять.

## Запуск

Потрібен Python 3.10+.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Відкрийте http://127.0.0.1:8000/ . Під час першого запуску створюється SQLite база `schedule.sqlite` із демонстраційними даними.

## Демонстраційний вхід

- Адміністратор: `admin@example.test` / `Admin123!`
- Викладач: `teacher@example.test` / `Teacher123!`

Вхід виконується через `POST /api/auth/login` з JSON `{ "email": "...", "password": "..." }`. Відповідь містить Bearer-токен. Операції генерації й створення записів розкладу вимагають токен адміністратора.

## Основні маршрути

- `GET /api/health`
- `POST /api/auth/login`
- `GET /api/groups`, `/api/teachers`, `/api/courses`, `/api/rooms`, `/api/time-slots`
- `GET /api/schedule`
- `POST /api/schedule` — створення запису, захищено роллю адміністратора
- `POST /api/schedule/generate` — демонстраційний greedy-розподіл занять, захищено адміністратором
- `GET /api/schedule/export.csv`

Сервер перевіряє накладки груп, викладачів та аудиторій і місткість кімнати. Помилки повертаються в JSON з HTTP статусами 400, 401, 403, 404 або 409.

## Структура

- `app.py` — Flask-маршрути, токени, валідація й бізнес-логіка.
- `schema.sql` — SQLite DDL та обмеження цілісності.
- `requirements.txt` — Flask.
- `../frontend/` — браузерний клієнт-прототип із mock API для лабораторної 6–7.

Генератор є навчальним жадібним алгоритмом, а не оптимізатором глобальної якості розкладу. OR-Tools може бути підключений в окремому етапі, коли будуть визначені всі жорсткі та бажані обмеження. Секрет і демонстраційні паролі призначені лише для локального запуску.

## Перевірки лабораторної 11

Запустити модульні й інтеграційні перевірки командою python test_lab11.py з теки backend. 10 перевірок валідації та 3 SQLite перевірки пройшли. Для HTTP-тестування спочатку встановіть Flask і запустіть python app.py; функціональні тест-кейси наведені у звіті.


## Рефакторинг лабораторної 12

`patterns.py` реалізує Strategy (`first_fit`, `smallest_room`) для вибору розміщення занять і Factory Method для експорту CSV, JSON та summary. Генерація приймає JSON з полем `strategy` зі значенням `first_fit` або `smallest_room`. Експорт доступний через `/api/schedule/export?format=json|summary|csv`. Перевірки: `python test_patterns.py` (13 тестів) і `python test_lab11.py` (13 регресійних перевірок).
