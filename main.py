import os
import logging
import click
from dotenv import load_dotenv

from src.pipeline import run_pipeline

# Setup logging
log_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

@click.group()
def cli():
    """DarkPulse - Automated Cybersecurity Newsletter Pipeline"""
    pass

@cli.command()
def run():
    """Run the newsletter pipeline once manually"""
    logger.info("Executing manual pipeline run...")
    try:
        run_pipeline()
        logger.info("Manual pipeline run completed.")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")



if __name__ == "__main__":
    # Adjust log level based on env
    log_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
    logging.getLogger().setLevel(getattr(logging, log_level))
    
    cli()
