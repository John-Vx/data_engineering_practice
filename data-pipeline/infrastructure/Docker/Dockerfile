FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY data-pipeline/requirements.txt .

RUN uv pip install --system -r requirements.txt

COPY data-pipeline/src ./src/
COPY .env .

RUN mkdir -p data/raw data/processed logs reports prefect_storage

ENV PYTHONPATH=/app/src

RUN useradd -m -u 1000 appuser \
    && chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import sys; sys.exit(0)"]

CMD ["/app/.venv/bin/python", "src/data_processing/data_processing_raw.py"]