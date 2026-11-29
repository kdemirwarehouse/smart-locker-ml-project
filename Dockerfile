FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LOCKER_DB=/data/smartlocker.db

WORKDIR /app
COPY pyproject.toml README.md ./
COPY smartlocker ./smartlocker
RUN pip install --no-cache-dir . && useradd --create-home app && mkdir /data && chown app /data
USER app
VOLUME /data
EXPOSE 8000

HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health')" || exit 1
CMD ["uvicorn", "smartlocker.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
