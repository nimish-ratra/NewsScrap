import os
import base64
import logging
from datetime import datetime
from typing import Dict, Tuple
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except Exception as e:
    logger.warning(f"WeasyPrint is not available or missing system libraries: {e}")
    HTML = None
    WEASYPRINT_AVAILABLE = False

CATEGORY_MAP = {
    "cyberattacks-data-breaches": "BREACH",
    "vulnerabilities-threats": "VULN",
    "application-security": "APPSEC",
    "cloud-security": "CLOUD",
    "threat-intelligence": "INTEL",
    "endpoint-security": "ENDPOINT",
    "ics-ot-security": "ICS/OT",
    "cyber-risk": "RISK",
    "cybersecurity-operations": "OPS",
    "cybersecurity-analytics": "ANALYTICS",
}

def _get_category_from_url(url: str) -> str:
    try:
        parts = url.split('/')
        if len(parts) > 3:
            slug = parts[3]
            return CATEGORY_MAP.get(slug, "FEATURED")
    except Exception:
        pass
    return "FEATURED"

def _get_base64_image(image_path: str) -> str:
    if not image_path or not os.path.exists(image_path):
        return ""
    
    try:
        with open(image_path, "rb") as f:
            encoded_string = base64.b64encode(f.read()).decode()
            
        ext = image_path.split('.')[-1].lower()
        mime_type = "image/jpeg"
        if ext == "png":
            mime_type = "image/png"
        elif ext == "webp":
            mime_type = "image/webp"
        elif ext == "gif":
            mime_type = "image/gif"
            
        return f"data:{mime_type};base64,{encoded_string}"
    except Exception as e:
        logger.warning(f"Failed to encode image {image_path}: {e}")
        return ""

def _format_date(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str.replace('Z', '+00:00'))
        return dt.strftime("%B %d, %Y")
    except Exception:
        return iso_str

def render_newsletter(article: Dict, letter_html: str, output_dir: str, template_path: str) -> Tuple[str, str]:
    """
    Render HTML and PDF newsletters for a single featured article.
    """
    logger.info("Rendering featured newsletter...")
    
    os.makedirs(output_dir, exist_ok=True)
    
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    base_filename = f"darkpulse_featured_{date_str}"
    
    version = 1
    html_path = os.path.join(output_dir, f"{base_filename}.html")
    pdf_path = os.path.join(output_dir, f"{base_filename}.pdf")
    
    while os.path.exists(html_path) or os.path.exists(pdf_path):
        version += 1
        html_path = os.path.join(output_dir, f"{base_filename}_v{version}.html")
        pdf_path = os.path.join(output_dir, f"{base_filename}_v{version}.pdf")

    b64_image = _get_base64_image(article.get('local_image_path'))
    
    template_article = {
        'title': article['title'],
        'url': article['link'],
        'author': article['author'],
        'date': _format_date(article['published']),
        'category': _get_category_from_url(article['link']),
        'image_b64': b64_image,
        'has_image': bool(b64_image)
    }

    template_dir = os.path.dirname(template_path)
    template_file = os.path.basename(template_path)
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template(template_file)
    
    html_content = template.render(
        date=datetime.utcnow().strftime("%B %d, %Y"),
        article=template_article,
        letter_html=letter_html
    )
    
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    logger.info(f"Saved HTML newsletter to {html_path}")
    
    if WEASYPRINT_AVAILABLE:
        try:
            HTML(string=html_content, base_url=os.path.dirname(template_path)).write_pdf(pdf_path)
            logger.info(f"Saved PDF newsletter to {pdf_path}")
        except Exception as e:
            logger.error(f"Failed to generate PDF: {e}")
            pdf_path = ""
    else:
        pdf_path = ""
        
    return html_path, pdf_path
