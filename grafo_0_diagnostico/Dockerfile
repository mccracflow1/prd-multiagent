FROM docker.io/library/python:3.12-slim

WORKDIR /workspace

# curl para health checks
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependencias Python desde pyproject.toml.
# En desarrollo el código se monta vía volumen (docker-compose.yml).
# Hatchling en modo editable crea un .pth que apunta a /workspace, de modo
# que cuando el volumen monta ./grafo_0_diagnostico aquí, el paquete
# grafo_0/ queda importable sin necesidad de reinstalar.
COPY pyproject.toml README.md ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e .

# En producción descomentar la siguiente línea en lugar del volumen:
# COPY . .

EXPOSE 8002

# Comando por defecto (producción/standalone).
# RELOAD deshabilitado para containers: el watchfiles puede interferir
# con el AsyncPostgresSaver si reinicia el proceso con la conexión abierta.
CMD ["python", "-m", "grafo_0"]
