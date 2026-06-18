# ─── Build Stage ──────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ─── Runtime Stage ────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

RUN addgroup --system sandbox && adduser --system --ingroup sandbox sandbox

WORKDIR /app

COPY --from=builder /install /usr/local
COPY src/ ./src/
COPY config/ ./config/

# Install security/scoping tools for sandbox execution
RUN pip install --no-cache-dir RestrictedPython gunicorn

USER sandbox

EXPOSE 8090

HEALTHCHECK --interval=10s --timeout=5s --retries=3 --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8090/health')" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8090", "--workers", "2", "--timeout", "60", "src.server:app"]