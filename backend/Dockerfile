FROM python:3.10.20-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN useradd --create-home --uid 10001 finguard

COPY requirements-ml.txt requirements-backend.txt requirements-database.txt requirements-data.txt ./
RUN python -m pip install --no-cache-dir -r requirements-backend.txt -r requirements-database.txt

COPY --chown=finguard:finguard backend ./backend
COPY --chown=finguard:finguard ml ./ml
COPY --chown=finguard:finguard configs ./configs
COPY --chown=finguard:finguard models ./models
COPY --chown=finguard:finguard database ./database
COPY --chown=finguard:finguard alembic.ini ./
COPY --chown=finguard:finguard scripts ./scripts
COPY --chown=finguard:finguard .env.example ./.env.example

USER finguard

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
