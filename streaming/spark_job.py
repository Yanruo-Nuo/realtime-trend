"""PySpark Structured Streaming 主作业 —— 消费 Kafka，分词，窗口聚合"""

import json
import os
import re

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, explode, split, window, lower, regexp_replace,
    count as spark_count, current_timestamp
)
from pyspark.sql.types import StructType, StructField, StringType, IntegerType

KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "raw_tech_feeds")
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))

# Kafka 消息 schema
ARTICLE_SCHEMA = StructType([
    StructField("source", StringType()),
    StructField("source_id", StringType()),
    StructField("title", StringType()),
    StructField("url", StringType()),
    StructField("author", StringType()),
    StructField("score", IntegerType()),
    StructField("published_at", StringType()),
])

# 用于分词的正则（提取英文单词 + 中文字符）
WORD_PATTERN = r"[a-zA-Z0-9+#.]+|[\u4e00-\u9fa5]{2,4}"


def _extract_words(title: str) -> list[str]:
    """从标题中提取关键词（去停用词）"""
    if not title:
        return []
    words = re.findall(WORD_PATTERN, title.lower())
    stopwords = {"the", "a", "an", "in", "of", "to", "for", "and", "or", "is",
                 "on", "at", "by", "with", "from", "as", "vs", "its", "it"}
    return [w for w in words if w not in stopwords and len(w) > 1]


def _save_to_redis(batch_df, epoch_id):
    """foreachBatch 回调：将窗口聚合结果写入 Redis"""
    try:
        import redis
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        rows = batch_df.collect()
        for row in rows:
            key = f"hot_10min:{row.window_start.timestamp()}"
            word = row.word
            count = row.count
            r.zincrby(key, count, word)
            r.expire(key, 7200)  # 2h 过期
        # 汇总到小时级
        hour_key = f"hot_1h:{rows[0].window_start.timestamp() // 3600 * 3600}" if rows else "hot_1h"
        for row in rows:
            r.zincrby(hour_key, row.count, row.word)
            r.expire(hour_key, 86400)
    except Exception as e:
        print(f"Redis write error: {e}")


def run():
    spark = SparkSession.builder \
        .appName("realtime-trend") \
        .config("spark.sql.shuffle.partitions", "4") \
        .getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    # 读取 Kafka
    df = spark.readStream \
        .format("kafka") \
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP) \
        .option("subscribe", KAFKA_TOPIC) \
        .option("startingOffsets", "latest") \
        .option("failOnDataLoss", "false") \
        .load()

    # 解析 JSON
    parsed = df.select(
        col("timestamp").alias("event_time"),
        json.from_json(col("value").cast("string"), ARTICLE_SCHEMA).alias("article")
    ).select(
        "event_time", col("article.*")
    )

    # 分词 → explode → 窗口计数
    words_df = parsed.select(
        "event_time", "source",
        explode(split(
            regexp_replace(lower(col("title")), "[^a-zA-Z0-9\\u4e00-\\u9fa5+#]", " "),
            "\\s+"
        )).alias("word_raw")
    ).filter(col("word_raw") != "")

    # 10 分钟滑动窗口（每 5 分钟触发一次）
    windowed_counts = words_df \
        .withWatermark("event_time", "2 minutes") \
        .groupBy(window(col("event_time"), "10 minutes", "5 minutes"), col("word_raw")) \
        .agg(spark_count("*").alias("count")) \
        .select("window", col("word_raw").alias("word"), "count")

    query = windowed_counts.writeStream \
        .foreachBatch(_save_to_redis) \
        .outputMode("update") \
        .trigger(processingTime="60 seconds") \
        .start()

    # 源计数（每秒统计各源文章数）
    source_counts = parsed.groupBy(
        window(col("event_time"), "1 minute"),
        col("source")
    ).agg(spark_count("*").alias("article_count"))

    def save_source_count(batch_df, epoch_id):
        try:
            import redis
            r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            for row in batch_df.collect():
                r.hincrby("source_counts", row.source, row.article_count)
                r.expire("source_counts", 7200)
        except Exception as e:
            print(f"Redis source write error: {e}")

    query2 = source_counts.writeStream \
        .foreachBatch(save_source_count) \
        .outputMode("update") \
        .start()

    query.awaitTermination()
    query2.awaitTermination()


if __name__ == "__main__":
    run()
