# Technical Notes and Design Decisions

## Data Collection
- Chosen approach: Selenium-based browser scraping to avoid paid Twitter API.
- Search queries target live/most-recent tweets and include "since:YYYY-MM-DD" to focus on last 24 hours.
- Rate limiting: randomized sleep, periodic longer backoffs, and optional proxy rotation.
- Anti-bot mitigation: realistic user-agent, headless optional, and staggered activity.

## Storage
- Parquet (Snappy) recommended for compact, columnar storage and fast analytics (install pyarrow locally).
- Partition by date to enable easy incremental processing and efficient reads.
- Deduplication done by (username, content) and storing raw_html for later re-parsing if needed.

## Processing & Analysis
- TF-IDF chosen for simplicity, memory-efficiency, and interpretability.
- For higher quality signals, swap-in sentence-transformers embeddings (heavy but better).
- Composite signal constructed as mean TF-IDF per document; more sophisticated aggregation (sentiment + topic weights) is recommended.

## Performance & Scaling
- Scraper supports per-hashtag parallelism (processes or threads) with careful coordination to avoid IP blocks.
- For 10x scale: use distributed workers (Kubernetes), message queue (Kafka/RabbitMQ), and cloud object storage (S3).

## Caveats
- Scraping terms of service: always validate legal/ethical constraints before running.
- Twitter/X HTML structure is unstable; parser must be maintained and tested regularly.

