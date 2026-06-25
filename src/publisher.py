import os
import logging
import requests
import json

logger = logging.getLogger(__name__)

def publish_to_website(article: dict, letter_html: str, html_path: str) -> bool:
    """
    Sends the generated newsletter data to a custom website webhook/endpoint.
    """
    webhook_url = os.environ.get("WEBHOOK_URL")
    if not webhook_url or webhook_url == "https://yourwebsite.com/api/publish":
        logger.info("WEBHOOK_URL not configured or is placeholder. Skipping website publish step.")
        return False
        
    auth_token = os.environ.get("WEBHOOK_AUTH_TOKEN", "")
    
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "DarkPulse-Publisher/1.0"
    }
    
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
        
    # Read the full HTML from disk
    full_html = ""
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            full_html = f.read()
    except Exception as e:
        logger.warning(f"Could not read HTML file for webhook: {e}")
        
    payload = {
        "title": f"DarkPulse Brief: {article['title']}",
        "article_title": article['title'],
        "original_url": article['link'],
        "published_date": article.get('published', ''),
        "letter_html": letter_html,   # The AI-generated 3-4 paragraphs
        "full_html": full_html,       # The complete rendered template
    }
    
    # Encode base64 image if exists
    local_image_path = article.get('local_image_path')
    if local_image_path and os.path.exists(local_image_path):
        import base64
        try:
            with open(local_image_path, "rb") as f:
                encoded_string = base64.b64encode(f.read()).decode()
            ext = local_image_path.split('.')[-1].lower()
            mime_type = "image/jpeg"
            if ext == "png": mime_type = "image/png"
            elif ext in ("webp", "gif"): mime_type = f"image/{ext}"
            payload["image_b64"] = f"data:{mime_type};base64,{encoded_string}"
        except Exception as e:
            logger.warning(f"Failed to encode image for webhook: {e}")
        
    try:
        logger.info(f"Publishing newsletter to website endpoint: {webhook_url}")
        response = requests.post(webhook_url, json=payload, headers=headers, timeout=30)
        
        if response.status_code in (200, 201):
            logger.info("Successfully published newsletter to website!")
            return True
        else:
            logger.error(f"Failed to publish to website. HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Network error while publishing to website: {e}")
        return False
