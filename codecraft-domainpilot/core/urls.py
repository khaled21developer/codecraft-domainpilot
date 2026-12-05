from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from domains import views as domain_views

# تخصيص عناوين لوحة إدارة Django
admin.site.site_header = "CodeCraft DomainPilot — الإدارة"
admin.site.site_title = "DomainPilot"
admin.site.index_title = "لوحة الإدارة"


# نقطة فحص صحة السيرفر (للمراقبة و Docker)
def healthz(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("", domain_views.landing, name="landing"),
    path("healthz/", healthz, name="healthz"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("app/", include("domains.urls")),
]

handler404 = "core.views.not_found"
handler403 = "core.views.forbidden"
