FROM docker.io/library/python:3.12-slim

WORKDIR /app

# Install uv for fast dependency management
RUN pip install uv --no-cache-dir

# Copy project files
COPY pyproject.toml .
COPY grafo_1/ grafo_1/
COPY main.py .

# Install dependencies
RUN uv pip install --system --no-cache .

EXPOSE 8003

CMD ["python", "main.py"]
