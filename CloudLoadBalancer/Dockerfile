FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY . .

RUN pip install --no-cache-dir --default-timeout=120 --retries 10 flask requests kubernetes mysql-connector-python waitress

EXPOSE 8000

CMD ["waitress-serve", "--listen=0.0.0.0:8000", "--threads=64", "load_balancer:app"]