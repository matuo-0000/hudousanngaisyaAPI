import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://etsuran2.mlit.go.jp/TAKKEN/takkenKensaku.do"

START_NO = 1
END_NO = 999999
RANGE_SIZE = 1000
SLEEP_SECONDS = 1

HEADERS = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "accept-language": "ja,en;q=0.9",
    "cache-control": "max-age=0",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://etsuran2.mlit.go.jp",
    "referer": "https://etsuran2.mlit.go.jp/TAKKEN/takkenKensaku.do",
    "user-agent": "Mozilla/5.0",
}

CSV_HEADERS = [
    "検索範囲",
    "免許行政庁",
    "免許証番号",
    "会社名",
    "代表者",
    "事務所",
    "所在地",
    "詳細ID",
]


def to_6digit(n):
    return f"{n:06d}"


def build_payload(from_no, to_no, page=1, page_count=1, result_count=0):
    f = to_6digit(from_no)
    t = to_6digit(to_no)
    page = str(page)

    return {
        "CMD": "search" if page == "1" else "next",
        "sv_rdoSelect": "1",
        "sv_rdoSelectJoken": "1",
        "sv_rdoSelectSort": "1",
        "sv_kenCode": "",
        "sv_choice": "2",
        "sv_sortValue": "1",
        "sv_pageListNo1": page,
        "sv_pageListNo2": page,
        "sv_dispPage": page,
        "sv_comNameKanaOnly": "",
        "sv_comNameKanjiOnly": "",
        "sv_licenseNoKbn": "",
        "sv_licenseNoFrom": f,
        "sv_licenseNoTo": t,
        "sv_licenseNo": "",
        "sv_dispCount": "50",
        "resultCount": str(result_count),
        "pageCount": str(page_count),
        "dispPage": page,
        "caller": "TK",
        "rdoSelect": "1",
        "comNameKanaOnly": "",
        "comNameKanjiOnly": "",
        "rdoSelectJoken": "1",
        "licenseNoKbn": "",
        "licenseNoFrom": f,
        "licenseNoTo": t,
        "licenseNo": "",
        "choice": "2",
        "kenCode": "",
        "sortValue": "1",
        "rdoSelectSort": "1",
        "dispCount": "50",
        "pageListNo1": page,
        "pageListNo2": page,
    }


def create_session():
    session = requests.Session()
    session.get(URL, headers=HEADERS, timeout=30)
    return session


def fetch_html(session, from_no, to_no, page=1, page_count=1, result_count=0):
    response = session.post(
        URL,
        headers=HEADERS,
        data=build_payload(from_no, to_no, page, page_count, result_count),
        timeout=30,
    )
    response.raise_for_status()
    response.encoding = response.apparent_encoding
    return response.text


def parse_html(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []

    table = soup.select_one("table.re_disp")
    if not table:
        return rows, 1

    for tr in table.select("tr"):
        tds = tr.select("td")
        if len(tds) < 7:
            continue

        detail_id = ""
        link = tr.select_one("a[onclick]")
        if link:
            match = re.search(r"js_ShowDetail\('([^']+)'\)", link.get("onclick", ""))
            if match:
                detail_id = match.group(1)

        rows.append(
            [
                tds[1].get_text(strip=True),
                tds[2].get_text(strip=True),
                tds[3].get_text(strip=True),
                tds[4].get_text(strip=True),
                tds[5].get_text(strip=True),
                tds[6].get_text(strip=True),
                detail_id,
            ]
        )

    max_page = 1
    for option in soup.select("select#pageListNo1 option"):
        text = option.get_text(strip=True)
        if "/" not in text:
            continue
        try:
            max_page = max(max_page, int(text.split("/")[-1]))
        except ValueError:
            pass

    return rows, max_page


def unique_new_rows(rows, seen_keys):
    unique_rows = []
    duplicate_count = 0

    for row in rows:
        key = tuple(row)
        if key in seen_keys:
            duplicate_count += 1
            continue

        seen_keys.add(key)
        unique_rows.append(row)

    return unique_rows, duplicate_count


def load_existing_keys(csv_path):
    seen_keys = set()
    if not csv_path.exists():
        return seen_keys

    with csv_path.open(newline="", encoding="utf-8-sig", errors="replace") as file:
        reader = csv.DictReader(file)
        for row in reader:
            key = (
                row.get("免許行政庁", "").strip(),
                row.get("免許証番号", "").strip(),
                row.get("会社名", "").strip(),
                row.get("代表者", "").strip(),
                row.get("事務所", "").strip(),
                row.get("所在地", "").strip(),
                row.get("詳細ID", "").strip(),
            )
            seen_keys.add(key)
    return seen_keys


def remove_nul_bytes(csv_path):
    if not csv_path.exists():
        return 0

    data = csv_path.read_bytes()
    nul_count = data.count(b"\x00")
    if not nul_count:
        return 0

    csv_path.write_bytes(data.replace(b"\x00", b""))
    return nul_count


def scrape_to_csv(
    output_file,
    start_no=START_NO,
    end_no=END_NO,
    range_size=RANGE_SIZE,
    sleep_seconds=SLEEP_SECONDS,
    append=False,
    progress=None,
):
    output_path = Path(output_file)
    session = create_session()
    total = 0
    removed_nul_count = remove_nul_bytes(output_path) if append else 0
    if removed_nul_count and progress:
        progress(f"removed NUL bytes from existing CSV: {removed_nul_count}")
    seen_keys = load_existing_keys(output_path) if append else set()
    mode = "a" if append and output_path.exists() else "w"
    write_header = mode == "w"

    with output_path.open(mode, newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        if write_header:
            writer.writerow(CSV_HEADERS)

        for start in range(start_no, end_no + 1, range_size):
            end = min(start + range_size - 1, end_no)
            label = f"{to_6digit(start)}-{to_6digit(end)}"
            if progress:
                progress(f"{label} ...")

            html = fetch_html(session, start, end, page=1)
            rows, max_page = parse_html(html)
            rows, duplicate_count = unique_new_rows(rows, seen_keys)
            for row in rows:
                writer.writerow([label] + row)
            total += len(rows)

            if progress:
                progress(f"  page 1/{max_page}: {len(rows)}件 skipped={duplicate_count}")

            for page in range(2, max_page + 1):
                time.sleep(sleep_seconds)
                html = fetch_html(session, start, end, page=page, page_count=max_page)
                rows, _ = parse_html(html)

                original_count = len(rows)
                rows, duplicate_count = unique_new_rows(rows, seen_keys)
                if original_count and not rows:
                    if progress:
                        progress(f"  page {page}/{max_page}: all duplicated, stop paging")
                    break

                for row in rows:
                    writer.writerow([label] + row)
                total += len(rows)

                if progress:
                    progress(f"  page {page}/{max_page}: {len(rows)}件 skipped={duplicate_count}")

            time.sleep(sleep_seconds)

    return total
