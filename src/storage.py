import os
import logging
import psycopg2
from psycopg2.extras import DictCursor
from datetime import datetime
from typing import List, Dict

logger = logging.getLogger(__name__)

def get_connection():
    db_url = os.environ.get("DATABASE_URL")
    if not db_url or "db.supabase.co" in db_url and "password" in db_url:
        logger.warning("DATABASE_URL not configured properly.")
        return None
    try:
        conn = psycopg2.connect(db_url)
        return conn
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        return None

def init_db():
    conn = get_connection()
    if not conn:
        return
        
    try:
        cursor = conn.cursor()
        
        # Create articles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS articles (
                guid VARCHAR PRIMARY KEY,
                title VARCHAR NOT NULL,
                link VARCHAR NOT NULL,
                author VARCHAR,
                published VARCHAR,
                description TEXT,
                image_url VARCHAR,
                local_image_path VARCHAR,
                llm_summary TEXT,
                newsletter_included_in VARCHAR,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create newsletters table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS newsletters (
                filename VARCHAR PRIMARY KEY,
                generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                article_count INTEGER,
                html_path VARCHAR,
                pdf_path VARCHAR
            )
        ''')
        
        conn.commit()
    except Exception as e:
        logger.error(f"Error initializing DB: {e}")
    finally:
        conn.close()

def is_already_scraped(guid: str) -> bool:
    conn = get_connection()
    if not conn:
        return False
        
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM articles WHERE guid = %s", (guid,))
        result = cursor.fetchone()
        return bool(result)
    except Exception as e:
        logger.error(f"Error checking if scraped: {e}")
        return False
    finally:
        conn.close()

def insert_article(article_data: Dict) -> None:
    conn = get_connection()
    if not conn:
        return
        
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO articles (guid, title, link, author, published, description, image_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (guid) DO NOTHING
        ''', (
            article_data.get('guid', ''),
            article_data.get('title', ''),
            article_data.get('link', ''),
            article_data.get('author', ''),
            article_data.get('published', ''),
            article_data.get('description', ''),
            article_data.get('image_url', '')
        ))
        conn.commit()
    except Exception as e:
        logger.error(f"Error inserting article: {e}")
    finally:
        conn.close()

def update_article_image(guid: str, local_image_path: str) -> None:
    conn = get_connection()
    if not conn:
        return
        
    try:
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE articles SET local_image_path = %s WHERE guid = %s
        ''', (local_image_path, guid))
        conn.commit()
    except Exception as e:
        logger.error(f"Error updating image: {e}")
    finally:
        conn.close()

def get_articles_for_newsletter(limit: int = 15) -> List[Dict]:
    conn = get_connection()
    if not conn:
        return []
        
    try:
        cursor = conn.cursor(cursor_factory=DictCursor)
        cursor.execute('''
            SELECT * FROM articles 
            WHERE newsletter_included_in IS NULL 
            ORDER BY scraped_at DESC 
            LIMIT %s
        ''', (limit,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"Error fetching articles: {e}")
        return []
    finally:
        conn.close()

def mark_articles_in_newsletter(guids: List[str], newsletter_filename: str) -> None:
    conn = get_connection()
    if not conn or not guids:
        return
        
    try:
        cursor = conn.cursor()
        format_strings = ','.join(['%s'] * len(guids))
        cursor.execute(f'''
            UPDATE articles 
            SET newsletter_included_in = %s 
            WHERE guid IN ({format_strings})
        ''', [newsletter_filename] + guids)
        conn.commit()
    except Exception as e:
        logger.error(f"Error marking articles: {e}")
    finally:
        conn.close()

def insert_newsletter(newsletter_data: Dict) -> None:
    conn = get_connection()
    if not conn:
        return
        
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO newsletters (filename, generated_at, article_count, html_path, pdf_path)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (filename) DO NOTHING
        ''', (
            newsletter_data.get('filename', ''),
            newsletter_data.get('generated_at', datetime.utcnow()),
            newsletter_data.get('article_count', 0),
            newsletter_data.get('html_path', ''),
            newsletter_data.get('pdf_path', '')
        ))
        conn.commit()
    except Exception as e:
        logger.error(f"Error inserting newsletter: {e}")
    finally:
        conn.close()
