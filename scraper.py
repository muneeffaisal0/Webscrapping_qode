# scraper.py
# Selenium-based Twitter/X scraper (no paid APIs)
# Install first: pip install playwright beautifulsoup4 tqdm
# Then run: playwright install chromium

import time, json, argparse, logging, random
from pathlib import Path
from bs4 import BeautifulSoup
from tqdm import tqdm
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

LOG = logging.getLogger(__name__)

def init_driver(webdriver_path=None, headless=False, use_existing_profile=True):
    opts = Options()
    
    # Don't use existing profile for Nitter (it works without login)
    # Only use profile for Twitter
    if use_existing_profile and webdriver_path:
        try:
            chrome_user_data = r"C:\Users\pc\AppData\Local\Google\Chrome\User Data"
            opts.add_argument(f"user-data-dir={chrome_user_data}")
            opts.add_argument("profile-directory=Default")
            LOG.info("Using existing Chrome profile")
        except Exception as e:
            LOG.warning(f"Could not load Chrome profile: {e}")
    
    if headless:
        opts.add_argument('--headless=new')
    
    opts.add_argument('--disable-gpu')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')  # Reduce memory usage
    opts.add_argument('--disable-blink-features=AutomationControlled')
    opts.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    
    try:
        if webdriver_path:
            driver = webdriver.Chrome(webdriver_path, options=opts)
        else:
            driver = webdriver.Chrome(options=opts)
        driver.set_page_load_timeout(60)
        return driver
    except Exception as e:
        LOG.error(f"Failed to initialize Chrome driver: {e}")
        raise


def scrape_hashtag_twitter_selenium(driver, hashtag, limit, output_path):
    """Scrape from Twitter/X using Selenium only"""
    url = f"https://twitter.com/search?q=%23{hashtag.lstrip('#')}&f=live"
    LOG.info(f"Opening Twitter URL: {url}")
    driver.get(url)
    
    # Wait for page to fully load - Twitter takes time
    time.sleep(8 + random.random()*5)
    
    # Scroll to trigger loading of tweets
    driver.execute_script("window.scrollBy(0, 500);")
    time.sleep(5)
    
    collected = []
    seen_content = set()
    scrolls = 0
    pbar = tqdm(total=limit, desc=f"Scraping Twitter {hashtag}")
    
    while len(collected) < limit and scrolls < 500:
        scrolls += 1
        
        # Scroll down slowly
        driver.execute_script("window.scrollBy(0, window.innerHeight);")
        time.sleep(4 + random.random()*3)  # Longer wait
        
        # Get page HTML
        page_html = driver.page_source
        soup = BeautifulSoup(page_html, 'html.parser')
        
        # Find all article tags (Twitter tweets)
        articles = soup.find_all('article')
        LOG.info(f"Scroll {scrolls}: Found {len(articles)} articles total")
        
        # Filter to only tweet articles
        tweet_articles = [a for a in articles if a.get('data-testid') == 'tweet']
        LOG.info(f"Scroll {scrolls}: Found {len(tweet_articles)} tweets")
        
        if len(tweet_articles) == 0 and scrolls == 1:
            LOG.warning("No tweets found on first scroll. Page might not have loaded. Waiting more...")
            time.sleep(10)
            driver.execute_script("window.scrollBy(0, 300);")
            time.sleep(5)
            continue
        
        if len(tweet_articles) == 0:
            LOG.info("No new tweets found. Might have reached end.")
            break
        
        for article in tweet_articles:
            try:
                # Extract username from href
                username = "unknown"
                username_link = article.select_one('a[href*="/"][role="link"]')
                if username_link and username_link.get('href'):
                    href = username_link['href']
                    # Extract username from /username/status or just /username
                    parts = href.strip('/').split('/')
                    username = parts[0] if parts else "unknown"
                
                # Extract tweet content - try multiple selectors
                content = ""
                # Try primary selector
                text_elem = article.select_one('[data-testid="tweetText"]')
                if text_elem:
                    content = text_elem.get_text(separator=' ', strip=True)
                else:
                    # Try alternative selector - find all text in article
                    text_spans = article.select('span')
                    if text_spans:
                        # Filter to get only meaningful text
                        content = ' '.join([s.get_text(strip=True) for s in text_spans if len(s.get_text(strip=True)) > 3])
                
                # Extract timestamp
                timestamp = None
                time_elem = article.find('time')
                if time_elem and time_elem.get('datetime'):
                    timestamp = time_elem['datetime']
                
                # Validate
                if not content or len(content) < 5:
                    continue
                
                if content in seen_content:
                    continue
                
                seen_content.add(content)
                item = {
                    'username': username,
                    'timestamp': timestamp,
                    'content': content
                }
                collected.append(item)
                pbar.update(1)
                LOG.info(f"Found tweet #{len(collected)}: @{username} - {content[:60]}")
                
                if len(collected) >= limit:
                    break
            
            except Exception as e:
                LOG.debug(f"Error parsing tweet: {e}")
                continue
        
        if scrolls % 3 == 0:
            LOG.info(f"Progress: {len(collected)}/{limit} after {scrolls} scrolls")
        
        if len(collected) >= limit:
            break
        
        # Random delay to avoid rate limiting
        time.sleep(random.uniform(3, 5))
    
    pbar.close()
    
    # Save to file
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('a', encoding='utf-8') as f:
        for item in collected:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    
    LOG.info(f"Collected {len(collected)} tweets from Twitter for {hashtag}")
    return len(collected)


