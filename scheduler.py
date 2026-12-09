# scheduler.py
"""Run the crawler on a timer and email the JSON report."""

import asyncio
import os
import smtplib
import ssl
import time
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

from crawl import crawl_site_async
from json_report import write_json_report

# Load .env from the directory this script lives in
load_dotenv(Path(__file__).parent / ".env")

# --- Config from env vars (see .env.example) ---
CRAWL_URL = os.environ.get("CRAWL_URL", "https://learnwebscraping.dev/practice/ecommerce/")
CRAWL_INTERVAL_HOURS = float(os.environ.get("CRAWL_INTERVAL_HOURS", "24"))
CRAWL_MAX_PAGES = int(os.environ.get("CRAWL_MAX_PAGES", "100"))
CRAWL_CONCURRENCY = int(os.environ.get("CRAWL_CONCURRENCY", "5"))

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
EMAIL_FROM = os.environ.get("EMAIL_FROM", SMTP_USER)
EMAIL_TO = os.environ.get("EMAIL_TO", "")

# scheduler.py — with the other config
REPORT_PATH = os.environ.get("REPORT_PATH", "report.json")


def send_report_email(
    report_path: Path,
    subject: str,
) -> None:
    """Send an email with report.json attached."""
    if not (SMTP_USER and SMTP_PASSWORD and EMAIL_TO):
        print("Email config incomplete — skipping send (set SMTP_USER, SMTP_PASSWORD, EMAIL_TO)")
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    msg.set_content(
        f"Attached: {report_path.name} ({(report_path.stat().st_size / 1024):.1f} KB)"
    )

    with open(report_path, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="json",
            filename=report_path.name,
        )

    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls(context=context)
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)

    print(f"Email sent to {EMAIL_TO}")


async def run_once() -> None:
    """One crawl + write + email cycle."""
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Crawling {CRAWL_URL}")
    page_data = await crawl_site_async(
        CRAWL_URL,
        CRAWL_CONCURRENCY,
        CRAWL_MAX_PAGES,
    )
    write_json_report(page_data, REPORT_PATH)
    print(f"Crawl complete: {len(page_data)} pages")

    timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
    try:
        send_report_email(
            Path(REPORT_PATH),
            subject=f"Crawl report {CRAWL_URL} @ {timestamp}",
        )
    except Exception as e:
        print(f"Email send failed: {type(e).__name__}: {e}")
        print(f"(report.json is still saved at {REPORT_PATH})")

async def run_forever() -> None:
    """Run once, then every CRAWL_INTERVAL_HOURS hours."""
    interval_seconds = CRAWL_INTERVAL_HOURS * 3600
    print(f"Running on a {CRAWL_INTERVAL_HOURS}h interval")
    while True:
        try:
            await run_once()
        except Exception as e:
            # Don't let one bad run kill the scheduler
            print(f"Crawl run failed: {e}")
        print(f"Sleeping {CRAWL_INTERVAL_HOURS}h until next run")
        await asyncio.sleep(interval_seconds)


if __name__ == "__main__":
    # Support one-shot mode for cron: `python scheduler.py once`
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        asyncio.run(run_once())
    else:
        asyncio.run(run_forever())
