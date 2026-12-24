# QadamAI

AI-платформа в Telegram для пользователей Узбекистана: 7 помощников, долговременная память с
согласием, Life Planner, задачи, напоминания, бот и Mini App на узбекском (латиница), русском и
английском.

**Стек:** Python 3.12, FastAPI, aiogram 3, SQLAlchemy 2 (async) + asyncpg, Alembic, Neon PostgreSQL,
Google Gemini (`google-genai`), React + TypeScript + Vite, Redis, Docker Compose.

```
backend/   app/{api,core,db,models,schemas,services,assistants,integrations,workers}, alembic/, tests/
bot/       handlers/, keyboards/, services/
frontend/  src/{components,pages,services,hooks,types}
docs/      AUDIT.md (что было не так), STATUS.md (что проверено)
```

| Сервис compose | Назначение |
|---|---|
| migrate | `alembic upgrade head`, выполняется один раз перед остальными |
| api | FastAPI, порт 127.0.0.1:8000 |
| worker | доставка напоминаний |
| bot | Telegram-бот (long polling) |
| web | nginx: Mini App и прокси `/api`, порт 127.0.0.1:8080 |
| redis | лимиты запросов и сигнал воркеру |
| caddy | HTTPS, только с `--profile https` |

PostgreSQL-контейнера нет: база — Neon.

## 1. Получить ключи

1. **Neon** (neon.tech): создайте проект, нажмите Connect и скопируйте строку подключения целиком.
2. **Gemini**: ключ на https://aistudio.google.com/apikey.
3. **Telegram**: у @BotFather выполните `/newbot` и сохраните токен.

## 2. Запуск на Windows

Нужны Docker Desktop (с WSL 2) и VS Code. В PowerShell из папки проекта:

```powershell
Copy-Item .env.example .env
notepad .env      # DATABASE_URL, GEMINI_API_KEY, TELEGRAM_BOT_TOKEN
docker compose up -d --build
docker compose ps
docker compose logs -f api bot worker
curl.exe http://localhost:8000/health/ready     # {"status":"ready"}
```

Бот работает сразу: напишите ему `/start`. Mini App внутри Telegram требует публичного
HTTPS-адреса. Для проверки с компьютера подойдёт туннель на порт 8080 (например
`cloudflared tunnel --url http://localhost:8080`); впишите выданный адрес в `WEBAPP_URL` и
выполните `docker compose up -d`.

