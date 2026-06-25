import os
import logging
import sqlite3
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
from .newsletter import render_newsletter
from .publisher import publish_to_website

logger = logging.getLogger(__name__)

def run_pipeline():
    """
    Full pipeline function for the Single-Featured Newsletter pivot.
    """
    logger.info("Starting DarkPulse pipeline...")
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(project_root, 'data', 'darkpulse.db')
    images_dir = os.path.join(project_root, 'output', 'images')
    newsletters_dir = os.path.join(project_root, 'output', 'newsletters')
    template_path = os.path.join(project_root, 'templates', 'newsletter.html')
    
    max_articles = int(os.environ.get('MAX_ARTICLES', 15))
    
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    
    # 1. Fetch RSS feed
    articles = fetch_rss_feed(limit=max_articles)
    new_articles = []
    
    # 2. Filter new articles
    for article in articles:
        guid = article['guid']
        if is_already_scraped(conn, guid):
            logger.debug(f"Article already scraped, skipping: {guid}")
            continue
            
        new_articles.append(article)
        insert_article(conn, article)
    
    if not new_articles:
        logger.info("No new articles found in RSS feed. Skipping newsletter generation.")
        conn.close()
        return
        
    logger.info(f"Found {len(new_articles)} new articles. Sending to AI for selection...")
    
    # 3. Select the best article
    best_article = select_best_article(new_articles)
    
    if not best_article:
        logger.error("Failed to select an article.")
        conn.close()
        return
        
    logger.info(f"Selected Featured Article: {best_article['title']}")
    
    # 4. Download image for the selected article
    if best_article.get('image_url'):
        local_image_path = download_image(best_article['image_url'], best_article['guid'], images_dir)
        if local_image_path:
            update_article_image(conn, best_article['guid'], local_image_path)
            best_article['local_image_path'] = local_image_path
            
    # 5. Generate Newsletter Letter
    letter_html = generate_featured_newsletter(best_article)
    
    # 6. Render Newsletter
    html_path, pdf_path = render_newsletter(best_article, letter_html, newsletters_dir, template_path)
    
    # 7. Update DB
    newsletter_filename = os.path.basename(html_path)
    
    newsletter_meta = {
        'filename': newsletter_filename,
        'generated_at': datetime.utcnow().isoformat(),
        'article_count': 1,
        'html_path': html_path,
        'pdf_path': pdf_path
    }
    insert_newsletter(conn, newsletter_meta)
    
    # Mark the chosen one as featured
    mark_articles_in_newsletter(conn, [best_article['guid']], newsletter_filename)
    
    # Mark the remaining new articles as 'skipped' so they don't get processed next time
    skipped_guids = [a['guid'] for a in new_articles if a['guid'] != best_article['guid']]
    if skipped_guids:
        mark_articles_in_newsletter(conn, skipped_guids, "skipped")
    
    conn.close()
    logger.info(f"Featured newsletter generated and saved to {newsletters_dir}")
    
    # 8. Publish to Website
    publish_to_website(best_article, letter_html, html_path)

def start_scheduler():
    """
    Start the APScheduler to run the pipeline every N days.
    """
    interval_days = int(os.environ.get('SCHEDULE_INTERVAL_DAYS', 2))
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(project_root, 'data', 'darkpulse.db')
    
    jobstores = {
        'default': SQLAlchemyJobStore(url=f'sqlite:///{db_path}')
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
