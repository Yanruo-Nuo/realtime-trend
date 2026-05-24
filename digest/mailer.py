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
    date = datetime.now().strftime('%Y-%m-%d')

    # Top 10 排行榜条形图
    rank_rows = ""
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    for i, t in enumerate(trends[:10], 1):
        medal = medals.get(i, f"<span style='color:#999'>{i:2d}</span>")
        bar_width = min(int(t["count"] / max(trends[0]["count"], 1) * 100), 100)
        bar = f"<div style='background:linear-gradient(90deg,#6366f1,#818cf8);width:{bar_width}%;height:20px;border-radius:4px;min-width:4px'></div>"
        rank_rows += f"<tr><td style='text-align:center;padding:6px'>{medal}</td><td style='padding:6px'><b>{t['keyword']}</b></td><td style='width:60%;padding:6px'>{bar}</td><td style='text-align:right;padding:6px;color:#666'>{t['count']}次</td></tr>\n"

    # 各源数据量
    src_rows = ""
    total = sum(sources.values())
    for name, count in sorted(sources.items(), key=lambda x: -x[1]):
        pct = f"{count/total*100:.0f}%" if total > 0 else ""
        src_rows += f"<tr><td style='padding:6px'>{name}</td><td style='padding:6px;text-align:right'>{count}篇</td><td style='padding:6px;color:#999'>{pct}</td></tr>\n"

    return f"""<html><body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f8fafc;padding:20px;color:#1e293b">
<div style="max-width:600px;margin:0 auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 4px 12px rgba(0,0,0,0.05)">
<div style="background:linear-gradient(135deg,#6366f1,#8b5cf6);padding:24px;text-align:center">
<h1 style="margin:0;font-size:20px;color:white">📊 技术热点日报</h1>
<p style="margin:6px 0 0;color:rgba(255,255,255,0.8);font-size:14px">{date}</p>
</div>
<div style="padding:20px">
<h2 style="font-size:16px;margin:0 0 12px">🔥 今日热词 Top 10</h2>
<table style="width:100%;border-collapse:collapse">{rank_rows}</table>
</div>
<div style="padding:0 20px 20px">
<h2 style="font-size:16px;margin:0 0 12px">📡 各源数据量</h2>
<table style="width:100%;border-collapse:collapse">{src_rows}</table>
</div>
<div style="padding:0 20px 20px;text-align:center;font-size:12px;color:#94a3b8">
<p>由 Realtime Trends Platform · Spark Streaming + Redis + FastAPI 自动生成</p>
</div>
</div></body></html>"""
