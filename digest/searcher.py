"""Qdrant 搜索模块 —— 从热点关键词搜文章"""

import os
import logging
from typing import Any

logger = logging.getLogger(__name__)

QDRANT_HOST = os.environ.get("QDRANT_HOST", "qdrant")
QDRANT_PORT = int(os.environ.get("QDRANT_PORT", "6333"))
TOP_K_PER_KEYWORD = 5     # 每个关键词 search top K
MAX_ARTICLES = 20         # 邮件最终最多展示文章数

ARTICLE_PAYLOAD_FIELDS = ["title", "url", "source", "summary"]


def _embed(text: str) -> list[float]:
    """用 DashScope text-embedding-v2 将文本转为向量"""
    try:
        import dashscope
        from dashscope import TextEmbedding
        dashscope.api_key = os.environ.get("DASHSCOPE_KEY", "")
        if not dashscope.api_key:
            logger.warning("DASHSCOPE_KEY not set")
            return []
        resp = TextEmbedding.call(
            model=TextEmbedding.Models.text_embedding_v2,
            input=text,
        )
        if resp.status_code == 200:
            return resp.output["embeddings"][0]["embedding"]
        logger.warning(f"Embedding API error: {resp.message}")
        return []
    except Exception as e:
        logger.warning(f"Embedding failed: {e}")
        return []


def _is_bad_summary(title: str, summary: str) -> bool:
    """判断摘要是否质量差（和标题相同或太短）"""
    if not summary or len(summary) < 10:
        return True
    return summary.strip()[:20] == title.strip()[:20]


def _llm_summarize(title: str) -> str:
    """用 LLM 从标题生成一句话摘要"""
    try:
        import dashscope
        dashscope.api_key = os.environ.get("DASHSCOPE_KEY", "")
        from dashscope import Generation
        prompt = f"根据标题「{title}」用一句话概括这篇文章可能的核心内容，15字以内，不要评价，不要开头语。"
        resp = Generation.call(
            model="qwen-plus",
            messages=[{"role": "system", "content": "你是一个专业的摘要助手，输出简洁准确的一句話摘要，不超过15字。"},
                      {"role": "user", "content": prompt}],
            result_format="message",
            max_tokens=50,
            temperature=0.1,
        )
        if resp.status_code == 200:
            text = resp.output.choices[0]["message"]["content"].strip()
            return text[:80]
    except Exception as e:
        logger.warning(f"LLM summary failed [{title[:20]}]: {e}")
    return ""


def search_keyword(keyword: str, top_k: int = TOP_K_PER_KEYWORD) -> list[dict]:
    """搜一个关键词，返回文章列表 [{title, url, source, score}]"""
    emb = _embed(keyword)
    if not emb:
        return []
    try:
        from qdrant_client import QdrantClient, models
        client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
        hits = client.query_points(
            collection_name="tech_news",
            query=emb,
            limit=top_k,
            with_payload=ARTICLE_PAYLOAD_FIELDS,
        ).points
        results = []
        for h in hits:
            p = h.payload or {}
            title = p.get("title", "")
            raw_summary = (p.get("summary") or "")[:150]
            if _is_bad_summary(title, raw_summary):
                raw_summary = _llm_summarize(title) or raw_summary[:80]
            results.append({
                "title": title,
                "url": p.get("url", ""),
                "source": p.get("source", ""),
                "summary": raw_summary[:150],
                "score": round(h.score, 3),
            })
        return results
    except Exception as e:
        logger.warning(f"Qdrant search failed [{keyword}]: {e}")
        return []


def search_trends(keywords: list[str]) -> list[dict]:
    """搜多个关键词，合并去重后按 score 排序"""
    seen_urls: set[str] = set()
    all_articles: list[dict] = []

    for kw in keywords:
        articles = search_keyword(kw)
        for a in articles:
            url = a.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_articles.append(a)

    # 按 score 降序
    all_articles.sort(key=lambda x: -x.get("score", 0))
    return all_articles[:MAX_ARTICLES]
