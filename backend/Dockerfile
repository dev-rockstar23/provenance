FROM --platform=linux/amd64 python:3.11-slim

# ── WeasyPrint + python-magic system dependencies ─────────────────────────────
# WeasyPrint requires Pango, Cairo, GDK-Pixbuf for HTML→PDF rendering
# libmagic1 is required by python-magic for MIME type validation
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    libffi-dev \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ app/
COPY alembic/ alembic/
COPY alembic.ini .
COPY scripts/ scripts/

# Container disk is ephemeral; persistent evidence and reports are stored in R2.
RUN mkdir -p /tmp/secure_storage/reports

# Non-root user for security
RUN useradd -m -u 1000 provenance
RUN chown -R provenance:provenance /app /tmp/secure_storage
USER provenance

EXPOSE 8000

# Run migrations then start the server
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2"]
