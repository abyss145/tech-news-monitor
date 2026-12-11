# 특허 뉴스 및 제도 동향 자동 모니터링 시스템

특허 관련 한국어 뉴스를 수집해 날짜별·키워드별 동향을 집계하고, 일일 보고서를 Gmail로 전달하는 대학 실습 프로젝트입니다. Windows에서 직접 실행할 수 있으며, GitHub Actions에서 매일 한국시간 오전 8시에 실행하도록 설정할 수 있습니다.

## 개발 배경과 기획 의도

특허법 개정, 심사, 소송과 같은 주제는 여러 검색어를 반복해서 확인해야 합니다. 이 과제에서는 검색과 집계를 자동화해 최근 기사와 보도 흐름을 한 번에 살펴보고, 보고서에서 원문 링크로 이동할 수 있게 했습니다. 수집·분석·발송을 별도 프로그램으로 구성해 각 단계를 터미널에서 확인할 수 있습니다. 가상 RSS를 제공하므로 인터넷과 Gmail 계정 없이도 수집과 분석을 실습할 수 있습니다.

## 주요 기능

- **뉴스 수집** — Google News RSS에서 특허법, 특허심사, 특허소송, 특허판례, 특허분쟁, 특허침해, 특허출원, 특허권을 검색합니다. 실행 시각 기준 최근 7일 이내의 기사를 키워드별로 최신순 최대 20건씩 수집합니다. 같은 링크를 한 행으로 합치고 검색 키워드는 모두 보존합니다. 기사 제목, 한국시간 발행일, 언론사, 링크, 검색 키워드를 Excel에서 열기 쉬운 UTF-8 BOM CSV로 저장합니다.
- **동향 분석** — 전체 기사 수, 키워드별 기사 수, 오늘과 어제의 차이, 키워드별 증감률, 오늘을 포함한 최근 7개 날짜의 동향을 집계합니다. 전일이 0건이면 증감률을 `계산 불가`로 표시합니다. 최근 기사 최대 10건의 제목, 발행일, 언론사, 링크를 보고서에 담습니다.
- **이메일 발송** — 한국시간 기준 `[특허 뉴스] YYYY-MM-DD 일일 동향 보고` 제목으로 보고서 본문과 원본 CSV를 보냅니다. `--dry-run`으로 제목, 본문, 첨부파일 이름과 크기를 확인할 수 있습니다.
- **자동 실행과 오류 처리** — GitHub Actions가 수집, 분석, 발송을 순서대로 실행합니다. 앞 단계가 실패하면 후속 단계가 중단됩니다. 수집 프로그램은 접속 오류와 정상 검색 결과 0건을 구분하며, 수집에 실패하면 기존 CSV를 보존합니다.

## 시스템 구성과 데이터 처리 흐름

```mermaid
flowchart TD
    A["Google News RSS"] --> B["collect_news.py · 기사 수집 및 링크 중복 제거"]
    B --> C["data/news.csv"]
    C --> D["analyze_news.py · 한국시간 기준 집계"]
    D --> E["data/report.txt"]
    C --> F["send_email.py · CSV 첨부"]
    E --> F
    F --> G["Gmail SMTP · 보고서 발송"]
    F --> H["--dry-run · 터미널 미리보기"]
    S["data/sample_news.xml"] --> T["collect_news.py --sample"]
    T --> U["data/sample_result.csv"]
    U --> V["analyze_news.py --sample"]
    V --> W["data/sample_report.txt"]
```

수집 단계의 7일은 실행 시각을 기준으로 한 168시간입니다. 분석의 7일 표는 한국시간 달력으로 오늘과 앞선 6개 날짜를 표시합니다. 자정 전후에는 이 두 범위가 달라질 수 있습니다.

## 개발 환경과 라이브러리

| 구분 | 환경 또는 도구 |
| --- | --- |
| 로컬 개발 | Windows, VS Code, PowerShell, Python 3.11.2 |
| 개발 보조 | Codex |
| 자동 실행 | GitHub Actions, `ubuntu-latest`, Python 3.11 |
| RSS 수집 | `urllib`, `xml.etree.ElementTree` |
| 날짜 처리와 집계 | `datetime`, `csv`, `collections.Counter` |
| 이메일 | `email`, `smtplib`, `ssl`, `getpass` |

