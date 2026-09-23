FROM python:3.12-slim AS builder

WORKDIR /build
COPY pyproject.toml ./
COPY app ./app
RUN pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.12-slim AS runtime

WORKDIR /app
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels \
	&& groupadd --system appgroup \
	&& useradd --system --gid appgroup --home-dir /app --shell /usr/sbin/nologin appuser \
	&& mkdir -p /app/uploads \
	&& chown -R appuser:appgroup /app
COPY --chown=appuser:appgroup app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini

USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=6 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
