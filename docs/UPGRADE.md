# QadamAI upgrade · 24 December 2026

## Gemini recovery and launch

The bot now tries GEMINI_FALLBACK_MODEL (default gemini-3.5-flash-lite) after transient failures or a primary timeout of up to 12 seconds. The primary is retried after five minutes. Setting the fallback to an empty string disables it. Rate limits still use the existing retry logic. Streaming never switches after emitting content.

A later check with real Gemini and temporary Neon tables passed through aiogram. The primary timed out, the backup returned 43 for 17 + 26, and the simulated Telegram transport received that answer. Telegram polling started separately. The later regression run passed 76 tests with 20 database skips. The earlier provider failures below describe the initial audit.

## Scope and data protection

The active entry point is bot.main. Its middleware, handlers and keyboards use backend/app/models, the existing asyncpg pool, FastAPI services, assistant registry, google-genai client and separate reminder worker. I reviewed the project tree, launch configuration, environment names and presence, model definitions, Alembic chain, live schema metadata, and relevant handlers, services and tests. The legacy backend/app/bot and backend/app/db/models.py are separate from this runtime. They were left alone. I did not rebuild or exercise the frontend or miniapp. This workspace has no Git metadata. The existing .gitignore excludes .env and permits .env.example.

Neon was at revision 0002. I reviewed the SQL, applied 0003 and verified the revision on the same database. It adds users.onboarded, messages.favorite, messages.feedback and indexes ix_saved_answers and ix_user_history. Existing users retain their previous preferences, including auto mode. New accounts created by the application start with onboarding pending. Favorites point to original answers and disappear if that conversation is deleted. No production rows were cleared or copied. Downgrade is deliberately blocked to protect saved preferences. No second database was created.

## User experience

- First /start offers Uzbek, Russian and English. Returning users see the seven-button menu. Settings shows name, language and timezone. /language changes the saved preference. Telegram slash command descriptions follow the Telegram client locale.
- Ask directly. The router matches common phrases and delegates ambiguous text to Gemini with contextual instructions. /assistants remains available for older links. /new returns to general chat. /history pages through conversations and resumes with a short preview. AI context uses the existing history limits and summaries.
- Typing, thinking and composing use one temporary message. The final answer is separate, split into plain-text parts. Star or rate an answer. /favorites keyword returns up to ten matches. Unfiltered favorites have pagination.
- /memory controls consent. /remember text stores an approved fact. Use the pencil to see the full entry and the /editmemory template. Editing an old fact clears its old text-based key. Credential-pattern filters are best effort. Do not upload secrets. Ordinary chat history remains separate from personal memory.
- /plan goal or an explicit goal phrase starts the existing clarification and confirmation flow. /plans shows completed and total tasks. Use /tasks to record completion. A plan detail includes /revise, completion and confirmed deletion. Revision retains completed tasks and replaces pending tasks on confirmation. Learning support uses tutoring prompts, conversation context and plan tasks. There is no dedicated quiz score database or independently validated proficiency model. Writing prompts require placeholders for missing facts.
- /remind YYYY-MM-DD HH:MM text [daily|weekly|monthly] remains available. Common phrases such as Remind me tomorrow at 9 AM and Remind me every Monday are supported. A weekday without a time defaults to 09:00 local time. Parsing is rule-based and does not cover arbitrary dates. Review the echoed time. /timezone Asia/Tashkent changes the timezone for new schedules. Use /reminders to edit, complete or remove. /weekly opts in via the check button or out via the cross. Reports count tasks completed in the last seven days on Mondays at 09:00. The existing worker leases rows and retries. A crash after Telegram accepts delivery but before database acknowledgement can still duplicate a notification.
- Send PDF, JPEG, PNG, DOCX, UTF-8 TXT or an Ogg/Opus voice note. Ask in a caption or reply to the original upload. Files are buffered in memory up to 8 MiB, voice up to 5 minutes, extracted text up to 16,000 characters. TXT and DOCX use local extraction. Gemini receives native PDF, image and audio data. The bot retains the caption or marker and answer in history. It does not persist the raw upload. File signatures cannot guarantee valid contents.
- Current-information cues request Google Search grounding. That request excludes personal memory and chat history. Missing query metadata, sources or grounding supports cause an error. Source URLs come from returned HTTPS metadata. Answer accuracy, real search and citation quality remain unverified.
- The vacancy contract supports provider identification, filters, location, salary, employment, experience, publication time and original URL. No live provider is registered. Providing credentials alone will not activate search. The configured Web App value appears to be a placeholder and is suppressed.

