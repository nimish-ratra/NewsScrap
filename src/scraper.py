import feedparser
import requests
import hashlib
import os
import logging
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

def fetch_rss_feed(limit: int = 15) -> List[Dict]:
    """
    Parse the Dark Reading RSS feed using feedparser.
    Return up to `limit` entries.
    """
    url = "https://www.darkreading.com/rss.xml"
    logger.info(f"Fetching RSS feed from {url}")
    
    try:
        feed = feedparser.parse(url, agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        logger.info(f"Debug: feed entries count = {len(feed.entries)}, limit = {limit}")
        articles = []
        
        for entry in feed.entries[:limit]:
            # Extract image
            image_url = None
            if hasattr(entry, 'media_thumbnail') and len(entry.media_thumbnail) > 0:
                image_url = entry.media_thumbnail[0].get('url')
            elif hasattr(entry, 'media_content') and len(entry.media_content) > 0:
                image_url = entry.media_content[0].get('url')
            
            # Author field might be dc_creator or author
            author = entry.get('dc_creator', entry.get('author', 'Dark Reading'))
            
            article = {
                'guid': entry.get('guid', entry.get('link')),
                'title': entry.get('title', ''),
                'link': entry.get('link', ''),
                'description': entry.get('description', ''),
                'author': author,
                'published': entry.get('published', datetime.utcnow().isoformat()),
                'image_url': image_url,
                'scraped_at': datetime.utcnow().isoformat()
            }
            articles.append(article)
            
        logger.info(f"Fetched {len(articles)} articles from RSS feed.")
        return articles
        
    except Exception as e:
        logger.error(f"Failed to fetch RSS feed: {e}")
        return []

def download_image(image_url: str, article_guid: str, output_dir: str) -> Optional[str]:
    """
    Download the article's thumbnail image to output/images/.
    Filename: sha256(guid)[:12] + extension.
    """
    if not image_url:
        return None
        
    try:
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename: sha256(guid)[:12] + extension
        guid_hash = hashlib.sha256(article_guid.encode('utf-8')).hexdigest()[:12]
        
        # Try to infer extension, default to .jpg
        ext = '.jpg'
        if '.' in image_url.split('/')[-1]:
            inferred_ext = '.' + image_url.split('/')[-1].split('.')[-1].split('?')[0].lower()
            if inferred_ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']:
                ext = inferred_ext
                
        filename = f"{guid_hash}{ext}"
        filepath = os.path.join(output_dir, filename)
        
        # Don't re-download if it already exists
        if os.path.exists(filepath):
            logger.debug(f"Image already exists: {filepath}")
            return filepath
            
        logger.info(f"Downloading image from {image_url}")
        response = requests.get(image_url, stream=True, timeout=10)
        response.raise_for_status()
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    
        return filepath
        
    except requests.exceptions.RequestException as e:
        logger.warning(f"Failed to download image {image_url}: {e}")
        return None
    except Exception as e:
        logger.warning(f"Error saving image {image_url}: {e}")
        return None
