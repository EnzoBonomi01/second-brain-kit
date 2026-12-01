FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git openssh-client openssl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home --home-dir /home/app app

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY studybuddy ./studybuddy

# Runs as an unprivileged user with a read-only root filesystem (see deploy/compose.yaml).
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp \
    DB_PATH=/data/db/studybuddy.db \
    VAULT_DIR=/data/vault
USER 10001:10001

EXPOSE 8081
# WEB_TLS=self-signed (set in deploy/compose.yaml) serves HTTPS; see studybuddy/serve.py.
CMD ["python", "-m", "studybuddy.serve"]
