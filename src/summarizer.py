import os
import logging
import json
from typing import List, Dict, Optional
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

def get_gemini_client() -> Optional[genai.Client]:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        logger.warning("GEMINI_API_KEY not found or is placeholder in environment variables.")
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception as e:
        logger.error(f"Failed to initialize Gemini client: {e}")
        return None

def select_best_article(articles: List[Dict]) -> Optional[Dict]:
    """
    Passes the list of articles to Gemini and asks it to select the most important
    cybersecurity story.
    """
    if not articles:
        return None
        
    client = get_gemini_client()
    if not client:
        logger.warning("No Gemini client available, falling back to the first article.")
        return articles[0]

    model = os.environ.get("LLM_MODEL", "gemini-2.5-flash")
    
    # Prepare prompt
    prompt_lines = ["Here are the latest cybersecurity articles. Respond ONLY with the exact 'guid' of the most critical, interesting, or impactful story:\n"]
    for i, a in enumerate(articles):
        prompt_lines.append(f"Guid: {a['guid']}")
        prompt_lines.append(f"Title: {a['title']}")
        prompt_lines.append(f"Description: {a['description']}\n")
        
    prompt = "\n".join(prompt_lines)
    
    system_prompt = "You are a senior cybersecurity editor. Choose the most important story for your weekly brief. Return ONLY the string matching the guid of the chosen article, nothing else."
    
    try:
        logger.info(f"Asking Gemini to select the best article out of {len(articles)} options...")
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                max_output_tokens=50,
                temperature=0.2
            )
        )
        
        selected_guid = response.text.strip()
        logger.info(f"Gemini selected guid: {selected_guid}")
        
        # Find the matching article
        for article in articles:
            if article['guid'] == selected_guid:
                return article
                
        # Fallback if AI hallucinates a guid
        logger.warning("Gemini returned a guid that doesn't match our list. Falling back to the first article.")
        return articles[0]
        
    except Exception as e:
        logger.error(f"Gemini API error during selection: {e}")
        return articles[0]

def generate_featured_newsletter(article: Dict) -> str:
    """
    Generates a 3-4 paragraph detailed, engaging newsletter letter based entirely on the chosen article.
    """
    client = get_gemini_client()
    if not client:
        return f"This week, we are highlighting an important story: {article['title']}. {article['description']} Read the full story below."

    model = os.environ.get("LLM_MODEL", "gemini-2.5-flash")
    
    prompt = f"Write a comprehensive newsletter update based on this article.\n\nTitle: {article['title']}\nDescription: {article['description']}\nLink: {article['link']}"
    
    system_prompt = (
        "You are 'DarkPulse', a premium cybersecurity intelligence brief. Write a detailed, long-form "
        "newsletter letter (approximately 400-500 words) focusing entirely on the provided story. "
        "Because the provided description is brief, you MUST use your broad cybersecurity knowledge to expand on it. "
        "Structure your response with clear HTML paragraphs and use <h3> tags for the following sections: "
        "<h3>The Threat Context</h3>, <h3>Potential Implications</h3>, and <h3>Actionable Mitigation Steps</h3>. "
        "Format it using pure HTML tags (e.g., <p>, <strong>, <ul>) so it can be injected directly into a web template. "
        "Do NOT wrap it in a markdown code block (like ```html). "
        "Make the tone urgent, professional, and highly analytical. Under no circumstances should the output be less than 3 full paragraphs."
    )
    
    try:
        logger.info(f"Generating featured newsletter letter for: {article['title']}")
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                max_output_tokens=1000,
                temperature=0.7
            )
        )
        
        # Clean up possible markdown wrappers
        text = response.text.strip()
        if text.startswith("```html"):
            text = text[7:]
        if text.endswith("```"):
            text = text[:-3]
            
        return text.strip()
        
    except Exception as e:
        logger.error(f"Error generating featured letter: {e}")
        return f"<p>This week, we are highlighting an important story: <strong>{article['title']}</strong>.</p><p>{article['description']}</p>"
