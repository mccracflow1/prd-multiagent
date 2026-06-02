FROM docker.io/library/python:3.12-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar proyecto e instalar dependencias Python
COPY pyproject.toml .
COPY grafo_4/ ./grafo_4/

RUN pip install --no-cache-dir -e .

# Usuario no-root
RUN useradd -m -u 1000 grafo4user
USER grafo4user

EXPOSE 8005

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8005/health || exit 1

CMD ["python", "-m", "grafo_4"]
