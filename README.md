# Log Analyzer — модуль просмотра и анализа логов приложения

## Возможности
- Загрузка лог-файлов (.log, .txt) до 5 МБ
- Автоматический парсинг уровня (DEBUG/INFO/WARNING/ERROR/CRITICAL), даты и сообщения
- Статистика по уровням, топ-10 слов, список ошибок
- Фильтрация по уровню и полнотекстовый поиск
- Постраничный просмотр (50 строк/стр.)
- Удаление логов

## Стек
- Python 3.10+, Flask 3.x, Jinja2, HTML/CSS

## Запуск
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py