# 热点邮件重构 —— Qdrant 赋能的技术日报

## 当前问题
邮件内容只显示关键词词频（Rust 32次，Kubernetes 28次），
用户无法直接看到「这些热词对应的到底是哪些文章」。

## 新方案

```
Redis 热点词（hot_1h）
    ↓
取 Top 10 关键词
    ↓
每个词 → DashScope text-embedding-v2 → 搜索 Qdrant（tech_news 集合）
    ↓
合并所有结果，按 url 去重
    ↓
按 Qdrant score 降序排列
    ↓
取 Top 20 篇文章
    ↓
组装 HTML 邮件（标题 + URL + 来源）
```

## 新增依赖

- `dashscope` SDK（已有，用于 embedding）
- `qdrant-client` Python 包
- 网络：连 TechPulse AI 的 Qdrant 容器（`qdrant:6333`）

## 架构变动

```
realtime-trend/                    techpulse-ai/
┌──────────────┐                  ┌──────────────────┐
│ Redis        │                  │ Qdrant           │
│ hot_1h keys  │──────→ 搜索 ───→│ tech_news        │
│              │                  │ article payloads │
│ digest/      │                  └──────────────────┘
│ mailer.py    │
│ (调用embed+  │
│  qdrant搜索) │
└──────────────┘
```

## 邮件内容格式

```
┌──────────────────────────────────┐
│        技术热点日报              │
│        2026-05-24               │
├──────────────────────────────────┤
│  📌 基于热门关键词推荐文章       │
│                                  │
│  1. Rust 1.0 Released           │
│     hackernews  |  https://...  │
│  2. Kubernetes 2.0 Deep Dive    │
│     reddit      |  https://...  │
│  3. GPT-5 推理性能提升 10 倍     │
│     devto       |  https://...  │
│  ...                            │
├──────────────────────────────────┤
│  由 Realtime Trends Platform     │
│  + Qdrant 向量检索生成           │
└──────────────────────────────────┘
```

## 实施步骤
1. 添加 `qdrant-client` 到 requirements.txt
2. 创建 `digest/searcher.py` — Qdrant 搜索模块（embedding + query）
3. 修改 `digest/mailer.py` 的 `build_digest_html` 接收文章列表
4. 修改 `api/main.py` 的 `trigger_digest` 调用搜索
5. 测试

## 技术决策
- 使用 article-level 搜索（`VectorStore.search()`）而非 block-level，因为邮件需要完整摘要
- 关键词用 DashScope text-embedding-v2 转为向量后搜索
- 搜多个关键词 → 合并结果 → 按 URL 去重 → 按 score 排序
