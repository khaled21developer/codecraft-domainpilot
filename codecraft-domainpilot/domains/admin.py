from django.contrib import admin

from .models import ActivityLog, Client, DNSRecord, Domain


# عرض سجلات DNS داخل صفحة النطاق
class DNSRecordInline(admin.TabularInline):
    model = DNSRecord
    extra = 0


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ("name", "site_title", "client", "status", "registrar", "expires_on", "auto_renew", "owner")
    list_filter = ("status", "auto_renew", "registrar", "currency")
    search_fields = ("name", "site_title", "registrar", "hosting_provider")
    date_hierarchy = "expires_on"
    inlines = [DNSRecordInline]
    autocomplete_fields = ("client",)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_name", "email", "phone", "owner", "created_at")
    search_fields = ("name", "contact_name", "email")


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "target", "action")
    search_fields = ("target", "action")
    readonly_fields = ("created_at", "user", "domain", "target", "action")
