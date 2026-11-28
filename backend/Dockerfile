FROM python:3.12-slim
WORKDIR /app
# tzdata so the 5 pm reminder uses Indian time (TZ is set in docker-compose.yml)
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ /app/backend/
COPY frontend/ /app/frontend/
ENV DATA_DIR=/app/data PYTHONUNBUFFERED=1
WORKDIR /app/backend
EXPOSE 8000
# Render (and most hosts) pass the port in $PORT; locally it is 8000
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
