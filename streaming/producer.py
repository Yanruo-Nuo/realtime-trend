"""模拟数据生成器 —— 向 Kafka 推送模拟文章"""

import json
import time
import random
from datetime import datetime

TECH_WORDS = [
    "Rust", "Kubernetes", "GPT-5", "PyTorch", "TensorFlow",
    "React", "Next.js", "Python", "Go", "Java",
    "Spark", "Flink", "Kafka", "Redis", "PostgreSQL",
    "Docker", "K8s", "AWS", "Azure", "GCP",
    "LLM", "RAG", "Agent", "MCP", "AIGC",
    "Linux", "Nginx", "TypeScript", "WebAssembly", "Edge Computing",
    "Microservices", "Serverless", "Data Engineering", "MLOps", "DevOps",
]

SOURCES = ["hackernews", "reddit", "devto", "github_trending", "lobsters", "rss_tech"]


def generate_article() -> dict:
    title_words = random.sample(TECH_WORDS, random.randint(2, 4))
    return {
        "source": random.choice(SOURCES),
        "source_id": str(random.randint(100000, 999999)),
        "title": " ".join(title_words) + " " + random.choice([
            "in 2026", "Best Practices", "Deep Dive", "Tutorial", "Review",
            "Guide", "Comparison",
        ]),
        "url": f"https://example.com/{random.randint(1000,9999)}",
        "author": f"user_{random.randint(1,100)}",
        "score": random.randint(0, 500),
        "published_at": datetime.utcnow().isoformat(),
    }


def run():
    try:
        from kafka import KafkaProducer
        producer = KafkaProducer(
            bootstrap_servers="kafka:9092",
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        topic = "raw_tech_feeds"
        print(f"Producer started: writing to {topic}")
        while True:
            batch_size = random.randint(1, 5)
            for _ in range(batch_size):
                producer.send(topic, value=generate_article())
            producer.flush()
            print(f"[{datetime.utcnow().strftime('%H:%M:%S')}] Pushed {batch_size}")
            time.sleep(10)
    except ImportError:
        print("kafka-python not installed. Dry-run mode:")
        while True:
            for _ in range(random.randint(1, 3)):
                a = generate_article()
                print(f"  {a['source']:20s} {a['title'][:60]}")
            time.sleep(10)


if __name__ == "__main__":
    run()
