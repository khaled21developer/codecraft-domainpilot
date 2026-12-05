from collections import defaultdict
from datetime import date, timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.db.models import Q

from domains.models import ActivityLog, Domain


class Command(BaseCommand):
    help = "يرسل تنبيهاً بالبريد لكل مسؤول عن نطاقات أو شهادات SSL قريبة الانتهاء، ويحدّث حالة النطاقات المنتهية."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=settings.EXPIRY_WARNING_DAYS, help="عدد الأيام للتنبيه المسبق")
        parser.add_argument("--dry-run", action="store_true", help="عرض النتائج بدون إرسال بريد")

    def handle(self, *args, **opts):
        today = date.today()
        limit = today + timedelta(days=opts["days"])

        # 1) تحويل النطاقات التي تجاوزت تاريخها إلى حالة "منتهي"
        expired = list(Domain.objects.filter(expires_on__lt=today, status=Domain.STATUS_ACTIVE, auto_renew=False))
        for d in expired:
            d.status = Domain.STATUS_EXPIRED
            d.save(update_fields=["status", "updated_at"])
            ActivityLog.objects.create(domain=d, target=d.name, action="تحوّل تلقائياً إلى منتهي")

        # 2) تجميع النطاقات القريبة من الانتهاء لكل مسؤول
        soon = (
            Domain.objects.select_related("owner")
            .exclude(status=Domain.STATUS_INACTIVE)
            .filter(Q(expires_on__lte=limit) | Q(ssl_expires_on__lte=limit))
        )
        per_owner = defaultdict(list)
        for d in soon:
            per_owner[d.owner].append(d)

        sent = 0
        for owner, items in per_owner.items():
            lines = []
            for d in items:
                if d.expires_on and d.expires_on <= limit:
                    lines.append(f"- {d.name}: النطاق ينتهي {d.expires_on} ({d.days_to_expiry} يوم)")
                if d.ssl_expires_on and d.ssl_expires_on <= limit:
                    lines.append(f"- {d.name}: شهادة SSL تنتهي {d.ssl_expires_on} ({d.ssl_days} يوم)")
            body = f"مرحباً {owner.get_username()}،\n\nهذه النطاقات تحتاج متابعة:\n" + "\n".join(lines) + f"\n\n— {settings.PRODUCT_NAME}"
            self.stdout.write(body + "\n")
            if owner.email and not opts["dry_run"]:
                send_mail(f"[{settings.PRODUCT_NAME}] تنبيه انتهاء {len(items)} نطاق", body, None, [owner.email])
                sent += 1

        self.stdout.write(self.style.SUCCESS(f"منتهية تم تحديثها: {len(expired)} | رسائل مرسلة: {sent}"))
