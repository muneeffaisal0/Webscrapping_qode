# Real-time Market Intelligence — Qode Technical Assignment

**What this repo contains**
- A Selenium-based Twitter/X scraper (no paid APIs) that collects tweets containing Indian market hashtags.
- Data processing pipeline: cleaning, deduplication, Unicode handling, Parquet storage (local machine should install pyarrow).
- Text-to-signal conversion (TF-IDF + optional embeddings) and lightweight visualizations.
- Production-ready structure: logging, error handling, rate-limit strategies, and concurrency.

**High-level modules**
- `scraper.py` — Selenium scraper with smart rate-limiting and retries.
- `processor.py` — Cleans raw tweets, deduplicates, and normalizes.
- `storage.py` — Writes parquet files (partitioned by date) and handles schema evolution (requires pyarrow).
- `analysis.py` — Converts text to numeric signals (TF-IDF), aggregates signals, outputs sample analysis.
- `utils.py` — Helpers for logging, config, and retry/backoff.

**Important notes**
- This project intentionally avoids any paid Twitter/X API. It uses Selenium to emulate a browser and extract tweet HTML.
- This repo is meant for educational / interview use. Respect robots.txt and platform terms of service when you run scraping in production.
- The scraper targets at-least 2000 tweets in the last 24 hours (depends on availability and rate limits).

## Quick start (Linux / WSL / Mac)
1. Create virtualenv:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
`````



# 1. Scrape stock market tweets
python scraper.py --hashtags "#nifty50,#sensex,#intraday,#banknifty" --target 2000 --source nitter --output data/raw_tweets.jsonl

# 2. Process tweets
python processor.py --input data/raw_tweets.jsonl --output data/processed_tweets.jsonl

# 3. Analyze with TF-IDF signals
python analysis.py --input data/processed_tweets.jsonl --output data/analysis_signals.csv --report data/analysis_report.txt
## What I included in this submission
- Fully commented code showing production-minded practices (logging, retries, config).
- README and technical notes explaining design decisions.
- Sample dataset (small) and example outputs.

See code files for more details.
