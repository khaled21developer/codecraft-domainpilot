from django import forms

from .models import Client, DNSRecord, Domain, normalize_domain


class StyledFormMixin:
    """يضيف كلاس التنسيق لكل الحقول تلقائياً"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "check")
            else:
                widget.attrs.setdefault("class", "input")


class DomainForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Domain
        fields = [
            "name", "site_title", "client", "status",
            "registrar", "registered_on", "expires_on", "auto_renew", "renewal_cost", "currency",
            "hosting_provider", "server_ip", "nameservers", "ssl_expires_on", "notes",
        ]
        widgets = {
            "registered_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "expires_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "ssl_expires_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "nameservers": forms.Textarea(attrs={"rows": 3, "placeholder": "ns1.example.com\nns2.example.com", "dir": "ltr"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "name": forms.TextInput(attrs={"placeholder": "example.com", "dir": "ltr"}),
            "server_ip": forms.TextInput(attrs={"placeholder": "203.0.113.10", "dir": "ltr"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # المستخدم العادي يرى عملاءه فقط، والمدير يرى الكل
        qs = Client.objects.all()
        if user is not None and not user.is_superuser:
            qs = qs.filter(owner=user)
        self.fields["client"].queryset = qs
        self.fields["client"].empty_label = "— بدون عميل —"

    def clean_name(self):
        # توحيد النطاق ثم التأكد أنه غير مكرر (مع استثناء النطاق الحالي عند التعديل)
        name = normalize_domain(self.cleaned_data.get("name"))
        Domain._meta.get_field("name").run_validators(name)
        qs = Domain.objects.filter(name=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("هذا النطاق مسجل مسبقاً في النظام.")
        return name

    def clean(self):
        cleaned = super().clean()
        registered, expires = cleaned.get("registered_on"), cleaned.get("expires_on")
        # تاريخ الانتهاء لازم يكون بعد تاريخ التسجيل
        if registered and expires and expires <= registered:
            self.add_error("expires_on", "تاريخ الانتهاء يجب أن يكون بعد تاريخ التسجيل.")
        return cleaned


class ClientForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Client
        fields = ["name", "contact_name", "email", "phone", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3}), "email": forms.EmailInput(attrs={"dir": "ltr"})}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        # منع تكرار اسم العميل لنفس المستخدم
        name = self.cleaned_data["name"].strip()
        owner = self.instance.owner if self.instance.pk else self.owner
        qs = Client.objects.filter(owner=owner, name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("يوجد عميل بنفس الاسم.")
        return name


class DNSRecordForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = DNSRecord
        fields = ["record_type", "host", "value", "ttl", "priority"]
        widgets = {
            "host": forms.TextInput(attrs={"dir": "ltr"}),
            "value": forms.TextInput(attrs={"dir": "ltr", "placeholder": "203.0.113.10"}),
        }

    def clean(self):
        cleaned = super().clean()
        # MX و SRV يحتاجان أولوية
        if cleaned.get("record_type") in ("MX", "SRV") and cleaned.get("priority") is None:
            self.add_error("priority", "الأولوية مطلوبة لهذا النوع من السجلات.")
        return cleaned


class DomainFilterForm(StyledFormMixin, forms.Form):
    EXPIRY_CHOICES = [
        ("", "كل المواعيد"),
        ("expired", "منتهية"),
        ("critical", "خلال 7 أيام"),
        ("warning", "خلال 30 يوماً"),
        ("ok", "سليمة"),
    ]
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={"placeholder": "ابحث بالنطاق أو اسم الموقع أو المسجّل…"}))
    status = forms.ChoiceField(required=False, choices=[("", "كل الحالات")] + Domain.STATUS_CHOICES)
    expiry = forms.ChoiceField(required=False, choices=EXPIRY_CHOICES)
    client = forms.ModelChoiceField(required=False, queryset=Client.objects.none(), empty_label="كل العملاء")

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Client.objects.all()
        if user is not None and not user.is_superuser:
            qs = qs.filter(owner=user)
        self.fields["client"].queryset = qs
