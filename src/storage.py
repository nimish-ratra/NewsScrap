import sqlite3
import os
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

def init_db(db_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS articles (
            guid TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            link TEXT NOT NULL,
            description TEXT,
            author TEXT,
            published TEXT,
            image_url TEXT,
            local_image_path TEXT,
            llm_summary TEXT,
            scraped_at TEXT NOT NULL,
            newsletter_included_in TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS newsletters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            article_count INTEGER,
            html_path TEXT,
            pdf_path TEXT
        )
    ''')
    conn.commit()
    conn.close()

def is_already_scraped(conn: sqlite3.Connection, guid: str) -> bool:
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM articles WHERE guid = ?', (guid,))
    return cursor.fetchone() is not None

def insert_article(conn: sqlite3.Connection, article: Dict) -> None:
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO articles (
            guid, title, link, description, author, published, image_url, scraped_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        article['guid'],
        article['title'],
        article['link'],
        article['description'],
        article['author'],
        article['published'],
        article.get('image_url'),
        article['scraped_at']
    ))
    conn.commit()

def update_article_summary(conn: sqlite3.Connection, guid: str, summary: str) -> None:
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE articles
        SET llm_summary = ?
        WHERE guid = ?
    ''', (summary, guid))
    conn.commit()

def update_article_image(conn: sqlite3.Connection, guid: str, local_image_path: str) -> None:
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE articles
        SET local_image_path = ?
        WHERE guid = ?
    ''', (local_image_path, guid))
    conn.commit()

def get_unsummarized_articles(conn: sqlite3.Connection) -> List[Dict]:
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM articles WHERE llm_summary IS NULL')
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def get_articles_for_newsletter(conn: sqlite3.Connection) -> List[Dict]:
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM articles WHERE newsletter_included_in IS NULL AND llm_summary IS NOT NULL')
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def insert_newsletter(conn: sqlite3.Connection, newsletter_meta: Dict) -> None:
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO newsletters (
            filename, generated_at, article_count, html_path, pdf_path
        ) VALUES (?, ?, ?, ?, ?)
    ''', (
        newsletter_meta['filename'],
        newsletter_meta['generated_at'],
        newsletter_meta['article_count'],
        newsletter_meta['html_path'],
        newsletter_meta['pdf_path']
    ))
    conn.commit()

def mark_articles_in_newsletter(conn: sqlite3.Connection, guids: List[str], newsletter_filename: str) -> None:
    cursor = conn.cursor()
    cursor.executemany('''
        UPDATE articles
        SET newsletter_included_in = ?
        WHERE guid = ?
    ''', [(newsletter_filename, guid) for guid in guids])
    conn.commit()
