FROM python:3.11-slim

WORKDIR /app

# curl para healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Dependencias primero para aprovechar la caché de capas
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

# Código fuente
COPY . .

EXPOSE 5000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "5000"]
