import os
import logging
import sqlite3
import click
from dotenv import load_dotenv
from logging.handlers import RotatingFileHandler

from src.scheduler import start_scheduler, run_pipeline

# Setup logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        RotatingFileHandler('logs/darkpulse.log', maxBytes=5*1024*1024, backupCount=3),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

@click.group()
def cli():
    """DarkPulse - Automated Cybersecurity Newsletter Generator"""
    pass

@cli.command()
def run():
    """Run the newsletter pipeline once immediately."""
    logger.info("Executing manual pipeline run...")
    try:
        run_pipeline()
        logger.info("Manual pipeline run completed.")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")

@cli.command()
def schedule():
    """Start the scheduler (runs every N days, defined in .env)."""
    logger.info("Starting scheduler...")
    try:
        start_scheduler()
    except Exception as e:
        logger.error(f"Scheduler failed: {e}")

@cli.command()
def status():
    """Show DB stats: total articles scraped, newsletters generated, last run."""
    db_path = 'data/darkpulse.db'
    if not os.path.exists(db_path):
        click.echo("Database does not exist yet. Run the pipeline first.")
        return
        
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM articles")
        total_articles = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM newsletters")
        total_newsletters = cursor.fetchone()[0]
        
        cursor.execute("SELECT generated_at FROM newsletters ORDER BY id DESC LIMIT 1")
        last_run = cursor.fetchone()
        last_run_date = last_run[0] if last_run else "Never"
        
        conn.close()
        
        click.echo("\n--- DarkPulse Status ---")
        click.echo(f"Total Articles Scraped: {total_articles}")
        click.echo(f"Total Newsletters Generated: {total_newsletters}")
        click.echo(f"Last Run: {last_run_date}")
        click.echo("------------------------\n")
        
    except Exception as e:
        click.echo(f"Error retrieving status: {e}")

if __name__ == "__main__":
    # Adjust log level based on env
    log_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
    logging.getLogger().setLevel(getattr(logging, log_level))
    
    cli()
