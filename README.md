<div align="center">

# Realtime Trends Platform 🔥

**实时热点追踪平台** — PySpark Streaming · Redis · FastAPI · Qdrant 向量检索 · 每日邮件摘要

[![PySpark](https://img.shields.io/badge/Streaming-PySpark-E25A1C?logo=apache-spark)](https://spark.apache.org/)
[![Kafka](https://img.shields.io/badge/Message_Queue-Kafka-231F20?logo=apache-kafka)](https://kafka.apache.org/)
[![Redis](https://img.shields.io/badge/Cache-Redis-DC382D?logo=redis)](https://redis.io/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Qdrant](https://img.shields.io/badge/Vector_DB-Qdrant-red)](https://qdrant.tech/)
[![Docker](https://img.shields.io/badge/Deployment-Docker-2496ED?logo=docker)](https://www.docker.com/)

</div>

---

## 项目简介

基于 PySpark Structured Streaming 的实时热点追踪系统。消费 Kafka 中的技术文章数据流，通过滑动窗口聚合实时计算关键词热度，结合 Qdrant 向量检索和 LLM 摘要增强，每日自动推送技术日报邮件。

---

## 系统架构

```
Kafka ──→ PySpark Structured Streaming ──→ Redis（热点词 + 源统计）
                                                 ↓
                      DashScope embedding ← 热点关键词
                            ↓
                      Qdrant 向量检索（tech_news 集合）
                            ↓
                      qwen-plus 摘要生成
                            ↓
                      FastAPI → SMTP 邮件日报
```

**数据流：** Kafka 消费 → 10 分钟滑动窗口词频统计 → Redis 持久化 → API 查询 / 邮件推送

---

## 核心功能

| 功能 | 技术实现 | 说明 |
|------|---------|------|
| 实时流处理 | PySpark Structured Streaming | 10 分钟滑动窗口（5 分钟触发），Watermark 乱序处理 |
| 热点词缓存 | Redis Sorted Set | zrevrange 实时 Top-N 查询，支持 10min/1h/24h 粒度 |
| 文章检索 | Qdrant + DashScope embedding | 热点关键词 → 向量搜索 → 语义匹配推荐 |
| 摘要增强 | qwen-plus LLM | 对劣质摘要自动生成一句话描述 |
| 查询 API | FastAPI | `/api/v1/hot-trends`、`/api/v1/source-summary`、`/api/v1/digest` |
| 邮件日报 | SMTP（QQ 邮箱） | 每日自动推送，含文章标题+摘要+来源 |

---

## 快速开始

### 前置依赖

- Docker & Docker Compose
- 运行中的 Kafka 实例（可复用 TechPulse AI 的 `raw_tech_feeds` topic）
- 运行中的 Qdrant 实例（可复用 TechPulse AI 的 `tech_news` collection）

### 启动服务

```bash
# 1. 构建并启动 API 和 Redis
docker compose up -d api redis

# 2. 将容器接入 Qdrant 网络（如 Qdrant 在其他 Docker 网络中）
docker network connect mage-ai_default realtime-trend-api-1

# 3. 插入测试数据（可选）
docker exec realtime-trend-api-1 python3 -c "
import redis
r = redis.Redis(host='redis', port=6379, decode_responses=True)
r.zadd('hot_1h', {'Rust': 32, 'Kubernetes': 28, 'GPT-5': 24})
r.hset('source_counts', mapping={'hackernews': '45', 'reddit': '38'})
"

# 4. 触发邮件测试
curl http://localhost:8000/api/v1/digest
```

### API 端点

| 端点 | 说明 |
|------|------|
| `GET /health` | 健康检查 |
| `GET /api/v1/hot-trends?window=1h&top_n=10` | 热点关键词 TOP-N |
| `GET /api/v1/source-summary` | 各源数据量统计 |
| `GET /api/v1/digest` | 手动触发邮件日报 |

---

## 邮件日报样例

```
┌─────────────────────────────────────┐
│         技术热点日报                 │
│         2026-05-24                  │
├─────────────────────────────────────┤
│  今日推荐文章                       │
│  基于热门关键词通过向量检索匹配     │
│                                     │
│   1  K3sup – bootstrap K3s over...  │ hackernews │
│      一句话摘要内容                  │
│   2  ruvnet/ruflo                   │ github     │
│      自动生成的描述                 │
│  ...                                │
├─────────────────────────────────────┤
│  Realtime Trends Platform            │
│  + Qdrant 向量检索生成              │
└─────────────────────────────────────┘
```

---

## 技术栈

| 类别 | 技术 |
|------|------|
| 流处理 | PySpark Structured Streaming |
| 消息队列 | Apache Kafka |
| 缓存 | Redis |
| 向量检索 | Qdrant + DashScope text-embedding-v2 |
| LLM | qwen-plus（摘要生成） |
| API | FastAPI |
| 部署 | Docker Compose |

---

## 项目结构

```
realtime-trend/
├── streaming/
│   ├── spark_job.py        # PySpark Streaming 主作业
│   └── producer.py          # Kafka 模拟数据生成器
├── api/
│   ├── main.py              # FastAPI 入口
│   └── models.py            # Pydantic 模型
├── digest/
│   ├── searcher.py          # Qdrant 搜索 + LLM 摘要
│   ├── mailer.py            # SMTP 邮件发送
│   └── scheduler.py         # 定时调度
├── docker-compose.yml
└── Dockerfile
```

---

## 和 TechPulse AI 的关系

```
TechPulse AI（数据生产）         实时热点平台（数据消费）
  Kafka ─────────────────────→  Spark Streaming
  Qdrant ←───────────────────  DashScope embedding + 检索
```

两个项目独立部署，通过 Kafka 和 Qdrant 间接连接，可独立运行。
