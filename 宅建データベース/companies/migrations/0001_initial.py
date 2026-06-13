from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Company",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("search_range", models.CharField(blank=True, max_length=32, verbose_name="検索範囲")),
                ("license_authority", models.CharField(blank=True, max_length=64, verbose_name="免許行政庁")),
                ("license_number", models.CharField(max_length=64, verbose_name="免許証番号")),
                ("normalized_license_number", models.CharField(db_index=True, max_length=64, verbose_name="正規化免許証番号")),
                ("company_name", models.CharField(blank=True, max_length=255, verbose_name="会社名")),
                ("representative", models.CharField(blank=True, max_length=255, verbose_name="代表者")),
                ("office", models.CharField(blank=True, max_length=255, verbose_name="事務所")),
                ("location", models.CharField(blank=True, max_length=500, verbose_name="所在地")),
                ("detail_id", models.CharField(blank=True, max_length=64, verbose_name="詳細ID")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="更新日時")),
            ],
        ),
        migrations.AddIndex(
            model_name="company",
            index=models.Index(fields=["normalized_license_number"], name="companies_c_normali_5326d7_idx"),
        ),
        migrations.AddIndex(
            model_name="company",
            index=models.Index(fields=["detail_id"], name="companies_c_detail__b23df1_idx"),
        ),
        migrations.AddConstraint(
            model_name="company",
            constraint=models.UniqueConstraint(
                fields=("license_authority", "license_number", "company_name", "office", "location", "detail_id"),
                name="unique_company_license_office",
            ),
        ),
    ]
