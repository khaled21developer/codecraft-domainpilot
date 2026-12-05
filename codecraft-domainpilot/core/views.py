from django.shortcuts import render


# صفحة 404 مخصصة
def not_found(request, exception=None):
    return render(request, "errors/404.html", status=404)


# صفحة 403 مخصصة
def forbidden(request, exception=None):
    return render(request, "errors/403.html", status=403)
