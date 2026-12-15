FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

# Recolecta los archivos estáticos (CSS, JS, imágenes del admin)
RUN python manage.py collectstatic --noinput

EXPOSE 8000

# Aquí ejecutamos makemigrations, migrate, creamos el usuario y arrancamos el servidor.
CMD ["sh", "-c", "python manage.py makemigrations --noinput && python manage.py migrate --noinput && python create_superuser.py && gunicorn erp_austral.wsgi:application --bind 0.0.0.0:${PORT:-8000}"]
