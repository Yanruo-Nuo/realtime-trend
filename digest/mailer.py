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
    msg["Subject"] = subject or f"Tech Hotspot Daily - {datetime.now().strftime('%Y-%m-%d')}"
    msg["From"] = user
    msg["To"] = mail_to
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    try:
        if port == 465:
            s = smtplib.SMTP_SSL(host, port, timeout=10)
        else:
            s = smtplib.SMTP(host, port, timeout=10)
            s.starttls()
        s.login(user, password)
        s.send_message(msg)
        s.quit()
        return True
    except Exception as e:
        print(f"Email send failed: {e}")
        return False


def build_digest_html(trends: list[dict], sources: dict) -> str:
    date = datetime.now().strftime('%Y-%m-%d')
    medals = {1: "1st", 2: "2nd", 3: "3rd"}

    rank_rows = ""
    for i, t in enumerate(trends[:10], 1):
        medal = medals.get(i, str(i))
        rank_rows += f"<tr><td style=\"padding:6px;text-align:center\">{medal}</td><td style=\"padding:6px\"><b>{t['keyword']}</b></td><td style=\"padding:6px;text-align:right;color:#666\">{t['count']}</td></tr>"

    src_rows = ""
    total = sum(sources.values()) or 1
    for name, count in sorted(sources.items(), key=lambda x: -x[1]):
        pct = int(count / total * 100)
        src_rows += f"<tr><td style=\"padding:6px\">{name}</td><td style=\"padding:6px;text-align:right\">{count}</td><td style=\"padding:6px;text-align:right;color:#666\">{pct}%</td></tr>"

    if not rank_rows:
        rank_rows = "<tr><td colspan=\"3\" style=\"padding:12px;text-align:center;color:#999\">No data available</td></tr>"
    if not src_rows:
        src_rows = "<tr><td colspan=\"3\" style=\"padding:12px;text-align:center;color:#999\">No data available</td></tr>"

    return f"""<html><body style="margin:0;padding:16px;font-family:arial,sans-serif">
<table width="580" cellpadding="0" cellspacing="0" style="border:1px solid #ddd">
<tr><td style="background:#4f46e5;padding:16px;text-align:center;color:white;font-size:18px"><b>Tech Hotspot Daily</b><br><span style="font-size:12px">{date}</span></td></tr>
<tr><td style="padding:12px">
<h3 style="margin:0 0 8px;font-size:14px">Top 10 Keywords</h3>
<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #eee">
<tr style="background:#f0f0f0"><th style="padding:6px">#</th><th style="padding:6px;text-align:left">Keyword</th><th style="padding:6px;text-align:right">Count</th></tr>
{rank_rows}
</table>
</td></tr>
<tr><td style="padding:0 12px 12px">
<h3 style="margin:0 0 8px;font-size:14px">Source Distribution</h3>
<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #eee">
<tr style="background:#f0f0f0"><th style="padding:6px;text-align:left">Source</th><th style="padding:6px;text-align:right">Articles</th><th style="padding:6px;text-align:right">%</th></tr>
{src_rows}
</table>
</td></tr>
<tr><td style="padding:10px;text-align:center;font-size:10px;color:#999;border-top:1px solid #eee">Realtime Trends Platform</td></tr>
</table></body></html>"""