## Verification

- Real Neon connection, revision check and Telegram getMe succeeded. Gemini model lookup succeeded. Live generation timed out and returned HTTP 504 and 503 across retries. Streaming also returned 503. No successful live AI answer, media analysis, grounding, reminder delivery or full Telegram polling run was verified. No messages were sent to users.
- An additional integration run used a single Neon transaction, temporary tables shaped like the existing tables, synthetic users and mocked Telegram and Gemini. It passed onboarding, switching, dispatcher restart and continuation, new chat, favorite search, feedback, answer isolation, planner, task completion, reminder creation and deletion, memory and settings. The transaction rolled back. This does not verify a committed production conversation across restarts.
- Final pytest run on Python 3.14.5 passed 74 tests with 20 skips and 7 SDK deprecation warnings. The tests use an SDK loopback server and mocks. They include startup, localization, routing, status cleanup, concurrency, parsing, weekly toggles, uploads, malformed output, search evidence and API errors. The skipped fixtures require TEST_DATABASE_URL and truncate tables. Never point them at the application database. Ruff checked changed Python files. pip check reported no broken dependencies.

## Configuration and startup

The existing .env was unchanged. Keep DATABASE_URL, DATABASE_URL_DIRECT, TELEGRAM_BOT_TOKEN, GEMINI_API_KEY, GEMINI_MODEL and existing service settings. AI_MAX_OUTPUT_TOKENS defaults to 4096 but this installation explicitly uses 8192. AI_TEMPERATURE=0.7, AI_TOP_P=0.9 and AI_TOP_K=40 are applied to recognized Gemini 2.0 and 2.5 model names. Gemini 3 uses model sampling defaults. No extra keys are needed for normal chat. WEBAPP_URL needs a real deployed HTTPS URL. HH_API_CLIENT_ID, HH_API_CLIENT_SECRET and JOOBLE_API_KEY are reserved for future provider adapters.

Run from PowerShell in the project root. The existing virtual environment is reused. Migration 0003 is already applied here.

~~~powershell
Set-Location C:\Users\user\Desktop\QadamAI
.\backend\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"
$env:PYTHONPATH = "$PWD\backend"
.\backend\.venv\Scripts\python.exe -m bot.main
~~~

Run the reminder worker in a second terminal. Use one polling process for this token.

~~~powershell
Set-Location C:\Users\user\Desktop\QadamAI
$env:PYTHONPATH = "$PWD\backend"
.\backend\.venv\Scripts\python.exe -m app.workers.reminders
~~~

For a repeatable safe local test run:

~~~powershell
Set-Location C:\Users\user\Desktop\QadamAI\backend
$env:TEST_DATABASE_URL = ""
.\.venv\Scripts\python.exe -m pytest -q
~~~

## File inventory

Created

- .env.example
- backend/alembic/versions/0003_personal.py
- backend/app/integrations/jobs.py
- backend/app/services/routing.py
- bot/handlers/library.py
- bot/services/natural.py, bot/services/uploads.py
- backend/tests/test_personal.py
- docs/UPGRADE.md

Modified

- backend/pyproject.toml
- backend/app/api/routes/account.py, backend/app/assistants/registry.py, backend/app/core/config.py
- backend/app/integrations/ai/base.py, backend/app/integrations/ai/gemini.py
- backend/app/models/chat.py, backend/app/models/user.py
- backend/app/services/ai_service.py, chat.py, context.py, memory.py, reminders.py, sensitive.py
- backend/app/workers/reminders.py, backend/tests/test_gemini.py
- bot/main.py, bot/keyboards/__init__.py
- bot/handlers/__init__.py, chat.py, memory.py, planning.py, start.py
- bot/services/dialog.py, middleware.py, texts.py
