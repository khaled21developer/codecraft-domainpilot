import csv
from collections import OrderedDict
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ClientForm, DNSRecordForm, DomainFilterForm, DomainForm
from .models import ActivityLog, Client, DNSRecord, Domain

# أسماء الأشهر بالعربي للتقارير
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


# ===== دوال مساعدة للصلاحيات =====
def domains_for(user):
    # المدير يرى كل النطاقات، والمستخدم يرى نطاقاته فقط
    qs = Domain.objects.select_related("client", "owner")
    return qs if user.is_superuser else qs.filter(owner=user)


def clients_for(user):
    qs = Client.objects.all()
    return qs if user.is_superuser else qs.filter(owner=user)


def log(user, action, domain=None, target=""):
    # تسجيل كل عملية في سجل النشاط
    ActivityLog.objects.create(user=user, domain=domain, target=target or (domain.name if domain else ""), action=action)


def filter_by_expiry(qs, state):
    # فلترة النطاقات حسب قرب تاريخ الانتهاء
    today = date.today()
    critical = today + timedelta(days=settings.EXPIRY_CRITICAL_DAYS)
    warning = today + timedelta(days=settings.EXPIRY_WARNING_DAYS)
    if state == "expired":
        return qs.filter(expires_on__lt=today)
    if state == "critical":
        return qs.filter(expires_on__gte=today, expires_on__lte=critical)
    if state == "warning":
        return qs.filter(expires_on__gte=today, expires_on__lte=warning)
    if state == "ok":
        return qs.filter(expires_on__gt=warning)
    return qs


# ===== الصفحة التعريفية العامة =====
def landing(request):
    return render(request, "landing.html")


# ===== لوحة التحكم =====
@login_required
def dashboard(request):
    qs = domains_for(request.user)
    today = date.today()
    warning_date = today + timedelta(days=settings.EXPIRY_WARNING_DAYS)

    total = qs.count()
    by_status = dict(qs.values_list("status").annotate(c=Count("id")))
    status_rows = [
        {"key": key, "label": label, "count": by_status.get(key, 0), "pct": round(by_status.get(key, 0) * 100 / total) if total else 0}
        for key, label in Domain.STATUS_CHOICES
    ]

    upcoming = qs.filter(expires_on__isnull=False, expires_on__lte=warning_date).order_by("expires_on")[:8]
    ssl_soon = qs.filter(ssl_expires_on__isnull=False, ssl_expires_on__lte=warning_date).order_by("ssl_expires_on")[:5]

    # إجمالي تكلفة التجديد حسب العملة
    costs = qs.exclude(status=Domain.STATUS_INACTIVE).values("currency").annotate(total=Sum("renewal_cost")).order_by("-total")

    activity = ActivityLog.objects.select_related("user")
    if not request.user.is_superuser:
        activity = activity.filter(user=request.user)

    context = {
        "total": total,
        "active": by_status.get(Domain.STATUS_ACTIVE, 0),
        "expiring": filter_by_expiry(qs, "warning").count(),
        "expired": filter_by_expiry(qs, "expired").count(),
        "clients_count": clients_for(request.user).count(),
        "users_count": User.objects.count() if request.user.is_superuser else None,
        "status_rows": status_rows,
        "upcoming": upcoming,
        "ssl_soon": ssl_soon,
        "costs": costs,
        "activity": activity[:8],
    }
    return render(request, "domains/dashboard.html", context)


# ===== النطاقات =====
@login_required
def domain_list(request):
    form = DomainFilterForm(request.GET or None, user=request.user)
    qs = domains_for(request.user)
    if form.is_valid():
        data = form.cleaned_data
        if data.get("q"):
            q = data["q"].strip()
            qs = qs.filter(Q(name__icontains=q) | Q(site_title__icontains=q) | Q(registrar__icontains=q) | Q(hosting_provider__icontains=q))
        if data.get("status"):
            qs = qs.filter(status=data["status"])
        if data.get("expiry"):
            qs = filter_by_expiry(qs, data["expiry"])
        if data.get("client"):
            qs = qs.filter(client=data["client"])

    # تصدير النتائج كملف CSV يفتح في Excel
    if request.GET.get("export") == "csv":
        return export_csv(qs)

    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "domains/domain_list.html", {"form": form, "page": page, "querystring": params.urlencode()})


