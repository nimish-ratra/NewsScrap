import os
import sys
import logging
from flask import Flask, jsonify

# Add the parent directory to the path so we can import src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pipeline import run_pipeline
from dotenv import load_dotenv

# Load env variables if running locally, otherwise Vercel provides them
load_dotenv()

app = Flask(__name__)
logging.basicConfig(level=getattr(logging, os.environ.get('LOG_LEVEL', 'INFO').upper()))
logger = logging.getLogger(__name__)

@app.route('/api/cron', methods=['GET'])
def cron_handler():
    """
    This endpoint is triggered by Vercel Cron.
    It executes the DarkPulse pipeline.
    """
    logger.info("Vercel Cron triggered. Starting pipeline...")
    try:
        result = run_pipeline()
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    # For local testing of the Flask app
    app.run(port=5000, debug=True)
