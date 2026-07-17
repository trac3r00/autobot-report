FROM python:3.11-slim

LABEL org.opencontainers.image.title="autobot-report" \
      org.opencontainers.image.description="Production-quality Discord bot for automated reports" \
      org.opencontainers.image.authors="Minseo-Choi <rt.cms012@gmail.com>"

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends gcc && \
    pip install --no-cache-dir -r requirements.txt && \
    apt-get purge -y --auto-remove gcc && \
    rm -rf /var/lib/apt/lists/*

COPY autobot_report/ ./autobot_report/

RUN useradd -m -u 1000 bot && mkdir -p /app/data && chown -R bot:bot /app
USER bot

CMD ["python", "-m", "autobot_report.bot"]
