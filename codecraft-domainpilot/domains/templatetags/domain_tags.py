from django import template

register = template.Library()

# نصوص حالة الانتهاء
STATE_LABELS = {
    "expired": "منتهي",
    "critical": "حرج",
    "warning": "قريب",
    "ok": "سليم",
    "unknown": "غير محدد",
}


@register.filter
def state_label(state):
    return STATE_LABELS.get(state, state)


@register.filter
def days_text(days):
    # تحويل عدد الأيام لنص مفهوم
    if days is None:
        return "—"
    if days < 0:
        return f"انتهى منذ {abs(days)} يوم"
    if days == 0:
        return "ينتهي اليوم"
    return f"بعد {days} يوم"


@register.simple_tag
def icon(name, size=18):
    # استدعاء أيقونة من ملف الأيقونات SVG
    from django.templatetags.static import static
    from django.utils.html import format_html
    return format_html(
        '<svg class="ico" width="{}" height="{}" aria-hidden="true"><use href="{}#{}"></use></svg>',
        size, size, static("img/icons.svg"), name,
    )
