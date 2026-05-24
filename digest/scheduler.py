"""邮件调度器 —— 每日定时推送"""

import os
import json
import time
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))


def _generate_and_send():
    """从 Redis 读取昨日热点，拼装邮件发送"""
    try:
        import redis as r
        client = r.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    except Exception as e:
        print(f"Redis error in scheduler: {e}")
        return

    try:
        trends = client.zrevrange("hot_1h", 0, 49, withscores=True)
        trends_data = [{"keyword": k, "count": int(c)} for k, c in trends]
    except Exception:
        trends_data = []

    try:
        sources_raw = client.hgetall("source_counts")
        sources = {k: int(v) for k, v in sources_raw.items()}
    except Exception:
        sources = {}

    from digest.mailer import build_digest_html, send_digest
    html = build_digest_html(trends_data, sources)
    send_digest(html)


def start_scheduler():
    """启动每日定时任务（默认 09:00）"""
    scheduler = BackgroundScheduler()

    # 每日 09:00 发送
    scheduler.add_job(
        _generate_and_send,
        CronTrigger(hour=9, minute=0),
        id="daily_digest",
        name="每日技术热点日报",
    )

    # 也暴露手动触发通过 /api/v1/digest
    scheduler.start()
    print("Digest scheduler started (daily at 09:00)")
    return scheduler


if __name__ == "__main__":
    s = start_scheduler()
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        s.shutdown()
