"""수집한 특허 뉴스 CSV를 분석해 텍스트 보고서를 작성합니다."""

import argparse
import csv
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta

from collect_news import DATA_DIR, FIELDS, KEYWORDS, KST, SAMPLE_NOW


@dataclass
class Article:
    title: str
    published: datetime
    source: str
    link: str
    keywords: set[str]


def read_articles(path):
    """같은 링크는 한 기사로 합치고 가장 최근 행의 기사 정보를 사용합니다."""
    articles = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("수집 프로그램에서 사용하는 CSV 열을 찾을 수 없습니다.")
        for row in reader:
            if None in row or any(row[field] is None for field in FIELDS):
                raise ValueError(f"CSV {reader.line_num}번째 줄의 열 개수를 확인하세요.")
            title, date_text, source, link, keyword_text = (
                row[field].strip() for field in FIELDS
            )
            try:
                published = datetime.fromisoformat(date_text)
                if published.utcoffset() is None:
                    raise ValueError
            except ValueError:
                raise ValueError(
                    f"CSV {reader.line_num}번째 줄의 발행일과 시간대를 확인하세요."
                ) from None
            if not title or not link:
                raise ValueError(f"CSV {reader.line_num}번째 줄에 제목 또는 링크가 없습니다.")

            keywords = {word.strip() for word in keyword_text.split(";") if word.strip()}
            previous = articles.get(link)
            if previous is not None:
                previous.keywords.update(keywords)
                keywords = previous.keywords
            if previous is None or published > previous.published:
                articles[link] = Article(title, published.astimezone(KST), source, link, keywords)
    return sorted(articles.values(), key=lambda article: article.published, reverse=True)


def build_report(articles, now, *, sample):
    """한국시간 달력 날짜로 나누어 당일, 전일과 최근 7일을 집계합니다."""
    today = now.date()
    yesterday = today - timedelta(days=1)
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    observed_keywords = {keyword for article in articles for keyword in article.keywords}
    keywords = (*KEYWORDS, *sorted(observed_keywords.difference(KEYWORDS)))
    daily_totals = Counter()
    daily_keywords = {day: Counter() for day in days}
    keyword_totals = Counter()
    for article in articles:
        keyword_totals.update(article.keywords)
        day = article.published.date()
        if day in daily_keywords:
            daily_totals[day] += 1
            daily_keywords[day].update(article.keywords)

    title = "특허 뉴스 동향 보고서 (가상 샘플)" if sample else "특허 뉴스 동향 보고서"
    lines = [
        title,
        f"집계 기준 시각 (한국시간) {now:%Y-%m-%d %H:%M:%S}",
        "이 보고서는 수집된 기사만 집계합니다. 전체 언론 보도량과는 다릅니다.",
        "당일 기사는 아직 집계 중이므로 전일과 비교한 수치는 잠정치입니다.",
        "여러 키워드에 해당하는 기사는 각 키워드에 한 번씩 집계합니다.",
        "",
        f"전체 뉴스 (링크 중복 제거) {len(articles)}건",
        f"오늘 ({today}) {daily_totals[today]}건",
        f"어제 ({yesterday}) {daily_totals[yesterday]}건",
        f"전체 전일 대비 {daily_totals[today] - daily_totals[yesterday]:+d}건",
        "",
        "[키워드별 건수와 전일 대비]",
        "키워드 | 전체 | 어제 | 오늘 | 증감 | 증감률",
    ]
    for keyword in keywords:
        before = daily_keywords[yesterday][keyword]
        current = daily_keywords[today][keyword]
        change = current - before
        rate = f"{change / before:+.1%}" if before else "계산 불가"
        lines.append(f"{keyword} | {keyword_totals[keyword]} | {before} | {current} | {change:+d} | {rate}")

    lines.extend(["", "[최근 7일 날짜별·키워드별 기사 건수 (오늘 포함)]"])
    lines.append(" | ".join(("날짜", "합계", *keywords)))
    for day in days:
        counts = (daily_keywords[day][keyword] for keyword in keywords)
        lines.append(" | ".join((str(day), str(daily_totals[day]), *map(str, counts))))

    lines.extend(["", "[최근 발행 기사 (최대 10건)]"])
    if not articles:
        lines.append("수집된 기사가 없습니다.")
    for number, article in enumerate(articles[:10], start=1):
        lines.extend([
            f"{number}. {article.title}",
            f"   {article.published:%Y-%m-%d %H:%M:%S} KST | {article.source or '언론사 정보 없음'}",
            f"   {article.link}",
        ])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="가상 기사 CSV를 분석")
    args = parser.parse_args()

    input_path = DATA_DIR / ("sample_result.csv" if args.sample else "news.csv")
    output_path = DATA_DIR / ("sample_report.txt" if args.sample else "report.txt")
    now = SAMPLE_NOW if args.sample else datetime.now(KST)
    if not input_path.is_file():
        sample_option = " --sample" if args.sample else ""
        print(
            f"오류: data/{input_path.name} 파일을 찾을 수 없습니다. "
            f"먼저 python collect_news.py{sample_option} 명령을 실행하세요.",
            file=sys.stderr,
        )
        return 1
    try:
        report = build_report(read_articles(input_path), now, sample=args.sample)
        output_path.write_text(report, encoding="utf-8")
    except (OSError, ValueError, csv.Error) as error:
        print(f"분석 또는 저장 실패: {error}", file=sys.stderr)
        return 1

    print(report, end="")
    print(f"저장 위치 data/{output_path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