Python 표준 라이브러리만 사용합니다. `requirements.txt`에는 설치할 외부 패키지가 없습니다.

## 폴더와 파일

| 경로 | 역할 |
| --- | --- |
| [collect_news.py](collect_news.py) | RSS를 읽고 기사 목록을 CSV로 저장합니다. |
| [analyze_news.py](analyze_news.py) | CSV를 분석해 터미널과 텍스트 파일에 보고서를 출력합니다. |
| [send_email.py](send_email.py) | 보고서와 CSV로 이메일을 만들고 미리보기 또는 발송을 실행합니다. |
| [requirements.txt](requirements.txt) | 설치에 필요한 패키지 목록 파일입니다. |
| [data/sample_news.xml](data/sample_news.xml) | 공개 저장소에 포함하는 오프라인 테스트용 가상 RSS입니다. |
| [.github/workflows/daily_news.yml](.github/workflows/daily_news.yml) | 예약 실행, 수동 미리보기, Gmail 발송을 설정합니다. |
| [.gitignore](.gitignore) | 가상환경, 생성 결과와 로컬 비밀정보 파일을 Git에서 제외합니다. |
| `data/news.csv`, `data/report.txt` | 실제 수집과 분석으로 생성되는 파일입니다. |
| `data/sample_result.csv`, `data/sample_report.txt` | 샘플 실행으로 생성되는 파일입니다. |
| `.venv/` | 로컬 Python 가상환경입니다. |

## Windows에서 설치하고 실행하기

Python 3.11이 설치된 Windows에서 VS Code로 프로젝트 폴더를 열고 **터미널 → 새 터미널**에서 PowerShell을 사용합니다. 이 프로젝트를 받은 위치가 다르면 첫 줄의 경로를 바꿉니다. 이미 `.venv`가 있으면 가상환경 생성 명령은 건너뛸 수 있습니다.