def export_csv(qs):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="domains-{date.today():%Y-%m-%d}.csv"'
    # BOM ليظهر النص العربي بشكل صحيح في Excel
    response.write("﻿")
    writer = csv.writer(response)
    writer.writerow(["النطاق", "الموقع", "العميل", "الحالة", "المسجّل", "تاريخ التسجيل", "تاريخ الانتهاء",
                     "الأيام المتبقية", "تجديد تلقائي", "التكلفة", "العملة", "الاستضافة", "IP", "انتهاء SSL", "المسؤول"])
    for d in qs:
        writer.writerow([
            d.name, d.site_title, d.client or "", d.get_status_display(), d.registrar,
            d.registered_on or "", d.expires_on or "", d.days_to_expiry if d.days_to_expiry is not None else "",
            "نعم" if d.auto_renew else "لا", d.renewal_cost, d.currency, d.hosting_provider,
            d.server_ip or "", d.ssl_expires_on or "", d.owner.username,
        ])
    return response


@login_required
def domain_detail(request, pk):
    domain = get_object_or_404(domains_for(request.user), pk=pk)
    dns_form = DNSRecordForm()
    return render(request, "domains/domain_detail.html", {
        "domain": domain,
        "dns_form": dns_form,
        "records": domain.dns_records.all(),
        "activity": domain.activity.select_related("user")[:10],
    })


@login_required
def domain_create(request):
    form = DomainForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        domain = form.save(commit=False)
        domain.owner = request.user
        domain.save()
        log(request.user, "أضاف النطاق", domain)
        messages.success(request, f"تمت إضافة النطاق {domain.name} بنجاح.")
        return redirect(domain)
    return render(request, "domains/domain_form.html", {"form": form, "title": "إضافة نطاق جديد"})


@login_required
def domain_edit(request, pk):
    domain = get_object_or_404(domains_for(request.user), pk=pk)
    form = DomainForm(request.POST or None, instance=domain, user=request.user)
    if request.method == "POST" and form.is_valid():
        changed = ", ".join(form.fields[f].label for f in form.changed_data) or "بدون تغييرات"
        form.save()
        log(request.user, f"عدّل: {changed}", domain)
        messages.success(request, "تم حفظ التعديلات.")
        return redirect(domain)
    return render(request, "domains/domain_form.html", {"form": form, "title": f"تعديل {domain.name}", "domain": domain})


@login_required
def domain_delete(request, pk):
    domain = get_object_or_404(domains_for(request.user), pk=pk)
    if request.method == "POST":
        name = domain.name
        log(request.user, "حذف النطاق", target=name)
        domain.delete()
        messages.success(request, f"تم حذف النطاق {name}.")
        return redirect("domain_list")
    return render(request, "domains/confirm_delete.html", {"object": domain, "kind": "النطاق", "cancel_url": domain.get_absolute_url()})


@login_required
@require_POST
def domain_renew(request, pk):
    # تجديد سريع: تمديد تاريخ الانتهاء سنة كاملة
    domain = get_object_or_404(domains_for(request.user), pk=pk)
    base = domain.expires_on if domain.expires_on and domain.expires_on > date.today() else date.today()
    try:
        domain.expires_on = base.replace(year=base.year + 1)
    except ValueError:  # 29 فبراير
        domain.expires_on = base + timedelta(days=365)
    if domain.status == Domain.STATUS_EXPIRED:
        domain.status = Domain.STATUS_ACTIVE
    domain.save()
    log(request.user, f"جدّد النطاق حتى {domain.expires_on}", domain)
    messages.success(request, f"تم تجديد {domain.name} حتى {domain.expires_on:%Y-%m-%d}.")
    return redirect(domain)


# ===== سجلات DNS =====
@login_required
@require_POST
def dns_add(request, pk):
    domain = get_object_or_404(domains_for(request.user), pk=pk)
    form = DNSRecordForm(request.POST)
    if form.is_valid():
        record = form.save(commit=False)
        record.domain = domain
        record.save()
        log(request.user, f"أضاف سجل DNS: {record}", domain)
        messages.success(request, "تمت إضافة سجل DNS.")
        return redirect(domain)
    return render(request, "domains/domain_detail.html", {
        "domain": domain, "dns_form": form, "records": domain.dns_records.all(),
        "activity": domain.activity.select_related("user")[:10],
    }, status=400)


