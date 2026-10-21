# Production Dockerfile for AI Lead Personalizer & Hybrid RAG Engine
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    PYTHONPATH=/app

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install python package manager uv for fast dependency resolution
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy dependency files first for layer caching
COPY pyproject.toml /app/

# Install Python dependencies using uv
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy project source files
COPY lead_personalizer /app/lead_personalizer
COPY templates /app/templates
COPY static /app/static
COPY web_app.py /app/
COPY tests /app/tests

# Create output directory
RUN mkdir -p /app/output

# Run pytest during build to guarantee zero broken tests
RUN pytest tests/ -v

# Expose HTTP port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/status || exit 1

# Start production server
CMD ["uvicorn", "web_app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
