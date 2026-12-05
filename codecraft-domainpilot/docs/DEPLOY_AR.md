# دليل الرفع على السيرفر — CodeCraft DomainPilot

## الطريقة 1 (الموصى بها): Docker على أي VPS
المتطلبات: سيرفر Ubuntu 22.04/24.04 (2GB RAM يكفي)، ودومين يشير إلى IP السيرفر (سجل A).

```bash
# 1) تثبيت Docker
curl -fsSL https://get.docker.com | sh

# 2) رفع المشروع (git clone أو scp للملف المضغوط) ثم الدخول للمجلد
cd /srv/domainpilot

# 3) تجهيز الإعدادات
cp .env.example .env
nano .env        # غيّر: SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, كلمة مرور قاعدة البيانات, البريد

# 4) التشغيل
docker compose up -d --build

# 5) إنشاء حساب المدير
docker compose exec web python manage.py createsuperuser
```
تأكد من العمل: `curl http://IP-السيرفر/healthz/` يجب أن يرجع `{"status": "ok"}`.

> قبل تركيب SSL اجعل `SECURE_SSL_REDIRECT=False` مؤقتاً، ثم أعدها `True` بعد التركيب.

### تركيب شهادة SSL مجانية (HTTPS)
الأسهل: ضع Cloudflare أمام الدومين (Proxy + SSL Full) — لا يحتاج أي تعديل على السيرفر.
أو استخدم Certbot على السيرفر بدل حاوية nginx (راجع الطريقة 2، الخطوة 6).

### التحديث لاحقاً
```bash
git pull   # أو ارفع الملفات الجديدة
docker compose up -d --build
```

### النسخ الاحتياطي اليومي لقاعدة البيانات
```bash
docker compose exec -T db pg_dump -U domainpilot domainpilot | gzip > backup-$(date +%F).sql.gz
```

---

## الطريقة 2: VPS بدون Docker (Nginx + Gunicorn + systemd)
```bash
# 1) الحزم
sudo apt update && sudo apt install -y python3-venv python3-pip postgresql nginx

# 2) قاعدة البيانات
sudo -u postgres psql -c "CREATE USER domainpilot WITH PASSWORD 'كلمة-قوية';"
sudo -u postgres psql -c "CREATE DATABASE domainpilot OWNER domainpilot;"

# 3) المشروع
sudo mkdir -p /srv/domainpilot && cd /srv/domainpilot   # ضع ملفات المشروع هنا
python3 -m venv venv && venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env      # POSTGRES_HOST=localhost
venv/bin/python manage.py migrate
venv/bin/python manage.py collectstatic --noinput
venv/bin/python manage.py createsuperuser
sudo chown -R www-data:www-data /srv/domainpilot

# 4) خدمة gunicorn
sudo cp deploy/domainpilot.service /etc/systemd/system/
sudo systemctl enable --now domainpilot

# 5) Nginx (عدّل server_name أولاً)
sudo cp deploy/nginx/vps.conf /etc/nginx/sites-available/domainpilot
sudo ln -s /etc/nginx/sites-available/domainpilot /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# 6) HTTPS
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d domains.example.com

# 7) التنبيهات اليومية
crontab -e    # والصق السطر الموجود في deploy/crontab.txt
```

## قائمة الفحص قبل التسليم للعميل
- [ ] `DJANGO_DEBUG=False` و `SECRET_KEY` جديد وطويل.
- [ ] `ALLOWED_HOSTS` و `CSRF_TRUSTED_ORIGINS` فيها دومين العميل.
- [ ] HTTPS يعمل و `SECURE_SSL_REDIRECT=True`.
- [ ] إعدادات SMTP صحيحة: جرّب `python manage.py check_expiries`.
- [ ] `ALLOW_SIGNUP=False` لنسخ الشركات، والمدير يضيف الموظفين من `/admin/`.
- [ ] إضافة بريد إلكتروني لكل موظف حتى تصله التنبيهات.
- [ ] جدولة النسخ الاحتياطي.
- [ ] تغيير `PRODUCT_NAME` و `COMPANY_NAME` إن كانت نسخة باسم العميل.
