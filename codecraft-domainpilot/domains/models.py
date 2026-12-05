from datetime import date

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

# التحقق من صيغة اسم النطاق مثل example.com أو shop.example.co.uk
domain_validator = RegexValidator(
    regex=r"^(?=.{3,253}$)(?!-)([a-z0-9-]{1,63}(?<!-)\.)+[a-z]{2,63}$",
    message="صيغة النطاق غير صحيحة. مثال صحيح: example.com",
)


class Client(models.Model):
    """العميل / الشركة المالكة للنطاقات"""

    name = models.CharField("اسم العميل / الشركة", max_length=200)
    contact_name = models.CharField("الشخص المسؤول", max_length=150, blank=True)
    email = models.EmailField("البريد الإلكتروني", blank=True)
    phone = models.CharField("رقم الهاتف", max_length=40, blank=True)
    notes = models.TextField("ملاحظات", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="clients", verbose_name="أضيف بواسطة"
    )
    created_at = models.DateTimeField("تاريخ الإضافة", auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "عميل"
        verbose_name_plural = "العملاء"
        constraints = [
            models.UniqueConstraint(fields=["owner", "name"], name="unique_client_name_per_owner"),
        ]

    def __str__(self):
        return self.name


class Domain(models.Model):
    """النطاق (الدومين) وكل بيانات تشغيله"""

    STATUS_ACTIVE = "active"
    STATUS_PENDING = "pending"
    STATUS_SUSPENDED = "suspended"
    STATUS_EXPIRED = "expired"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "نشط"),
        (STATUS_PENDING, "قيد التجهيز"),
        (STATUS_SUSPENDED, "موقوف"),
        (STATUS_EXPIRED, "منتهي"),
        (STATUS_INACTIVE, "مغلق"),
    ]

    CURRENCY_CHOICES = [("USD", "دولار $"), ("ILS", "شيكل ₪"), ("EUR", "يورو €"), ("JOD", "دينار")]

    name = models.CharField("النطاق", max_length=253, unique=True, validators=[domain_validator])
    site_title = models.CharField("اسم الموقع / المشروع", max_length=200)
    client = models.ForeignKey(
        Client, on_delete=models.SET_NULL, null=True, blank=True, related_name="domains", verbose_name="العميل"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="domains", verbose_name="المسؤول"
    )
    status = models.CharField("الحالة", max_length=12, choices=STATUS_CHOICES, default=STATUS_ACTIVE)

    # بيانات التسجيل والتجديد
    registrar = models.CharField("مسجّل النطاق", max_length=120, blank=True, help_text="مثل Namecheap أو GoDaddy")
    registered_on = models.DateField("تاريخ التسجيل", null=True, blank=True)
    expires_on = models.DateField("تاريخ الانتهاء", null=True, blank=True)
    auto_renew = models.BooleanField("تجديد تلقائي", default=False)
    renewal_cost = models.DecimalField("تكلفة التجديد السنوية", max_digits=10, decimal_places=2, default=0)
    currency = models.CharField("العملة", max_length=3, choices=CURRENCY_CHOICES, default="USD")

    # بيانات الاستضافة والشهادة
    hosting_provider = models.CharField("مزود الاستضافة", max_length=120, blank=True)
    server_ip = models.GenericIPAddressField("IP السيرفر", null=True, blank=True)
    nameservers = models.TextField("خوادم الأسماء (NS)", blank=True, help_text="كل خادم في سطر")
    ssl_expires_on = models.DateField("انتهاء شهادة SSL", null=True, blank=True)

    notes = models.TextField("ملاحظات", blank=True)
    created_at = models.DateTimeField("تاريخ الإضافة", auto_now_add=True)
    updated_at = models.DateTimeField("آخر تحديث", auto_now=True)

    class Meta:
        ordering = ["expires_on", "name"]
        verbose_name = "نطاق"
        verbose_name_plural = "النطاقات"
        indexes = [models.Index(fields=["expires_on"]), models.Index(fields=["status"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # توحيد كتابة النطاق: أحرف صغيرة وبدون مسافات أو http
        self.name = normalize_domain(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("domain_detail", args=[self.pk])

    # ===== حسابات تاريخ الانتهاء =====
    @staticmethod
    def _days_until(target):
        if not target:
            return None
        return (target - date.today()).days

    @property
    def days_to_expiry(self):
        return self._days_until(self.expires_on)

    @property
    def ssl_days(self):
        return self._days_until(self.ssl_expires_on)

    @staticmethod
    def _state_for(days):
        # تحويل عدد الأيام إلى حالة لونية: منتهي / حرج / تنبيه / سليم
        if days is None:
            return "unknown"
        if days < 0:
            return "expired"
        if days <= settings.EXPIRY_CRITICAL_DAYS:
            return "critical"
        if days <= settings.EXPIRY_WARNING_DAYS:
            return "warning"
        return "ok"

    @property
    def expiry_state(self):
        return self._state_for(self.days_to_expiry)

    @property
    def ssl_state(self):
        return self._state_for(self.ssl_days)

    @property
    def nameserver_list(self):
        return [ns.strip() for ns in self.nameservers.splitlines() if ns.strip()]


class DNSRecord(models.Model):
    """سجل DNS تابع لنطاق"""

    TYPE_CHOICES = [(t, t) for t in ("A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "CAA")]

    domain = models.ForeignKey(Domain, on_delete=models.CASCADE, related_name="dns_records", verbose_name="النطاق")
    record_type = models.CharField("النوع", max_length=6, choices=TYPE_CHOICES, default="A")
    host = models.CharField("الاسم (Host)", max_length=253, default="@", help_text="@ للنطاق الرئيسي")
    value = models.CharField("القيمة", max_length=1024)
    ttl = models.PositiveIntegerField("TTL (ثانية)", default=3600)
    priority = models.PositiveIntegerField("الأولوية", null=True, blank=True, help_text="لسجلات MX و SRV")

    class Meta:
        ordering = ["record_type", "host"]
        verbose_name = "سجل DNS"
        verbose_name_plural = "سجلات DNS"

    def __str__(self):
        return f"{self.record_type} {self.host} → {self.value}"


class ActivityLog(models.Model):
    """سجل النشاط لمتابعة من عدّل ماذا ومتى"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name="المستخدم")
    domain = models.ForeignKey(Domain, on_delete=models.SET_NULL, null=True, blank=True, related_name="activity")
    target = models.CharField("العنصر", max_length=253)
    action = models.CharField("العملية", max_length=255)
    created_at = models.DateTimeField("الوقت", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "نشاط"
        verbose_name_plural = "سجل النشاط"

    def __str__(self):
        return f"{self.target}: {self.action}"


def normalize_domain(value):
    # إزالة http:// و www. والشرطة المائلة وتحويله لأحرف صغيرة
    value = (value or "").strip().lower()
    for prefix in ("https://", "http://"):
        if value.startswith(prefix):
            value = value[len(prefix):]
    value = value.split("/")[0]
    if value.startswith("www."):
        value = value[4:]
    return value
