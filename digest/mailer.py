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


def build_digest_html(articles: list[dict]) -> str:
    date = datetime.now().strftime('%Y-%m-%d')

    rows = ""
    if not articles:
        rows = "<tr><td colspan=\"4\" style=\"padding:16px;text-align:center;color:#999\">暂无推荐文章</td></tr>"
    else:
        for i, a in enumerate(articles[:20], 1):
            source = a.get("source", "?")
            title = a.get("title", "")
            url = a.get("url", "")
            summary = a.get("summary", "")
            # 过滤掉和标题相同的劣质摘要
            if summary and (summary.strip()[:20] == title.strip()[:20] or len(summary) < 10):
                summary = ""
            summary_display = f"<br><span style=\"font-size:12px;color:#666\">{summary}</span>" if summary else ""
            link = f"<a href=\"{url}\" style=\"color:#4f46e5;text-decoration:none\">{title}</a>" if url else title
            rows += f"<tr><td style=\"padding:6px;text-align:center;vertical-align:top;font-size:13px;color:#666;width:30px\">{i}</td>"
            rows += f"<td style=\"padding:6px;font-size:14px\">{link}{summary_display}</td>"
            rows += f"<td style=\"padding:6px;text-align:right;font-size:12px;color:#999;white-space:nowrap;width:80px\">{source}</td></tr>"

    return f"""<html><body style="margin:0;padding:16px;font-family:'Microsoft YaHei','微软雅黑',arial,sans-serif">
<table width="580" cellpadding="0" cellspacing="0" style="border:1px solid #ddd">
<tr><td style="background:#4f46e5;padding:16px;text-align:center;color:white;font-size:18px"><b>技术热点日报</b><br><span style="font-size:12px">{date}</span></td></tr>
<tr><td style="padding:12px">
<h3 style="margin:0 0 8px;font-size:14px">今日推荐文章</h3>
<p style="font-size:12px;color:#666;margin:0 0 8px">基于热门关键词通过向量检索匹配</p>
<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;border:1px solid #eee">
<tr style="background:#f0f0f0"><th style="padding:6px;width:30px">#</th><th style="padding:6px;text-align:left">文章</th><th style="padding:6px;text-align:right;width:80px">来源</th></tr>
{rows}
</table>
</td></tr>
<tr><td style="padding:10px;text-align:center;font-size:10px;color:#999;border-top:1px solid #eee">由 Realtime Trends Platform + Qdrant 向量检索生成</td></tr>
</table></body></html>"""
