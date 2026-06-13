from pathlib import Path
import subprocess
import sys

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from companies.scraper import END_NO, RANGE_SIZE, SLEEP_SECONDS, START_NO


class Command(BaseCommand):
    help = "国交省サイトから宅建業者データを取得し、DBを更新します。"

    def add_arguments(self, parser):
        parser.add_argument("--csv", default="takken_companies.csv")
        parser.add_argument("--start-no", type=int, default=START_NO)
        parser.add_argument("--end-no", type=int, default=END_NO)
        parser.add_argument("--range-size", type=int, default=RANGE_SIZE)
        parser.add_argument("--sleep-seconds", type=float, default=SLEEP_SECONDS)
        parser.add_argument(
            "--keep-old",
            action="store_true",
            help="指定すると、DBを全削除せず差分更新します。",
        )
        parser.add_argument(
            "--append",
            action="store_true",
            help="指定すると、takken.py で既存CSVへ追記します。",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["csv"])
        if not csv_path.is_absolute():
            csv_path = settings.BASE_DIR / csv_path

        takken_py = settings.BASE_DIR / "takken.py"
        command = [
            sys.executable,
            str(takken_py),
            "--csv",
            str(csv_path),
            "--start-no",
            str(options["start_no"]),
            "--end-no",
            str(options["end_no"]),
            "--range-size",
            str(options["range_size"]),
            "--sleep-seconds",
            str(options["sleep_seconds"]),
        ]
        if options["append"]:
            command.append("--append")

        self.stdout.write("takken.py を実行してCSVを更新します。")
        subprocess.run(command, cwd=settings.BASE_DIR, check=True)

        call_command("import_takken_csv", csv=str(csv_path), replace=not options["keep_old"])
        self.stdout.write(self.style.SUCCESS("更新完了"))
