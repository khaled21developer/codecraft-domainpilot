# صورة بايثون خفيفة (Django 6 يحتاج Python 3.12 أو أحدث)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# تثبيت المكتبات أولاً للاستفادة من الكاش
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# نسخ المشروع
COPY . .

# مستخدم غير root للأمان
RUN useradd -m appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

# عند التشغيل: ترحيل قاعدة البيانات + تجميع الملفات الثابتة + تشغيل gunicorn
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 60 --access-logfile -"]
