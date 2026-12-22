FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_CONFIG=production \
    PORT=8000

WORKDIR /app

RUN useradd --create-home --uid 1000 fittrack

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/app/src
COPY --chown=fittrack:fittrack src ./src
COPY --chown=fittrack:fittrack database ./database
COPY --chown=fittrack:fittrack wsgi.py run.py ./

RUN mkdir -p /app/instance && chown fittrack:fittrack /app/instance
USER fittrack

EXPOSE 8000
VOLUME ["/app/instance"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:%s/login' % os.environ.get('PORT','8000'))" || exit 1

CMD ["sh", "-c", "python -m database.seed && exec gunicorn --bind 0.0.0.0:${PORT} --workers 2 --access-logfile - wsgi:app"]
