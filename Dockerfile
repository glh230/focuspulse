# ─────────────────────────────────────────────
# FocusPulse — Backend Dockerfile (FastAPI)
# ─────────────────────────────────────────────
FROM python:3.11-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (for layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY .env.example .env

# Expose API port
EXPOSE 8000

# Set PYTHONPATH so imports work from /app/src
ENV PYTHONPATH=/app/src

# Run the API
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
