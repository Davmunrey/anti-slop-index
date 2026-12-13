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
# Check loopback directly, without environment proxies or redirects.
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --start-interval=2s --retries=3 \
    CMD ["python", "-IS", "-c", "from http.client import HTTPConnection; from urllib.parse import urlsplit; u=urlsplit('http://127.0.0.1:8787/health'); c=HTTPConnection(u.netloc,timeout=2); c.request('GET',u.path); r=c.getresponse(); raise SystemExit(0 if r.status==200 and r.read(12)==b'{\"ok\":true}' else 1)"]
ENTRYPOINT ["python", "-m", "scorer.console"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8787"]