### Разработка без Docker

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
# в других терминалах (с активированным venv):
python -m app.workers.reminders                 # из backend\
cd ..; $env:PYTHONPATH="backend;."; python -m bot.main
# фронтенд (Node 22.12+):
cd frontend; npm ci; npm run dev
```

## 3. Развёртывание на VPS

1. Ubuntu-сервер с Docker Engine и плагином Compose. Регион Neon выбирайте ближе к серверу.
2. Направьте A-запись домена на IP сервера, откройте порты 80 и 443.
3. Скопируйте проект, создайте `.env`, задайте:
   ```
   APP_ENV=production
   DOMAIN=app.example.uz
   WEBAPP_URL=https://app.example.uz
   ```
4. `chmod 600 .env && docker compose --profile https up -d --build` — Caddy сам получит сертификат.
5. В @BotFather можно добавить тот же адрес в настройках Mini App.

Обновление: заменить файлы и снова выполнить ту же команду `up`; миграции применятся сами.

## 4. Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `DATABASE_URL` | — (обязательна) | строка Neon; `sslmode`, `channel_binding`, pooler обрабатываются сами |
| `DATABASE_URL_DIRECT` | из `DATABASE_URL` без `-pooler` | адрес для миграций |
| `GEMINI_API_KEY` | — (обязательна) | ключ Gemini |
| `TELEGRAM_BOT_TOKEN` | — (обязательна) | токен бота и проверка initData |
| `GEMINI_MODEL` | `gemini-3.8-flash` | модель |
| `AI_PROVIDER` | `gemini` | провайдер AI |
| `AI_TIMEOUT_SECONDS` | 60 | тайм-аут запроса (в стриме — между фрагментами) |
| `AI_MAX_RETRIES` | 3 | повторы с экспоненциальной паузой |
| `AI_MAX_OUTPUT_TOKENS` | 8192 | предел ответа |
| `AI_MAX_CONTEXT_CHARS` | 24000 | бюджет истории в запросе, символы |
| `AI_HISTORY_MESSAGES` | 20 | максимум сообщений в запросе |
| `APP_ENV` | `local` (в примере `production`) | `production` отключает `/docs` |
| `APP_NAME` | `QadamAI` | название API |
| `LOG_LEVEL` | `INFO` | уровень логов |
| `DEFAULT_TIMEZONE` | `Asia/Tashkent` | пояс новых пользователей |
| `WEBAPP_URL` | пусто | HTTPS-адрес Mini App |
| `TELEGRAM_BOT_USERNAME` | пусто | имя бота (сейчас справочное) |
| `INIT_DATA_MAX_AGE_SECONDS` | 86400 | срок действия initData |
| `DOMAIN` | пусто | домен для Caddy |
| `CORS_ORIGINS` | `http://localhost:5173` | только если фронтенд на другом домене |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | 5 / 5 | пул на каждый процесс |
| `DB_POOL_RECYCLE` | 300 | пересоздание соединений, c |
| `DB_CONNECT_TIMEOUT` | 15 | ожидание пробуждения Neon, c |
| `REDIS_URL` | в compose задан | без него лимиты в памяти, воркер опрашивает БД |
| `RATE_LIMIT_PER_MINUTE` | 120 | запросы API на пользователя |
| `AI_RATE_LIMIT_PER_MINUTE` / `_PER_DAY` | 10 / 100 | AI-запросы на пользователя |
| `REMINDER_MAX_IDLE_SECONDS` | 1800 | максимальный сон воркера с Redis |
| `REMINDER_POLL_SECONDS` | 60 | опрос без Redis |
| `VITE_API_BASE_URL` | `/api` | (сборка фронтенда) адрес API |
| `TEST_DATABASE_URL`, `TEST_REDIS_URL` | — | только для тестов |

`APP_SECRET_KEY` и `TELEGRAM_WEBHOOK_SECRET` из старой версии удалены: код их не читал.

## 5. Тесты

```powershell
cd backend
pip install -e ".[dev]"
pytest                      # без БД: часть тестов пропускается
$env:TEST_DATABASE_URL="postgresql://...отдельная-ветка-neon..."
pytest                      # все тесты
```

**Внимание:** тесты очищают все таблицы в `TEST_DATABASE_URL`. Никогда не указывайте там рабочую базу.

## 6. Перед запуском для реальных людей

- **Бесплатный тариф Gemini:** по условиям Google отправленный текст используется для улучшения
  их продуктов, и его могут читать проверяющие. Для реальных пользователей включите платный тариф
  (https://ai.google.dev/gemini-api/terms) и опубликуйте политику конфиденциальности.
- **Бесплатный тариф Neon:** 100 CU-часов на проект в месяц, compute засыпает через 5 минут простоя.
  Первый запрос после сна медленнее. Следите за расходом в консоли Neon.
- **Квоты Gemini** общие на весь проект, а лимиты `AI_RATE_LIMIT_*` — на пользователя.
- **Резервные копии:** проверьте срок восстановления (history retention) на вашем тарифе Neon.

## 7. Перенос данных из старой локальной базы

Если в прежнем PostgreSQL-контейнере есть нужные данные, перенесите их в Neon через `pg_dump` /
`pg_restore`, затем выполните `alembic stamp 0001` и `alembic upgrade head`. Новой базе это не нужно.

## 8. Частые проблемы

| Симптом | Что проверить |
|---|---|
| `ai_not_configured` | ключ и `GEMINI_MODEL` |
| `database_unavailable` | `DATABASE_URL`, `docker compose logs migrate api` |
| Mini App: «Откройте внутри Telegram» | открывайте кнопкой бота, не в обычном браузере |
| Нет кнопки Mini App | `WEBAPP_URL` должен начинаться с `https://` |
| `Conflict` в логах бота | тот же токен запущен где-то ещё |
