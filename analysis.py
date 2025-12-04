# analysis.py
# Convert text to TF-IDF signals and aggregate into a composite signal
import argparse, logging, json
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
from collections import Counter

LOG = logging.getLogger(__name__)

def load_jsonl(filepath):
    """Load tweets from JSONL file"""
    rows = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    if line.strip():
                        rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    LOG.warning(f"Line {line_num}: Could not parse JSON - {e}")
                    continue
    except FileNotFoundError:
        LOG.error(f"File not found: {filepath}")
        return pd.DataFrame([])
    
    if rows:
        df = pd.DataFrame(rows)
        LOG.info(f"✅ Loaded {len(df)} tweets")
        return df
    return pd.DataFrame([])

def build_tfidf(df, text_col='cleaned_content', max_features=2000):
    """Build TF-IDF vectorizer for tweet content"""
    LOG.info("📊 Building TF-IDF model...")
    vect = TfidfVectorizer(
        max_features=max_features,
        stop_words='english',
        min_df=1,
        max_df=0.95,
        ngram_range=(1, 2)  # Include bigrams
    )
    X = vect.fit_transform(df[text_col].fillna(''))
    LOG.info(f"✅ TF-IDF built with {X.shape[1]} features")
    return vect, X

def aggregate_signal(X):
    """Aggregate TF-IDF scores into composite signal"""
    signals = np.asarray(X.mean(axis=0)).ravel()
    return signals

def get_top_terms(vect, signals, top_n=20):
    """Get top TF-IDF terms"""
    feature_names = vect.get_feature_names_out()
    top_indices = signals.argsort()[-top_n:][::-1]
    top_terms = [(feature_names[i], signals[i]) for i in top_indices]
    return top_terms

def analyze_stock_mentions(df):
    """Analyze stock market mentions"""
    stock_symbols = {
        'NIFTY': r'nifty|#nifty',
        'SENSEX': r'sensex|#sensex',
        'BANKNIFTY': r'banknifty|bank\s*nifty|#banknifty',
        'BUY': r'\bbuy\b|long|bullish',
        'SELL': r'\bsell\b|short|bearish',
        'INTRADAY': r'intraday|#intraday|day\s*trade'
    }
    
    mentions = {}
    for symbol, pattern in stock_symbols.items():
        count = df['content'].str.contains(pattern, case=False, regex=True).sum()
        mentions[symbol] = count
    
    return mentions

def generate_report(df, vect, signals, top_terms, stock_mentions):
    """Generate comprehensive analysis report"""
    report = f"""
╔════════════════════════════════════════════════════════════════════════╗
║               TWEET ANALYSIS & TF-IDF SIGNAL REPORT                    ║
╚════════════════════════════════════════════════════════════════════════╝

📊 DATASET STATISTICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Total Tweets:              {len(df):>10d}
  Unique Users:              {df['username'].nunique():>10d}
  Date Range:                {df['timestamp'].min() if 'timestamp' in df else 'N/A'} to {df['timestamp'].max() if 'timestamp' in df else 'N/A'}

📈 STOCK MARKET SENTIMENT ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    for symbol, count in sorted(stock_mentions.items(), key=lambda x: x[1], reverse=True):
        report += f"  {symbol:<20s} {count:>6d} mentions\n"
    
    report += f"""
🎯 TOP TF-IDF TERMS (Importance Score)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    for i, (term, score) in enumerate(top_terms, 1):
        report += f"  {i:2d}. {term:<35s} {score:.4f}\n"
    
    report += f"""
👥 TOP USERS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    top_users = df['username'].value_counts().head(10)
    for i, (user, count) in enumerate(top_users.items(), 1):
        report += f"  {i:2d}. @{user:<35s} {count:>6d} tweets\n"
    
    report += f"""
#️⃣  TOP HASHTAGS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    all_hashtags = []
    for hashtags in df['hashtags']:
        if isinstance(hashtags, list):
            all_hashtags.extend(hashtags)
    
    top_hashtags = Counter(all_hashtags).most_common(10)
    for i, (tag, count) in enumerate(top_hashtags, 1):
        report += f"  {i:2d}. {tag:<35s} {count:>6d} mentions\n"
    
    report += "\n" + "═"*76 + "\n\n"
    return report

def main():
    parser = argparse.ArgumentParser(description='Analyze tweets with TF-IDF signals')
    parser.add_argument('--input', type=str, default='data/processed_tweets.jsonl',
                        help='Input processed JSONL file')
    parser.add_argument('--output', type=str, default='data/analysis_signals.csv',
                        help='Output CSV with TF-IDF signals')
    parser.add_argument('--report', type=str, default='data/analysis_report.txt',
                        help='Output text report')
    args = parser.parse_args()
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Load tweets
    df = load_jsonl(args.input)
    
    if df.empty:
        LOG.error("❌ No tweets loaded!")
        return
    
    # Build TF-IDF model
    vect, X = build_tfidf(df, text_col='cleaned_content')
    
    # Get signals
    signals = aggregate_signal(X)
    top_terms = get_top_terms(vect, signals, top_n=20)
    
    # Analyze stock mentions
    stock_mentions = analyze_stock_mentions(df)
    
    # Add signal column
    df['tfidf_signal'] = X.mean(axis=1)
    
    # Save to CSV
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    LOG.info(f"✅ Saved analysis to {args.output}")
    
    # Generate and save report
    report = generate_report(df, vect, signals, top_terms, stock_mentions)
    with open(args.report, 'w', encoding='utf-8') as f:
        f.write(report)
    print(report)
    LOG.info(f"✅ Saved report to {args.report}")

if __name__ == '__main__':
    main()
