from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import DomainForm
from .models import ActivityLog, DNSRecord, Domain, normalize_domain


class BaseCase(TestCase):
    def setUp(self):
        # مستخدمان عاديان ومدير
        self.alice = User.objects.create_user("alice", "a@x.com", "Pass@12345")
        self.bob = User.objects.create_user("bob", "b@x.com", "Pass@12345")
        self.admin = User.objects.create_superuser("boss", "c@x.com", "Pass@12345")
        today = date.today()
        self.d1 = Domain.objects.create(name="alice-site.com", site_title="A", owner=self.alice, expires_on=today + timedelta(days=5))
        self.d2 = Domain.objects.create(name="bob-site.com", site_title="B", owner=self.bob, expires_on=today + timedelta(days=200))


class ModelTests(BaseCase):
    def test_normalize(self):
        self.assertEqual(normalize_domain(" HTTPS://www.Example.COM/path "), "example.com")

    def test_expiry_state(self):
        self.assertEqual(self.d1.expiry_state, "critical")
        self.assertEqual(self.d2.expiry_state, "ok")
        self.d1.expires_on = date.today() - timedelta(days=1)
        self.assertEqual(self.d1.expiry_state, "expired")


class FormTests(BaseCase):
    def test_edit_keeps_same_name(self):
        # الخطأ القديم: التعديل كان يرفض لأن الاسم "مكرر" مع نفسه
        form = DomainForm({"name": "alice-site.com", "site_title": "A2", "status": "active", "renewal_cost": "0", "currency": "USD"}, instance=self.d1, user=self.alice)
        self.assertTrue(form.is_valid(), form.errors)

    def test_duplicate_rejected(self):
        form = DomainForm({"name": "www.bob-site.com", "site_title": "X", "status": "active", "renewal_cost": "0", "currency": "USD"}, user=self.alice)
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_invalid_domain(self):
        form = DomainForm({"name": "not a domain", "site_title": "X", "status": "active", "renewal_cost": "0", "currency": "USD"}, user=self.alice)
        self.assertFalse(form.is_valid())


class PermissionTests(BaseCase):
    def test_login_required(self):
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)

    def test_user_cannot_see_others_domain(self):
        self.client.login(username="alice", password="Pass@12345")
        self.assertEqual(self.client.get(reverse("domain_detail", args=[self.d2.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("domain_delete", args=[self.d2.pk])).status_code, 404)
        self.assertTrue(Domain.objects.filter(pk=self.d2.pk).exists())

    def test_list_scoped(self):
        self.client.login(username="alice", password="Pass@12345")
        r = self.client.get(reverse("domain_list"))
        self.assertContains(r, "alice-site.com")
        self.assertNotContains(r, "bob-site.com")

    def test_admin_sees_all_and_reports(self):
        self.client.login(username="boss", password="Pass@12345")
        r = self.client.get(reverse("domain_list"))
        self.assertContains(r, "bob-site.com")
        self.assertEqual(self.client.get(reverse("reports")).status_code, 200)

    def test_reports_forbidden_for_user(self):
        self.client.login(username="alice", password="Pass@12345")
        self.assertEqual(self.client.get(reverse("reports")).status_code, 302)


class FlowTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="alice", password="Pass@12345")

    def test_create_domain_logs_activity(self):
        r = self.client.post(reverse("domain_create"), {"name": "new-one.com", "site_title": "New", "status": "active", "renewal_cost": "10", "currency": "USD"})
        self.assertEqual(r.status_code, 302)
        d = Domain.objects.get(name="new-one.com")
        self.assertEqual(d.owner, self.alice)
        self.assertTrue(ActivityLog.objects.filter(domain=d).exists())

    def test_renew_extends_one_year(self):
        old = self.d1.expires_on
        self.client.post(reverse("domain_renew", args=[self.d1.pk]))
        self.d1.refresh_from_db()
        self.assertEqual(self.d1.expires_on, old.replace(year=old.year + 1))

    def test_dns_add_and_delete(self):
        self.client.post(reverse("dns_add", args=[self.d1.pk]), {"record_type": "A", "host": "@", "value": "1.2.3.4", "ttl": 3600})
        rec = DNSRecord.objects.get(domain=self.d1)
        self.client.post(reverse("dns_delete", args=[self.d1.pk, rec.pk]))
        self.assertFalse(DNSRecord.objects.filter(pk=rec.pk).exists())

    def test_mx_requires_priority(self):
        r = self.client.post(reverse("dns_add", args=[self.d1.pk]), {"record_type": "MX", "host": "@", "value": "mail.x.com", "ttl": 3600})
        self.assertEqual(r.status_code, 400)

    def test_csv_export(self):
        r = self.client.get(reverse("domain_list") + "?export=csv")
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("alice-site.com", r.content.decode("utf-8"))

    def test_filter_expiry(self):
        r = self.client.get(reverse("domain_list") + "?expiry=critical")
        self.assertContains(r, "alice-site.com")

    def test_logout_requires_post(self):
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)


class CommandTests(BaseCase):
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_check_expiries_sends_mail_and_marks_expired(self):
        from django.core import mail
        Domain.objects.filter(pk=self.d2.pk).update(expires_on=date.today() - timedelta(days=2))
        call_command("check_expiries", stdout=open("/dev/null", "w"))
        self.d2.refresh_from_db()
        self.assertEqual(self.d2.status, Domain.STATUS_EXPIRED)
        self.assertGreaterEqual(len(mail.outbox), 1)

    def test_seed_demo(self):
        call_command("seed_demo", stdout=open("/dev/null", "w"))
        self.assertTrue(Domain.objects.filter(name="riyada-group.com").exists())


class PublicPagesTests(TestCase):
    def test_landing_and_health(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/healthz/").json()["status"], "ok")
