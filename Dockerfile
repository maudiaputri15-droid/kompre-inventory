FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    INVENTORY_DATABASE=/app/data/inventory.db \
    INVENTORY_HOST=0.0.0.0

WORKDIR /app

RUN groupadd --system app \
    && useradd --system --gid app app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY run.py .

RUN mkdir -p /app/data \
    && chown -R app:app /app

USER app

EXPOSE 5000

CMD ["python", "run.py"]