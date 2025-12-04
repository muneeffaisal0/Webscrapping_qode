# processor.py
# Clean, normalize, deduplicate, and save to Parquet/JSONL
import json
import logging
import argparse
from pathlib import Path
from collections import Counter
import re

LOG = logging.getLogger(__name__)

def load_tweets(input_file):
    """Load tweets from JSONL file (from scraper.py output)"""
    tweets = []
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    if line.strip():
                        tweet = json.loads(line)
                        tweets.append(tweet)
                except json.JSONDecodeError as e:
                    LOG.warning(f"Line {line_num}: Could not parse JSON - {e}")
                    continue
    except FileNotFoundError:
        LOG.error(f"File not found: {input_file}")
        return []
    
    LOG.info(f"✅ Loaded {len(tweets)} tweets from {input_file}")
    return tweets

def clean_text(text):
    """Clean tweet text"""
    if not text:
        return ''
    
    # Remove URLs
    text = re.sub(r'http\S+|www\S+|t\.me/\S+|wa\.me/\S+', '', text)
    # Remove @mentions
    text = re.sub(r'@\w+', '', text)
    # Remove hashtags
    text = re.sub(r'#\w+', '', text)
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_hashtags(text):
    """Extract hashtags from tweet"""
    if not text:
        return []
    return re.findall(r'#\w+', text)

def extract_mentions(text):
    """Extract mentions from tweet"""
    if not text:
        return []
    return re.findall(r'@\w+', text)

def process_tweets(input_file, output_file):
    """Process and clean tweets from scraper output"""
    tweets = load_tweets(input_file)
    
    if not tweets:
        LOG.error("No tweets loaded!")
        return []
    
    processed = []
    
    for i, tweet in enumerate(tweets):
        try:
            # Extract fields from scraper.py output
            username = tweet.get('username', 'unknown').strip()
            timestamp = tweet.get('timestamp')
            content = tweet.get('content', '').strip()
            
            # Skip if no content
            if not content or len(content) < 5:
                LOG.debug(f"Tweet {i+1}: Skipped (no content)")
                continue
            
            # Handle timestamp safely
            if timestamp is None or str(timestamp).lower() == 'nat':
                timestamp = None
            elif isinstance(timestamp, str):
                timestamp = timestamp.strip()
            
            # Clean the content
            cleaned_content = clean_text(content)
            
            # Extract hashtags and mentions
            hashtags = extract_hashtags(content)
            mentions = extract_mentions(content)
            
            processed_tweet = {
                'username': username,
                'timestamp': timestamp,
                'content': content,
                'cleaned_content': cleaned_content,
                'hashtags': hashtags,
                'mentions': mentions,
                'content_length': len(cleaned_content),
                'word_count': len(cleaned_content.split())
            }
            
            processed.append(processed_tweet)
            
        except Exception as e:
            LOG.warning(f"Tweet {i+1}: Error processing - {e}")
            continue
    
    # Save processed tweets
    if processed:
        try:
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
            
            # Write to file safely
            with open(output_file, 'w', encoding='utf-8', newline='') as f:
                for tweet in processed:
                    try:
                        json_line = json.dumps(tweet, ensure_ascii=False)
                        f.write(json_line + '\n')
                    except TypeError as e:
                        LOG.warning(f"Could not serialize tweet for @{tweet.get('username')}: {e}")
                        continue
            
            LOG.info(f"✅ Saved {len(processed)} processed tweets to {output_file}")
        
        except IOError as e:
            LOG.error(f"❌ Error writing to file {output_file}: {e}")
            return []
    else:
        LOG.error("No tweets were processed!")
    
    return processed

def analyze_tweets(tweets):
    """Analyze tweet statistics"""
    if not tweets:
        return {}
    
    usernames = [t['username'] for t in tweets]
    all_hashtags = []
    all_mentions = []
    words = []
    
    for t in tweets:
        words.extend(t['cleaned_content'].split())
        all_hashtags.extend(t.get('hashtags', []))
        all_mentions.extend(t.get('mentions', []))
    
    stats = {
        'metadata': {
            'total_tweets': len(tweets),
            'unique_users': len(set(usernames)),
            'total_words': len(words),
            'unique_words': len(set(words)),
            'avg_tweet_length': sum(len(t['cleaned_content']) for t in tweets) / len(tweets) if tweets else 0,
            'avg_word_count': sum(t['word_count'] for t in tweets) / len(tweets) if tweets else 0,
        },
        'top_users': dict(Counter(usernames).most_common(10)),
        'top_hashtags': dict(Counter(all_hashtags).most_common(10)),
        'top_mentions': dict(Counter(all_mentions).most_common(10)),
        'top_words': dict(Counter(words).most_common(20))
    }
    return stats

def print_stats(stats):
    """Print analysis statistics"""
    if not stats:
        print("❌ No statistics to display")
        return
    
    meta = stats.get('metadata', {})
    print("\n" + "="*70)
    print("📊 TWEET ANALYSIS STATISTICS")
    print("="*70)
    print(f"✅ Total Tweets:           {meta.get('total_tweets', 0)}")
    print(f"✅ Unique Users:           {meta.get('unique_users', 0)}")
    print(f"✅ Total Words:            {meta.get('total_words', 0)}")
    print(f"✅ Unique Words:           {meta.get('unique_words', 0)}")
    print(f"✅ Avg Tweet Length:       {meta.get('avg_tweet_length', 0):.1f} characters")
    print(f"✅ Avg Word Count:         {meta.get('avg_word_count', 0):.1f} words/tweet")
    
    print("\n👥 TOP 10 USERS:")
    print("-" * 70)
    for i, (user, count) in enumerate(stats.get('top_users', {}).items(), 1):
        print(f"  {i:2d}. @{user:<30s} {count:>5d} tweets")
    
    print("\n#️⃣  TOP 10 HASHTAGS:")
    print("-" * 70)
    for i, (tag, count) in enumerate(stats.get('top_hashtags', {}).items(), 1):
        print(f"  {i:2d}. {tag:<30s} {count:>5d} mentions")
    
    print("\n💬 TOP 20 WORDS:")
    print("-" * 70)
    words_list = list(stats.get('top_words', {}).items())
    for i in range(0, len(words_list), 2):
        if i+1 < len(words_list):
            w1, c1 = words_list[i]
            w2, c2 = words_list[i+1]
            print(f"  {w1:<25s} {c1:>5d}  |  {w2:<25s} {c2:>5d}")
        else:
            w1, c1 = words_list[i]
            print(f"  {w1:<25s} {c1:>5d}")
    
    print("\n" + "="*70 + "\n")

def main():
    parser = argparse.ArgumentParser(description='Process tweets from scraper.py')
    parser.add_argument('--input', type=str, default='data/raw_tweets.jsonl',
                        help='Input JSONL file from scraper.py')
    parser.add_argument('--output', type=str, default='data/processed_tweets.jsonl',
                        help='Output processed JSONL file')
    parser.add_argument('--stats', type=bool, default=True,
                        help='Print statistics (default: True)')
    args = parser.parse_args()
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Process tweets
    processed = process_tweets(args.input, args.output)
    
    if processed and args.stats:
        # Analyze
        stats = analyze_tweets(processed)
        print_stats(stats)

if __name__ == '__main__':
    main()
