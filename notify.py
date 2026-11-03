import json
import smtplib
import urllib.request
from email.mime.text import MIMEText
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, MAIL_FROM, GCHAT_WEBHOOK
from extensions import db
from models import Notification


def send_mail(to, subject, body, html=False):
    if not SMTP_HOST:
        print(f"[MAIL not configured] to={to} | {subject}")
        return False
    try:
        msg = MIMEText(body, "html" if html else "plain")
        msg["Subject"], msg["From"], msg["To"] = subject, MAIL_FROM, to
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as s:
            s.starttls()
            if SMTP_USER:
                s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg)
        return True
    except Exception as e:
        print("Mail failed:", e)
        return False


def send_chat(text):
    if not GCHAT_WEBHOOK:
        return False
    try:
        req = urllib.request.Request(GCHAT_WEBHOOK, data=json.dumps({"text": text}).encode(),
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception as e:
        print("Chat failed:", e)
        return False


def add_notification(user_id, message, link=None):
    db.session.add(Notification(user_id=user_id, message=message, link=link))
    db.session.commit()