```powershell
Set-Location C:\projects\tech-news-monitor
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`py` 명령이 없다면 `python --version`으로 3.11이 설치됐는지 확인한 뒤 `python -m venv .venv`를 사용합니다. 아래 명령은 가상환경의 Python을 직접 실행하므로 활성화 없이 사용할 수 있습니다.

```powershell
.\.venv\Scripts\python.exe -X utf8 collect_news.py
.\.venv\Scripts\python.exe -X utf8 analyze_news.py
```

실제 수집에는 인터넷 연결이 필요합니다. 수집이 성공한 뒤 분석을 실행하면 `data/news.csv`와 `data/report.txt`를 확인할 수 있습니다.

### 인터넷 없이 샘플 테스트

```powershell
.\.venv\Scripts\python.exe -X utf8 collect_news.py --sample
.\.venv\Scripts\python.exe -X utf8 analyze_news.py --sample
```

터미널과 `data/sample_report.txt`에 전체 **3건**, 오늘 **1건**, 어제 **0건**이 표시됩니다. 샘플 기준 시각은 한국시간 2025년 1월 10일 12시입니다. `data/sample_result.csv`에서 같은 링크가 한 행으로 합쳐지고 `특허법; 특허출원`이 함께 기록된 것을 확인할 수 있습니다.

## Gmail 앱 비밀번호 설정과 발송

1. Google 계정의 **보안**에서 2단계 인증을 켜고 **앱 비밀번호**를 발급합니다. 학교·조직 계정 등에서는 계정 정책에 따라 앱 비밀번호 메뉴가 표시되지 않을 수 있습니다. [Google 앱 비밀번호 도움말](https://support.google.com/mail/answer/185833)
2. 실제 뉴스를 수집하고 분석한 뒤 아래 미리보기 명령으로 제목, 보고서 본문과 CSV 첨부 정보를 확인합니다. 미리보기에는 계정 정보가 필요하지 않습니다. 이메일 프로그램은 `data/report.txt`와 `data/news.csv`를 읽습니다.

   ```powershell
   .\.venv\Scripts\python.exe -X utf8 send_email.py --dry-run
   ```

3. 실제 발송을 할 때만 아래 명령을 실행합니다. `GMAIL_ADDRESS`와 `GMAIL_APP_PASSWORD` 환경변수가 비어 있으면 터미널에서 발신 Gmail 주소와 앱 비밀번호를 입력합니다. 앱 비밀번호는 화면에 표시되지 않습니다. `EMAIL_RECIPIENT`를 설정하지 않으면 발신 주소로 보냅니다. Gmail의 `smtp.gmail.com:587`에 STARTTLS로 암호화한 뒤 로그인합니다. [Gmail SMTP 설정](https://support.google.com/mail/answer/7104828)

   ```powershell
   .\.venv\Scripts\python.exe -X utf8 send_email.py
   ```

## GitHub Actions 자동 실행과 Secrets

1. [.github/workflows/daily_news.yml](.github/workflows/daily_news.yml)을 저장소의 기본 브랜치에 포함합니다. 예약 설정 `0 23 * * *`는 UTC 23시이며 한국시간으로 다음 날 오전 8시입니다. GitHub 서버 부하에 따라 실제 시작 시각은 늦어질 수 있습니다. [GitHub 예약 실행 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
2. 저장소의 **Settings → Secrets and variables → Actions → New repository secret**에서 아래 항목을 하나씩 등록합니다. 실제 값은 GitHub의 Secret 입력란에만 붙여넣습니다. [GitHub Secrets 설정 문서](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)

   | 이름 | 입력할 값 |
   | --- | --- |
   | `GMAIL_ADDRESS` | Gmail 발신 주소 |
   | `GMAIL_APP_PASSWORD` | Google에서 발급받은 앱 비밀번호 |
   | `EMAIL_RECIPIENT` | 보고서를 받을 이메일 주소 |

3. **Actions → 특허 뉴스 일일 동향 → Run workflow**에서 수동 실행을 시작합니다. 기본값은 미리보기입니다. **실제 이메일 발송**을 선택하면 발송을 시도합니다. 예약 실행은 자동으로 발송을 시도하며, Secret이 하나라도 비어 있으면 값을 출력하거나 입력을 기다리지 않고 종료합니다.
4. 실행 상세 화면에서 수집과 분석, 미리보기 또는 발송 단계의 결과를 확인합니다. 공개 저장소에서는 분석 보고서와 미리보기 본문이 Actions 로그에 표시될 수 있으므로 로그에 게시되는 기사 목록도 함께 고려합니다.

## Codex를 활용한 개발 과정

아래 프롬프트는 단계별로 실제 요청한 핵심 내용을 요약한 것입니다.

| 단계 | 핵심 Codex 프롬프트 | 구현 결과 |
| --- | --- | --- |
| 1. 수집 | “Google News RSS에서 특허 관련 뉴스 8개 키워드를 최근 7일, 키워드별 최대 20건씩 수집하고, 중복 링크의 키워드를 보존해 CSV에 저장해 줘. 인터넷 없이도 샘플을 실행할 수 있게 해 줘.” | 수집 스크립트, UTF-8 BOM CSV, 가상 RSS |
| 2. 분석 | “기존 CSV를 읽어 한국시간 기준 오늘과 어제를 비교하고, 키워드별 증감과 7일 동향, 최근 기사를 보고서에 정리해 줘.” | 분석 스크립트, 실제·샘플 보고서 |
| 3. 발송 | “Gmail SMTP로 보고서와 CSV를 보내고, 앱 비밀번호는 숨김 입력으로 받아 줘. 실제 발송 없이 확인할 옵션도 만들어 줘.” | SMTP 발송과 `--dry-run` 미리보기 |
| 4. 자동화 | “GitHub Actions에서 매일 한국시간 오전 8시에 수집·분석·발송하고, 수동 실행은 기본적으로 미리보기로 설정해 줘.” | 예약·수동 워크플로와 Secrets 연동 |
| 5. 제출 준비 | “현재 소스와 설정을 확인해 한국어 README를 작성하고, 공개 전에 개인정보와 비밀정보 노출을 점검해 줘.” | 실행 안내와 제출 전 파일 점검 |

## 실제 오류와 디버깅

| 확인한 오류 | 해결 및 검증 |
| --- | --- |
| Codex 환경의 첫 실제 RSS 요청에서 Windows 네트워크 접근 제한 `WinError 10013`이 발생했습니다. | 네트워크 접근 권한으로 다시 실행해 실제 수집에 성공했습니다. 별도로 접속 실패를 재현해 기존 CSV가 유지되는 것을 확인했습니다. |
| 초기 `requirements.txt`의 한글 주석을 Windows의 `pip`가 CP949로 읽다가 `UnicodeDecodeError`가 발생했습니다. | 주석을 영문으로 바꾼 뒤 `pip` 명령과 가상환경의 샘플 실행이 성공했습니다. |
| 분석 검증 명령이 PowerShell 파이프를 통과할 때 한글이 깨져 검사가 실패했습니다. | 검증 명령의 파이프 인코딩을 UTF-8로 지정하고 다시 실행해 키워드 병합과 증감률 검사를 통과했습니다. |

## 실행 결과와 검증 범위

- **과제 제출용 실제 결과** — 작성자가 제공한 최초 수집 결과는 **120건 저장**입니다. 현재 프로젝트의 CSV를 분석한 보고서에서도 중복 제거 후 **120건**을 확인했습니다. 별도의 초기 Codex 수집 실행 기록에는 **121건**이 남아 있으며, 현재 확인한 120건과는 집계 시점이 다른 기록입니다.
- **Gmail 수신** — 작성자가 Windows에서 직접 발송해 보고서 이메일 수신에 성공했습니다. Codex는 기존 보고서로 미리보기와 모의 SMTP 검사를 수행했습니다.
- **오프라인 샘플** — 제출 대상 파일만 복사한 폴더에서 샘플 수집과 분석을 실행해 가상 기사 3건과 별도 샘플 보고서가 생성되는 것을 확인했습니다.
- **자동 실행** — 워크플로의 `actionlint` 검사와 Secrets 누락 시 발송 중단 검사를 로컬에서 통과했습니다. GitHub 서버에서의 예약·수동 실행 및 서버에서의 메일 발송은 아직 확인하지 않았습니다.

## 한계와 개선 방향

- **수집 범위** — Google News가 제공한 RSS와 키워드별 최대 20건을 바탕으로 집계합니다. 전체 언론 보도량이나 법령·판례 원문을 직접 조사한 결과와는 차이가 있습니다. 향후 공공기관의 법령, 심사 지침, 판례 자료를 별도 출처로 추가할 수 있습니다.
- **중복 처리** — 링크가 같을 때 병합하므로 같은 기사가 다른 링크로 제공되면 여러 건으로 남을 수 있습니다. 원문 URL과 제목을 함께 사용해 중복 판별을 개선할 수 있습니다.
- **집계 시점과 이력** — 당일 수치는 집계 중이며 CSV는 실행할 때마다 최신 결과로 교체됩니다. 날짜별 수집 이력을 누적하고, 같은 시간대의 기사 수를 비교하면 추세를 더 일관되게 해석할 수 있습니다.

## 공개 제출 전 확인

- Python 소스 3개, 워크플로, `requirements.txt`, 가상 RSS, `.gitignore`, README를 업로드 대상에 포함합니다.
- `.venv/`, 실제 뉴스 CSV와 보고서, 샘플 실행 결과, `.env` 및 비밀정보 파일은 `.gitignore`로 제외합니다. 이미 Git으로 추적 중인 파일에는 새 무시 규칙이 자동으로 적용되지 않으므로 공개 전 변경 목록과 과거 커밋도 확인합니다.
- 실제 이메일 주소, 앱 비밀번호, API 키를 소스나 설정에 넣지 않습니다. 커밋할 파일과 함께 공유할 실행 로그나 화면 캡처에도 비밀정보가 없는지 확인합니다.
