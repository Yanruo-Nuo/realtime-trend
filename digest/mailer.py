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
    # 纯文本 fallback
    import re
    plain = re.sub(r'<[^>]+>', '', html_body)
    plain = re.sub(r'\n{3,}', '\n\n', plain)
    msg.attach(MIMEText(plain.strip(), "plain", "utf-8"))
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
    date = datetime.now().strftime('%Y-%m-%d')
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}

    rank_rows = ""
    max_count = max((t["count"] for t in trends), default=1)
    for i, t in enumerate(trends[:10], 1):
        medal = medals.get(i, str(i))
        rank_rows += f"""
        <tr>
          <td style="padding:8px;text-align:center;font-size:16px">{medal}</td>
          <td style="padding:8px;font-size:14px"><b>{t['keyword']}</b></td>
          <td style="padding:8px;text-align:right;font-size:14px;color:#666">{t['count']}次</td>
        </tr>"""

    src_rows = ""
    total = sum(sources.values()) or 1
    for name, count in sorted(sources.items(), key=lambda x: -x[1]):
        pct = int(count / total * 100)
        src_rows += f"""
        <tr>
          <td style="padding:8px;font-size:14px">{name}</td>
          <td style="padding:8px;text-align:right;font-size:14px">{count}篇</td>
          <td style="padding:8px;text-align:right;font-size:12px;color:#999">{pct}%</td>
        </tr>"""

    return f"""<html>
<body style="margin:0;padding:20px;font-family:'Microsoft YaHei','微软雅黑',arial,sans-serif;background-color:#f4f4f4">
<table width="600" align="center" cellpadding="0" cellspacing="0" style="background-color:#ffffff;border-radius:8px;overflow:hidden">
<tr><td style="background-color:#4f46e5;padding:20px;text-align:center">
<h1 style="margin:0;font-size:22px;color:#ffffff">📊 技术热点日报</h1>
<p style="margin:4px 0 0;font-size:13px;color:#c7d2fe">{date}</p>
</td></tr>
<tr><td style="padding:16px">
<h2 style="margin:0 0 12px;font-size:16px;color:#333">🔥 今日热词 Top 10</h2>
<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #eee">
<tr style="background-color:#f8fafc"><th style="padding:8px;text-align:center;font-size:13px;color:#666">#</th><th style="padding:8px;text-align:left;font-size:13px;color:#666">关键词</th><th style="padding:8px;text-align:right;font-size:13px;color:#666">次数</th></tr>
{rank_rows}
</table>
</td></tr>
<tr><td style="padding:0 16px 16px">
<h2 style="margin:0 0 12px;font-size:16px;color:#333">📡 各源数据量</h2>
<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #eee">
<tr style="background-color:#f8fafc"><th style="padding:8px;text-align:left;font-size:13px;color:#666">来源</th><th style="padding:8px;text-align:right;font-size:13px;color:#666">篇数</th><th style="padding:8px;text-align:right;font-size:13px;color:#666">占比</th></tr>
{src_rows}
</table>
</td></tr>
<tr><td style="padding:16px;text-align:center;font-size:11px;color:#999;border-top:1px solid #eee">
<p style="margin:0">由 Realtime Trends Platform 自动生成</p>
</td></tr>
</table>
</body>
</html>"""
