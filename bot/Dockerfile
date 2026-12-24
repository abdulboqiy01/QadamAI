# Сборка из корня проекта: docker build -f bot/Dockerfile .
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
COPY backend/pyproject.toml ./
COPY backend/app ./app
RUN pip install .
COPY bot ./bot
ENV PYTHONPATH=/srv
RUN useradd --system --uid 10001 qadam
USER qadam
CMD ["python", "-m", "bot.main"]
