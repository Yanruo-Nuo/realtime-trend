# 实时热点追踪平台 — 设计文档

> 独立于 TechPulse AI 的实时流处理项目。PySpark Structured Streaming 消费 Kafka，
> 多粒度滑动窗口聚合关键词词频与源数据量，结果存入 Redis，提供 API 实时查询
> 和每日邮件摘要推送。

---

## 架构

```
Kafka ──→ PySpark Structured Streaming ──→ Redis ──→ FastAPI
  ↑              ↓                                    ↓
TechPulse    邮件调度器 (每日 09:00)            GET /api/v1/hot-trends
或其他       → SMTP 发送                        GET /api/v1/source-summary
数据源                                          GET /api/v1/digest (手动)
```

## 核心能力

| 模块 | 技术 | 功能 |
|------|------|------|
| 流处理 | PySpark Structured Streaming | 消费 Kafka，分词，滑动窗口计数 |
| 存储 | Redis | 实时热点 TopN、源聚合缓存 |
| 查询 API | FastAPI | 热点趋势 / 源统计 / 手动触发邮件 |
| 邮件推送 | APScheduler + smtplib | 每日 09:00 Markdown 格式日报 |
| 部署 | Docker Compose | 独立服务，不依赖 TechPulse AI |

## 技术栈

- Python 3.10+
- PySpark 3.5+（Structured Streaming）
- Kafka（消费 TechPulse AI 或任意 topic）
- Redis（在线缓存 + 计数器）
- FastAPI（API 服务）
- APScheduler（定时任务）
- Prometheus + Grafana（监控）

## 窗口设计

| 窗口 | 粒度 | 用途 |
|------|------|------|
| 10 分钟 | 关键词词频 | 即时热点 |
| 1 小时 | 关键词词频 | 小时趋势 |
| 24 小时 | 关键词词频 + 源统计 | 日报摘要 |

## 和 TechPulse AI 的关系

- 代码、目录、Git 完全独立
- 仅通过 Kafka 间接连接（可替换为任意数据源）
- 面试时作为独立项目介绍，不混淆
