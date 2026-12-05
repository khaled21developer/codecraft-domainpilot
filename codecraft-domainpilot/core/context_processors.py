from django.conf import settings


# تمرير بيانات العلامة التجارية لكل القوالب
def branding(request):
    return {
        "PRODUCT_NAME": settings.PRODUCT_NAME,
        "PRODUCT_TAGLINE": settings.PRODUCT_TAGLINE,
        "COMPANY_NAME": settings.COMPANY_NAME,
        "SUPPORT_PHONE": settings.SUPPORT_PHONE,
        "SUPPORT_EMAIL": settings.SUPPORT_EMAIL,
        "ALLOW_SIGNUP": settings.ALLOW_SIGNUP,
    }
