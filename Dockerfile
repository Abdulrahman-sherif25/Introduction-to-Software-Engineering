FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /app/database
EXPOSE 5000
CMD ["gunicorn", "--chdir", "src", "--bind", "0.0.0.0:5000", "app:app"]
