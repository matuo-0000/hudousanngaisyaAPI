from django.db import models


class Company(models.Model):
    search_range = models.CharField("検索範囲", max_length=32, blank=True)
    license_authority = models.CharField("免許行政庁", max_length=64, blank=True)
    license_number = models.CharField("免許証番号", max_length=64)
    normalized_license_number = models.CharField("正規化免許証番号", max_length=64, db_index=True)
    company_name = models.CharField("会社名", max_length=255, blank=True)
    representative = models.CharField("代表者", max_length=255, blank=True)
    office = models.CharField("事務所", max_length=255, blank=True)
    location = models.CharField("所在地", max_length=500, blank=True)
    detail_id = models.CharField("詳細ID", max_length=64, blank=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["normalized_license_number"]),
            models.Index(fields=["detail_id"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["license_authority", "license_number", "company_name", "office", "location", "detail_id"],
                name="unique_company_license_office",
            )
        ]

    def __str__(self):
        return f"{self.license_authority} {self.license_number} {self.company_name}"
