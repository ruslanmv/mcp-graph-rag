FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependencies (FastAPI, Uvicorn, Neo4j, requests, pydantic)
COPY apps/mcp-knowledge/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy repo
COPY . /app
ENV PYTHONPATH=/app

EXPOSE 8001
CMD ["uvicorn", "apps.mcp-knowledge.app.main:app", "--host", "0.0.0.0", "--port", "8001"]
