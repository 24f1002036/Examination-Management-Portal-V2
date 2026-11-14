import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Email configuration (optional). If left empty, email notifications will only be printed to the console.
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
MAIL_FROM = os.getenv("MAIL_FROM", "emp@example.com")

# Google Chat webhook configuration (optional).
GCHAT_WEBHOOK = os.getenv("GCHAT_WEBHOOK", "")
