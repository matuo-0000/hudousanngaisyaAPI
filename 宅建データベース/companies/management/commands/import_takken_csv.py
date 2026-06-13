import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from companies.models import Company
from companies.normalizers import normalize_license_number

BATCH_SIZE = 500

UNIQUE_FIELDS = ["license_authority", "license_number", "company_name", "office", "location", "detail_id"]
UPDATE_FIELDS = ["search_range", "representative", "normalized_license_number", "updated_at"]


class Command(BaseCommand):
    help = "宅建業者CSVをデータベースへ取り込みます。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            default="takken_companies.csv",
            help="取り込むCSVファイルのパス。既定値: takken_companies.csv",
        )
        parser.add_argument(
            "--replace",
            action="store_true",
            help="既存データを削除してから取り込みます。",
        )
        parser.add_argument(
            "--progress-every",
            type=int,
            default=10,
            help="指定バッチ数ごとに進捗を表示します。0を指定すると表示しません。",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=0,
            help="指定した件数だけ取り込みます。0の場合は全件取り込みます。",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["csv"])
        if not csv_path.is_absolute():
            csv_path = settings.BASE_DIR / csv_path

        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        self.stdout.write(f"CSV path: {csv_path}")
        self.stdout.write(f"CSV size: {csv_path.stat().st_size} bytes")

        skipped_duplicates = 0
        seen_keys = set()
        processed = 0
        batch_count = 0
        progress_every = options["progress_every"]
        limit = options["limit"]
        batch = []

        if options["replace"]:
            with transaction.atomic():
                Company.objects.all().delete()

        def flush_batch():
            nonlocal batch_count
            if not batch:
                return
            Company.objects.bulk_create(
                batch,
                update_conflicts=True,
                unique_fields=UNIQUE_FIELDS,
                update_fields=UPDATE_FIELDS,
            )
            batch_count += 1
            batch.clear()

        with csv_path.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if limit and processed >= limit:
                    break

                license_number = row.get("免許証番号", "").strip()
                if not license_number:
                    continue

                now = timezone.now()
                company = Company(
                    search_range=row.get("検索範囲", "").strip(),
                    license_authority=row.get("免許行政庁", "").strip(),
                    license_number=license_number,
                    normalized_license_number=normalize_license_number(license_number),
                    company_name=row.get("会社名", "").strip(),
                    representative=row.get("代表者", "").strip(),
                    office=row.get("事務所", "").strip(),
                    location=row.get("所在地", "").strip(),
                    detail_id=row.get("詳細ID", "").strip(),
                    updated_at=now,
                )
                key = (
                    company.license_authority,
                    company.license_number,
                    company.company_name,
                    company.office,
                    company.location,
                    company.detail_id,
                )
                if key in seen_keys:
                    skipped_duplicates += 1
                    continue
                seen_keys.add(key)

                batch.append(company)
                processed += 1

                if len(batch) >= BATCH_SIZE:
                    flush_batch()
                    if progress_every and batch_count % progress_every == 0:
                        self.stdout.write(f"{processed}件処理済み (skipped={skipped_duplicates})")

            self.stdout.write(f"CSV読み込み完了: {processed}件。DBへ書き込み中...")
            flush_batch()

        self.stdout.write(
            self.style.SUCCESS(
                f"完了: processed={processed} skipped_duplicates={skipped_duplicates}"
            )
        )
