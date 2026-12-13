FROM python:3.13-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ANTI_SLOP_DB=/data/console.sqlite3
WORKDIR /app
RUN install -d -m 0700 -o 10001 -g 10001 /data
COPY LICENSE LICENSE-CODE NOTICE ./
COPY scorer/ ./scorer/
USER 10001:10001

EXPOSE 8787
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8787/health', timeout=2).close()"]
ENTRYPOINT ["python", "-m", "scorer.console"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8787"]
