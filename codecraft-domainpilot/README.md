# CodeCraft DomainPilot

**منصة إدارة الدومينات والمواقع للشركات** — من تطوير CodeCraft.

![DomainPilot](docs/marketing/DomainPilot-poster.png)

## ماذا يفعل النظام؟
- سجل كامل لكل النطاقات: المسجّل، تاريخ التسجيل والانتهاء، التجديد التلقائي، التكلفة والعملة.
- متابعة شهادات SSL مع عدّاد الأيام المتبقية.
- سجلات DNS لكل نطاق (A, AAAA, CNAME, MX, TXT, NS, SRV, CAA).
- بيانات الاستضافة: المزود، IP السيرفر، خوادم الأسماء.
- العملاء/الأقسام وربط كل نطاق بمالكه.
- لوحة تحكم: إجمالي، نشط، قريب الانتهاء، منتهٍ، توزيع الحالات، تكلفة التجديد، آخر النشاطات.
- تنبيهات بالبريد يومياً قبل 30 و7 أيام، وتحويل المنتهي تلقائياً إلى "منتهي".
- زر "تجديد سنة" بضغطة واحدة.
- بحث وفلترة (الحالة، قرب الانتهاء، العميل) وتصدير CSV يفتح في Excel بالعربية.
- تقارير تنفيذية للمدير: خطة التجديد 12 شهراً، حسب العميل، حسب المسجّل، حسب الموظف، مع الطباعة PDF.
- صلاحيات: الموظف يرى نطاقاته فقط، والمدير يرى الكل. سجل نشاط لكل عملية.
- واجهة عربية RTL متجاوبة مع الجوال، بدون أي اعتماد على CDN (تعمل حتى مع إنترنت ضعيف).
- الاسم والشعار والهاتف قابلة للتغيير من ملف `.env` لكل عميل (White-label).

## التشغيل محلياً (للتجربة)
```bash
python -m venv venv
venv\Scripts\activate          # ويندوز  |  source venv/bin/activate  لينكس/ماك
pip install -r requirements.txt
set DJANGO_DEBUG=True          # ويندوز  |  export DJANGO_DEBUG=True
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo     # بيانات عرض: demo / Demo@12345
python manage.py runserver
```
افتح http://127.0.0.1:8000 — بدون إعداد PostgreSQL يستخدم SQLite تلقائياً.

## أوامر مهمة
| الأمر | الوظيفة |
|---|---|
| `python manage.py createsuperuser` | إنشاء مدير النظام |
| `python manage.py seed_demo` | بيانات تجريبية للعرض على العملاء |
| `python manage.py check_expiries --dry-run` | معاينة التنبيهات بدون إرسال |
| `python manage.py test` | تشغيل الاختبارات (20 اختباراً) |

## الرفع على السيرفر
راجع [docs/DEPLOY_AR.md](docs/DEPLOY_AR.md).

## الملفات التجارية
- [docs/PRICING_AR.md](docs/PRICING_AR.md) — تقدير التكلفة وخطط البيع.
- [docs/EXECUTIVE_PITCH_AR.md](docs/EXECUTIVE_PITCH_AR.md) — نص اجتماع العرض على إدارات الشركات.
- `docs/marketing/` — صورة إعلانية ولقطات شاشة.

---
© CodeCraft — للتواصل: 0597085030
