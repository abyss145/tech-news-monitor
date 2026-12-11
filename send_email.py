"""특허 뉴스 보고서와 수집 CSV를 Gmail로 보냅니다."""

import argparse
import os
import smtplib
import ssl
import sys
import warnings
from datetime import datetime
from email.errors import HeaderParseError
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import format_datetime
from getpass import GetPassWarning, getpass

from collect_news import DATA_DIR, KST


class UserError(Exception):
    """개인정보 없이 터미널에 표시할 수 있는 오류입니다."""


def create_message(now):
    """원본 CSV를 바이트로 첨부해 Excel용 UTF-8 BOM을 보존합니다."""
    report_path = DATA_DIR / "report.txt"
    csv_path = DATA_DIR / "news.csv"
    for path in (report_path, csv_path):
        if not path.is_file():
            raise UserError(
                f"data/{path.name} 파일이 없습니다. 먼저 collect_news.py와 "
                "analyze_news.py를 실행하세요."
            )

    try:
        report = report_path.read_text(encoding="utf-8-sig")
        attachment = csv_path.read_bytes()
    except (OSError, UnicodeError):
        raise UserError("보고서 또는 CSV를 읽을 수 없습니다. 파일과 인코딩을 확인하세요.") from None

    message = EmailMessage()
    message["Subject"] = f"[특허 뉴스] {now:%Y-%m-%d} 일일 동향 보고"
    message["Date"] = format_datetime(now)
    message.set_content(report)
    message.add_attachment(attachment, maintype="text", subtype="csv", filename=csv_path.name)
    return message


def read_address(value, label):
    """SMTP에 사용할 주소 한 개를 검사하며 실제 입력값은 오류에 표시하지 않습니다."""
    try:
        address = Address(addr_spec=value)
        if address.username and address.domain:
            return address
    except (ValueError, HeaderParseError):
        pass
    raise UserError(f"{label}에 올바른 이메일 주소 한 개를 입력하세요.")


def read_credentials():
    sender = os.getenv("GMAIL_ADDRESS", "").strip()
    password = "".join(os.getenv("GMAIL_APP_PASSWORD", "").split())
    recipient = os.getenv("EMAIL_RECIPIENT", "").strip()
    if not sys.stdin.isatty() and (not sender or not password):
        raise UserError("터미널에서 직접 실행하거나 GMAIL_ADDRESS와 GMAIL_APP_PASSWORD를 설정하세요.")

    if not sender:
        sender = input("발신 Gmail 주소: ").strip()
    from_address = read_address(sender, "발신 주소")
    to_address = read_address(recipient or sender, "수신 주소")
    if not password:
        # 숨김 입력을 지원하지 않는 터미널에서는 비밀번호가 보이기 전에 중단합니다.
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = "".join(getpass("Gmail 앱 비밀번호: ").split())
    if not password:
        raise UserError("Gmail 앱 비밀번호를 입력하세요.")
    return from_address, to_address, password


def send_message(message):
    sender, recipient, password = read_credentials()
    message["From"] = sender
    message["To"] = recipient

    smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
    try:
        # 서버 인증서를 확인하고 암호화 연결을 설정한 뒤에만 로그인합니다.
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(sender.addr_spec, password)
        smtp.send_message(message)
    finally:
        smtp.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="제목, 본문, 첨부 정보를 미리 보기")
    args = parser.parse_args()
    try:
        message = create_message(datetime.now(KST))
        if args.dry_run:
            print(f"제목: {message['Subject']}")
            print(f"본문:\n{message.get_body().get_content()}", end="")
            for part in message.iter_attachments():
                print(f"첨부파일: data/{part.get_filename()} ({len(part.get_payload(decode=True))}바이트)")
            return 0
        send_message(message)
    except UserError as error:
        print(f"오류: {error}", file=sys.stderr)
    except GetPassWarning:
        print("오류: 숨김 입력을 지원하는 VS Code 터미널에서 다시 실행하세요.", file=sys.stderr)
    except (EOFError, KeyboardInterrupt):
        print("이메일 발송을 취소했습니다.", file=sys.stderr)
    except smtplib.SMTPAuthenticationError:
        print("오류: Gmail 로그인에 실패했습니다. 발신 주소와 앱 비밀번호를 확인하세요.", file=sys.stderr)
    except smtplib.SMTPRecipientsRefused:
        print("오류: Gmail 서버가 수신 주소를 거부했습니다. 수신 주소를 확인하세요.", file=sys.stderr)
    except ssl.SSLError:
        print("오류: Gmail과 암호화 연결을 설정하지 못했습니다.", file=sys.stderr)
    except (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected):
        print("오류: Gmail 서버와 통신하지 못했습니다. 인터넷 연결을 확인하세요.", file=sys.stderr)
    except smtplib.SMTPException:
        print("오류: Gmail 서버가 발송을 처리하지 못했습니다.", file=sys.stderr)
    except OSError:
        print("오류: Gmail 서버와 통신하지 못했습니다. 인터넷 연결을 확인하세요.", file=sys.stderr)
    else:
        print("Gmail 서버가 이메일을 접수했습니다.")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
