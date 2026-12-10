FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8002

CMD ["sh", "-c", "flask db upgrade && gunicorn -w 2 -b 0.0.0.0:8002 'app:create_app()'"]
