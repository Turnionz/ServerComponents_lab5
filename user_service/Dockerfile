FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8001 50051

CMD ["sh", "-c", "flask db upgrade && gunicorn -w 1 -b 0.0.0.0:8001 'app:create_app()'"]
