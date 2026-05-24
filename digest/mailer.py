"""邮件发送 —— SMTP（SSL 465 / TLS 587）"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


def send_digest(html_body: str, subject: str = None) -> bool:
    host = os.environ.get("SMTP_HOST", "")
    port = int(os.environ.get("SMTP_PORT", "465"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASS", "")
    mail_to = os.environ.get("MAIL_TO", "")
    if not all([host, user, password, mail_to]):
        print("SMTP not configured, skipping email")
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject or f"📊 技术热点日报 — {datetime.now().strftime('%Y-%m-%d')}"
    msg["From"] = user
    msg["To"] = mail_to
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=10) as server:
                server.login(user, password)
                server.sendmail(user, mail_to, msg.as_string())
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.starttls()
                server.login(user, password)
                server.sendmail(user, mail_to, msg.as_string())
        print(f"Email sent to {mail_to}")
        return True
    except Exception as e:
        print(f"Email send failed: {e}")
        return False


def build_digest_html(trends: list[dict], sources: dict) -> str:
    rows = ""
    for i, t in enumerate(trends[:10], 1):
        bar = "█" * min(t["count"] // 2 + 1, 40)
        rows += f"<tr><td>{i}</td><td>{t['keyword']}</td><td>{bar} {t['count']}</td></tr>\n"
    source_rows = ""
    for name, count in sorted(sources.items(), key=lambda x: -x[1]):
        source_rows += f"<tr><td>{name}</td><td>{count}</td></tr>\n"
    date = datetime.now().strftime('%Y-%m-%d')
    return f"""<html><body style="font-family:sans-serif;padding:20px">
<h2>📊 技术热点日报 — {date}</h2>
<h3>过去 24 小时 Top 10</h3>
<table border="1" cellpadding="8" style="border-collapse:collapse">
<tr style="background:#f0f0f0"><th>#</th><th>关键词</th><th>提及次数</th></tr>
{rows}
</table>
<h3>各源数据量</h3>
<table border="1" cellpadding="8" style="border-collapse:collapse">
<tr style="background:#f0f0f0"><th>来源</th><th>文章数</th></tr>
{source_rows}
</table>
</body></html>"""