def scrape_hashtag_nitter(driver, hashtag, limit, output_path):
    """Scrape from Nitter (no login required)"""
    url = f"https://nitter.net/search?f=tweets&q={hashtag.lstrip('#')}&since=&until=&min_faves="
    LOG.info(f"Opening Nitter URL: {url}")
    driver.get(url)
    time.sleep(4 + random.random()*3)

    collected = []
    seen_content = set()
    scrolls = 0
    pbar = tqdm(total=limit, desc=f"Scraping {hashtag}")
    
    while len(collected) < limit and scrolls < 500:
        scrolls += 1
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2 + random.random()*2)
        
        page_html = driver.page_source
        soup = BeautifulSoup(page_html, 'html.parser')
        timeline_items = soup.find_all('div', class_='timeline-item')
        LOG.info(f"Scroll {scrolls}: Found {len(timeline_items)} timeline items")
        
        for timeline_item in timeline_items:
            try:
                username_tag = timeline_item.select_one('a.username')
                username = username_tag.get_text(strip=True) if username_tag else "unknown"
                
                content_tag = timeline_item.select_one('div.tweet-content')
                content = content_tag.get_text(separator=' ', strip=True) if content_tag else ''
                
                timestamp_tag = timeline_item.select_one('span.tweet-date a')
                timestamp = timestamp_tag.get('title') if timestamp_tag else None
                
                if not content or len(content) < 5:
                    continue
                
                if content in seen_content:
                    continue
                
                seen_content.add(content)
                item = {'username': username, 'timestamp': timestamp, 'content': content}
                collected.append(item)
                pbar.update(1)
                LOG.info(f"Found tweet #{len(collected)}: {username} - {content[:60]}")
                
                if len(collected) >= limit:
                    break
            
            except Exception as e:
                LOG.debug(f"Error parsing timeline item: {e}")
                continue
        
        if scrolls % 5 == 0:
            LOG.info(f"Progress: {len(collected)}/{limit} after {scrolls} scrolls")
        
        if len(collected) >= limit:
            break
    
    pbar.close()
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('a', encoding='utf-8') as f:
        for item in collected:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
    LOG.info(f"Collected {len(collected)} tweets for {hashtag}")
    return len(collected)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--hashtags', type=str, default="#python")
    parser.add_argument('--target', type=int, default=50)
    parser.add_argument('--webdriver', type=str, default=None)
    parser.add_argument('--headless', action='store_true', default=False)
    parser.add_argument('--output', type=str, default='data/raw_tweets.jsonl')
    parser.add_argument('--source', type=str, default='nitter', choices=['nitter', 'twitter'])
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    
    hashtags = [h.strip() for h in args.hashtags.split(',')]
    per_hashtag = max(50, args.target // len(hashtags))
    
    # Only use profile for Twitter, not Nitter
    use_profile = (args.source == 'twitter')
    
    try:
        driver = init_driver(args.webdriver, headless=args.headless, use_existing_profile=use_profile)
        
        if args.source == 'twitter':
            LOG.info("🐦 Using Twitter/X with Chrome profile")
            for h in hashtags:
                scrape_hashtag_twitter_selenium(driver, h, per_hashtag, args.output)
        else:
            LOG.info("🔍 Using Nitter (no login needed)")
            for h in hashtags:
                scrape_hashtag_nitter(driver, h, per_hashtag, args.output)
    
    except Exception as e:
        LOG.error(f"Error: {e}")
    finally:
        try:
            driver.quit()
        except:
            pass


if __name__ == '__main__':
    main()