@login_required
@require_POST
def dns_delete(request, pk, record_id):
    domain = get_object_or_404(domains_for(request.user), pk=pk)
    record = get_object_or_404(DNSRecord, pk=record_id, domain=domain)
    log(request.user, f"حذف سجل DNS: {record}", domain)
    record.delete()
    messages.info(request, "تم حذف السجل.")
    return redirect(domain)


# ===== العملاء =====
@login_required
def client_list(request):
    clients = clients_for(request.user).annotate(domain_count=Count("domains")).order_by("name")
    return render(request, "domains/client_list.html", {"clients": clients})


@login_required
def client_create(request):
    form = ClientForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        client = form.save(commit=False)
        client.owner = request.user
        client.save()
        log(request.user, "أضاف عميلاً", target=client.name)
        messages.success(request, f"تمت إضافة العميل {client.name}.")
        return redirect("client_list")
    return render(request, "domains/client_form.html", {"form": form, "title": "إضافة عميل"})


@login_required
def client_edit(request, pk):
    client = get_object_or_404(clients_for(request.user), pk=pk)
    form = ClientForm(request.POST or None, instance=client)
    if request.method == "POST" and form.is_valid():
        form.save()
        log(request.user, "عدّل بيانات العميل", target=client.name)
        messages.success(request, "تم حفظ بيانات العميل.")
        return redirect("client_list")
    return render(request, "domains/client_form.html", {"form": form, "title": f"تعديل {client.name}"})


@login_required
def client_delete(request, pk):
    client = get_object_or_404(clients_for(request.user), pk=pk)
    if request.method == "POST":
        log(request.user, "حذف العميل", target=client.name)
        client.delete()
        messages.success(request, "تم حذف العميل (النطاقات التابعة له بقيت بدون عميل).")
        return redirect("client_list")
    return render(request, "domains/confirm_delete.html", {"object": client, "kind": "العميل", "cancel_url": "/app/clients/"})


# ===== التقارير (للمدير) =====
def _is_admin(user):
    return user.is_active and user.is_superuser


@login_required
@user_passes_test(_is_admin, login_url="dashboard")
def reports(request):
    qs = Domain.objects.select_related("client", "owner")
    today = date.today()

    # جدول التجديدات للأشهر الـ 12 القادمة
    months = OrderedDict()
    for i in range(12):
        y, m = divmod(today.month - 1 + i, 12)
        months[(today.year + y, m + 1)] = {"label": f"{MONTHS_AR[m]} {today.year + y}", "count": 0, "cost": Decimal(0)}
    horizon = date(today.year + 1, today.month, 1)
    for d in qs.filter(expires_on__gte=today.replace(day=1), expires_on__lt=horizon).exclude(status=Domain.STATUS_INACTIVE):
        key = (d.expires_on.year, d.expires_on.month)
        if key in months:
            months[key]["count"] += 1
            months[key]["cost"] += d.renewal_cost
    max_count = max([m["count"] for m in months.values()] + [1])
    for m in months.values():
        m["pct"] = round(m["count"] * 100 / max_count)

    by_client = qs.values("client__name").annotate(count=Count("id"), cost=Sum("renewal_cost")).order_by("-count")
    by_registrar = qs.exclude(registrar="").values("registrar").annotate(count=Count("id")).order_by("-count")
    by_owner = qs.values("owner__username").annotate(count=Count("id")).order_by("-count")

    return render(request, "domains/reports.html", {
        "months": months.values(),
        "by_client": by_client,
        "by_registrar": by_registrar,
        "by_owner": by_owner,
        "total": qs.count(),
        "expired": filter_by_expiry(qs, "expired").count(),
        "expiring": filter_by_expiry(qs, "warning").count(),
        "today": today,
    })


@login_required
def activity(request):
    logs = ActivityLog.objects.select_related("user", "domain")
    if not request.user.is_superuser:
        logs = logs.filter(user=request.user)
    page = Paginator(logs, 30).get_page(request.GET.get("page"))
    return render(request, "domains/activity.html", {"page": page})
