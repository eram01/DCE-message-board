# Backend: Flask REST API served by gunicorn.
FROM python:3.12-slim

WORKDIR /app

# curl, for checking the API from inside the container
# (e.g. curl localhost:5000/api/health). The slim image doesn't include it.
# This layer comes before the dependency install so it stays cached;
# removing the apt lists afterwards keeps the image small.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first, in their own layer: as long as requirements.txt
# is unchanged, rebuilding after a code change reuses this cached layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Then copy the application code.
COPY app.py .

# Documentation only - the port is not published to the host (see compose).
EXPOSE 5000

# Bind to 0.0.0.0 so other containers (Nginx) can reach it.
CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
