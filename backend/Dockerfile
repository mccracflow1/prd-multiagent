FROM docker.io/library/python:3.11-slim

WORKDIR /workspace

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar pyproject.toml e instalar dependencias Python.
# En desarrollo el código se monta vía volumen (docker-compose.yml).
# Se instala en modo editable para que los entry points queden disponibles;
# el volumen sobrescribe /workspace al arrancar, proveyendo el código real.
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e ".[dev]"

# En producción descomentar la siguiente línea en lugar del volumen:
# COPY . .

EXPOSE 8000 8001

# Comando por defecto: API REST.
# El servicio MCP sobreescribe esto en docker-compose con python -m backend.main_mcp
CMD ["python", "-m", "uvicorn", "backend.api.app:create_app", "--factory", \
     "--host", "0.0.0.0", "--port", "8000"]
