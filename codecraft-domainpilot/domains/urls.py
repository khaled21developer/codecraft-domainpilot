from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    # النطاقات
    path("domains/", views.domain_list, name="domain_list"),
    path("domains/new/", views.domain_create, name="domain_create"),
    path("domains/<int:pk>/", views.domain_detail, name="domain_detail"),
    path("domains/<int:pk>/edit/", views.domain_edit, name="domain_edit"),
    path("domains/<int:pk>/delete/", views.domain_delete, name="domain_delete"),
    path("domains/<int:pk>/renew/", views.domain_renew, name="domain_renew"),
    # سجلات DNS
    path("domains/<int:pk>/dns/add/", views.dns_add, name="dns_add"),
    path("domains/<int:pk>/dns/<int:record_id>/delete/", views.dns_delete, name="dns_delete"),
    # العملاء
    path("clients/", views.client_list, name="client_list"),
    path("clients/new/", views.client_create, name="client_create"),
    path("clients/<int:pk>/edit/", views.client_edit, name="client_edit"),
    path("clients/<int:pk>/delete/", views.client_delete, name="client_delete"),
    # التقارير والنشاط
    path("reports/", views.reports, name="reports"),
    path("activity/", views.activity, name="activity"),
]
