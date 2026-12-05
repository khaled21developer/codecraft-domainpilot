import random
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from domains.models import ActivityLog, Client, DNSRecord, Domain


class Command(BaseCommand):
    help = "ينشئ بيانات تجريبية للعرض على العملاء (مستخدم demo / Demo@12345)"

    def handle(self, *args, **opts):
        random.seed(7)
        admin, created = User.objects.get_or_create(username="demo", defaults={"email": "demo@example.com", "is_staff": True, "is_superuser": True})
        if created:
            admin.set_password("Demo@12345")
            admin.save()

        clients = {}
        for name, contact in [
            ("شركة النور للتجارة", "أحمد سالم"),
            ("مجموعة الريادة القابضة", "سارة يوسف"),
            ("عيادات الشفاء", "د. محمد خليل"),
            ("أكاديمية المستقبل", "ليلى حسن"),
            ("متاجر البيت الذكي", "خالد عمر"),
        ]:
            clients[name], _ = Client.objects.get_or_create(owner=admin, name=name, defaults={"contact_name": contact, "phone": "059" + str(random.randint(1000000, 9999999))})

        today = date.today()
        rows = [
            ("alnoor-trade.com", "متجر النور", "شركة النور للتجارة", 5, "Namecheap", 12.98),
            ("alnoor-trade.net", "النطاق الاحتياطي", "شركة النور للتجارة", 41, "Namecheap", 14.98),
            ("riyada-group.com", "الموقع الرسمي للمجموعة", "مجموعة الريادة القابضة", 220, "GoDaddy", 21.99),
            ("riyada-invest.com", "بوابة المستثمرين", "مجموعة الريادة القابضة", 18, "GoDaddy", 21.99),
            ("riyada-careers.com", "صفحة التوظيف", "مجموعة الريادة القابضة", -3, "GoDaddy", 21.99),
            ("shifa-clinics.com", "حجز المواعيد", "عيادات الشفاء", 2, "Cloudflare", 10.44),
            ("shifa-lab.com", "نتائج المختبر", "عيادات الشفاء", 95, "Cloudflare", 10.44),
            ("future-academy.org", "منصة التعليم", "أكاديمية المستقبل", 27, "Namecheap", 13.48),
            ("future-academy.net", "النسخة التجريبية", "أكاديمية المستقبل", 160, "Namecheap", 14.98),
            ("smart-home-store.com", "المتجر الإلكتروني", "متاجر البيت الذكي", 63, "Hostinger", 9.99),
            ("smarthome.ps", "النطاق المحلي", "متاجر البيت الذكي", 300, "PNINA", 35.00),
            ("codecraft.ps", "موقع CodeCraft", None, 140, "PNINA", 35.00),
        ]
        statuses = {"riyada-careers.com": Domain.STATUS_EXPIRED, "future-academy.net": Domain.STATUS_PENDING, "alnoor-trade.net": Domain.STATUS_SUSPENDED}
        for name, title, client, days, registrar, cost in rows:
            d, made = Domain.objects.get_or_create(name=name, defaults=dict(
                site_title=title, client=clients.get(client), owner=admin,
                status=statuses.get(name, Domain.STATUS_ACTIVE), registrar=registrar,
                registered_on=today - timedelta(days=365 * random.randint(1, 4)),
                expires_on=today + timedelta(days=days), auto_renew=days > 100,
                renewal_cost=Decimal(str(cost)), currency="USD",
                hosting_provider=random.choice(["Hetzner", "DigitalOcean", "Hostinger", "AWS"]),
                server_ip=f"203.0.113.{random.randint(2, 250)}",
                nameservers="ns1.cloudflare.com\nns2.cloudflare.com",
                ssl_expires_on=today + timedelta(days=random.choice([4, 12, 45, 80, 88])),
            ))
            if made:
                DNSRecord.objects.create(domain=d, record_type="A", host="@", value=d.server_ip)
                DNSRecord.objects.create(domain=d, record_type="CNAME", host="www", value=d.name)
                DNSRecord.objects.create(domain=d, record_type="MX", host="@", value=f"mail.{d.name}", priority=10)
                ActivityLog.objects.create(user=admin, domain=d, target=d.name, action="أضاف النطاق")

        self.stdout.write(self.style.SUCCESS("تم إنشاء البيانات التجريبية. الدخول: demo / Demo@12345"))
