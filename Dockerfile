# Image de l'API DevCloud Monitor
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1. Dépendances (couche mise en cache tant que pyproject/poetry.lock ne changent pas)
RUN pip install --no-cache-dir "poetry>=2,<3" \
    && poetry config virtualenvs.create false
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root --no-interaction --no-ansi

# 2. Code de l'application
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

# 3. Ne pas tourner en root dans le conteneur
RUN useradd --create-home --uid 1000 devcloud
USER devcloud

EXPOSE 8000

# Applique les migrations puis démarre l'API
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
