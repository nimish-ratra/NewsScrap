import os
import logging
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

from .scraper import fetch_rss_feed, download_image
from .storage import (
    init_db, is_already_scraped, insert_article, update_article_image,
    get_articles_for_newsletter, insert_newsletter,
    mark_articles_in_newsletter
)
from .summarizer import select_best_article, generate_featured_newsletter
from .publisher import publish_to_website

logger = logging.getLogger(__name__)

def run_pipeline():
    """
    Full pipeline function for the Single-Featured Newsletter pivot.
    """
    logger.info("Starting DarkPulse pipeline...")
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    images_dir = os.path.join(project_root, 'output', 'images')
    
    max_articles = int(os.environ.get('MAX_ARTICLES', 10))
    
    init_db()
    
    # 1. Fetch RSS feed
    articles = fetch_rss_feed(limit=max_articles)
    new_articles = []
    
    # 2. Filter new articles
    for article in articles:
        guid = article['guid']
        if is_already_scraped(guid):
            logger.debug(f"Article already scraped, skipping: {guid}")
            continue
            
        new_articles.append(article)
        insert_article(article)
    
    if not new_articles:
        logger.info("No new articles found in RSS feed. Skipping newsletter generation.")
        return
        
    logger.info(f"Found {len(new_articles)} new articles. Sending to AI for selection...")
    
    # 3. Select the best article
    best_article = select_best_article(new_articles)
    
    if not best_article:
        logger.error("Failed to select an article.")
        return
        
    logger.info(f"Selected Featured Article: {best_article['title']}")
    
    # 4. Download image for the selected article
    if best_article.get('image_url'):
        local_image_path = download_image(best_article['image_url'], best_article['guid'], images_dir)
        if local_image_path:
            update_article_image(best_article['guid'], local_image_path)
            best_article['local_image_path'] = local_image_path
            
    # 5. Generate Newsletter Markdown
    markdown_content = generate_featured_newsletter(best_article)
    
    # 6. Publish to Website
    publish_to_website(best_article, markdown_content)
    
    # 7. Update DB
    newsletter_filename = f"markdown_export_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    newsletter_meta = {
        'filename': newsletter_filename,
        'generated_at': datetime.utcnow().isoformat(),
        'article_count': 1,
        'html_path': 'none',
        'pdf_path': 'none'
    }
    insert_newsletter(newsletter_meta)
    
    # Mark the chosen one as featured
    mark_articles_in_newsletter([best_article['guid']], newsletter_filename)
    
    # Mark the remaining new articles as 'skipped' so they don't get processed next time
    skipped_guids = [a['guid'] for a in new_articles if a['guid'] != best_article['guid']]
    if skipped_guids:
        mark_articles_in_newsletter(skipped_guids, "skipped")
    
    logger.info("Featured markdown published successfully.")

def start_scheduler():
    """
    Start the APScheduler to run the pipeline every N days.
    """
    interval_days = int(os.environ.get('SCHEDULE_INTERVAL_DAYS', 2))
    db_url = os.environ.get("DATABASE_URL")
    
    if not db_url or "db.supabase.co" in db_url and "password" in db_url:
        logger.warning("DATABASE_URL not configured properly. Cannot start scheduler.")
        return
        
    # Convert postgresql:// to postgresql+psycopg2:// for SQLAlchemy
    sqlalchemy_url = db_url.replace("postgresql://", "postgresql+psycopg2://")
    
    jobstores = {
        'default': SQLAlchemyJobStore(url=sqlalchemy_url)
    }
    
    scheduler = BlockingScheduler(jobstores=jobstores)
    
    logger.info("Running initial pipeline before starting scheduler...")
    run_pipeline()
    
    scheduler.add_job(
        run_pipeline,
        'interval',
        days=interval_days,
        id='darkpulse_pipeline',
        replace_existing=True
    )
    
    logger.info(f"Scheduler started. Pipeline will run every {interval_days} days.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
