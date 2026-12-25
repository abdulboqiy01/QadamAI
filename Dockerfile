FROM node:24-bookworm-slim AS frontend
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src ./src
RUN VITE_API_BASE_URL=/ npm run build -- --base=/miniapp/

FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_ENV=production
WORKDIR /srv
COPY backend/pyproject.toml ./backend/
COPY backend/app ./backend/app
RUN python -m pip install --no-cache-dir ./backend
COPY --from=frontend /ui/node_modules/@antonz/python-wasi/dist/python.wasm /tmp/python.wasm
RUN python -m app.services.python_worker --build /tmp/python.wasm
COPY bot ./bot
COPY --from=frontend /ui/dist ./web
RUN useradd --system --uid 10001 qadam
USER qadam
EXPOSE 10000
CMD ["sh", "-c", "exec python -m uvicorn bot.render:app --host 0.0.0.0 --port \"${PORT:-10000}\""]
