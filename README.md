# Telegram Blog Poster (FastAPI)

API-сервис генерирует заголовок, мета-описание и пост для Telegram по заданной теме. Опционально учитывает свежие новости через Currents API.

## Эндпоинты
- `GET /heartbeat` → `{"status":"OK"}`
- `POST /generate-post` → JSON: `{"topic":"Тема поста"}`

## Переменные окружения
- `OPENAI_API_KEY` — обязательно
- `CURRENTS_API_KEY` — опционально

## Локальный запуск
```bash
pip install -r requirements.txt
uvicorn app:app --reload
