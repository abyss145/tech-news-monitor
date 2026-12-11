"""Google News RSS에서 최근 한국어 특허 뉴스를 수집합니다."""

import argparse
import csv
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


KEYWORDS = (
    "특허법", "특허심사", "특허소송", "특허판례",
    "특허분쟁", "특허침해", "특허출원", "특허권",
)
DATA_DIR = Path(__file__).resolve().parent / "data"
KST = timezone(timedelta(hours=9))
LIMIT = 20
# 샘플은 고정된 시각을 기준으로 검사하므로 시간이 지나도 결과가 같습니다.
SAMPLE_NOW = datetime(2025, 1, 10, 12, tzinfo=KST)
FIELDS = ("기사 제목", "발행일(한국시간)", "언론사", "기사 링크", "검색 키워드")


def read_items(xml_data):
    """RSS 구조가 올바른지 확인하고 기사 항목을 꺼냅니다."""
    root = ET.fromstring(xml_data)
    channel = root.find("channel")
    if root.tag != "rss" or channel is None:
        raise ValueError("RSS 문서에 채널 정보가 없습니다.")
    return channel.findall("item")


def fetch_items(keyword):
    """한글 키워드를 URL에 넣을 수 있도록 인코딩합니다."""
    query = urlencode({
        "q": f"{keyword} when:7d",
        "hl": "ko",
        "gl": "KR",
        "ceid": "KR:ko",
    })
    with urlopen(f"https://news.google.com/rss/search?{query}", timeout=15) as response:
        return read_items(response.read())


def collect(now, sample_items=None):
    """키워드마다 최신 기사부터 최대 20개를 고르고 링크로 합칩니다."""
    cutoff = now - timedelta(days=7)
    articles = {}
    for keyword in KEYWORDS:
        try:
            if sample_items is None:
                items = fetch_items(keyword)
            else:
                items = [
                    item for item in sample_items
                    if keyword in [node.text for node in item.findall("keyword")]
                ]

            recent = []
            for item in items:
                published = parsedate_to_datetime(item.findtext("pubDate", ""))
                if published.utcoffset() is None:
                    raise ValueError("발행일에 시간대 정보가 없습니다.")
                if cutoff <= published <= now:
                    title = item.findtext("title", "").strip()
                    link = item.findtext("link", "").strip()
                    source = item.findtext("source", "").strip()
                    if not title or not link:
                        raise ValueError("RSS 기사에 제목 또는 링크가 없습니다.")
                    recent.append((published, title, source, link))
        except (URLError, OSError, ET.ParseError, ValueError) as error:
            raise RuntimeError(f"'{keyword}' 수집 실패: {error}") from error

        # 같은 키워드에 링크가 반복되어도 수집 한도를 한 번만 사용합니다.
        seen = set()
        for published, title, source, link in sorted(recent, reverse=True):
            if link in seen:
                continue
            seen.add(link)
            if link not in articles or published > articles[link][0]:
                keywords = articles[link][3] if link in articles else []
                articles[link] = (published, title, source, keywords)
            articles[link][3].append(keyword)
            if len(seen) == LIMIT:
                break
        print(f"{keyword}: {len(seen)}건")
    return articles


def save_csv(path, articles):
    """임시 파일에 전부 기록한 뒤 완성된 파일로만 기존 CSV를 교체합니다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", dir=path.parent,
            prefix=".news-", suffix=".tmp", delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            writer = csv.writer(stream)
            writer.writerow(FIELDS)
            for link, article in sorted(
                articles.items(), key=lambda entry: entry[1][0], reverse=True
            ):
                published, title, source, keywords = article
                writer.writerow((
                    title, published.astimezone(KST).isoformat(sep=" ", timespec="seconds"),
                    source, link, "; ".join(keywords),
                ))
        # Windows에서는 파일을 닫은 뒤에 교체해야 합니다.
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="로컬 가상 RSS로 테스트")
    args = parser.parse_args()
    try:
        if args.sample:
            items = read_items((DATA_DIR / "sample_news.xml").read_bytes())
            articles = collect(SAMPLE_NOW, items)
            filename = "sample_result.csv"
        else:
            articles = collect(datetime.now(KST))
            filename = "news.csv"
        save_csv(DATA_DIR / filename, articles)
    except (RuntimeError, OSError, ET.ParseError, ValueError) as error:
        print(f"오류: {error}\n기존 CSV는 그대로 유지됩니다.", file=sys.stderr)
        return 1

    if not articles:
        print("검색은 정상적으로 끝났지만 최근 7일 이내의 기사가 없습니다.")
    print(f"총 {len(articles)}건 저장: data/{filename}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
