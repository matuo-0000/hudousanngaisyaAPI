from django.contrib import admin

from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        "license_authority",
        "license_number",
        "company_name",
        "representative",
        "office",
        "location",
        "updated_at",
    )
    search_fields = (
        "license_number",
        "normalized_license_number",
        "company_name",
        "representative",
        "location",
        "detail_id",
    )
    list_filter = ("license_authority",)
