import argparse

from companies.scraper import END_NO, RANGE_SIZE, SLEEP_SECONDS, START_NO, scrape_to_csv


def main():
    parser = argparse.ArgumentParser(description="宅建業者データを取得してCSVへ保存します。")
    parser.add_argument("--csv", default="takken_companies.csv")
    parser.add_argument("--start-no", type=int, default=START_NO)
    parser.add_argument("--end-no", type=int, default=END_NO)
    parser.add_argument("--range-size", type=int, default=RANGE_SIZE)
    parser.add_argument("--sleep-seconds", type=float, default=SLEEP_SECONDS)
    parser.add_argument("--append", action="store_true", help="既存CSVに追記します。")
    args = parser.parse_args()

    total = scrape_to_csv(
        args.csv,
        start_no=args.start_no,
        end_no=args.end_no,
        range_size=args.range_size,
        sleep_seconds=args.sleep_seconds,
        append=args.append,
        progress=print,
    )
    print(f"完了: {total}件")


if __name__ == "__main__":
    main()
