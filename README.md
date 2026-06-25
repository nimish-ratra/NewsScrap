# DarkPulse

**Automated Cybersecurity Newsletter Generator**

DarkPulse is an automated pipeline that scrapes the latest articles from Dark Reading, generates concise summaries using Google's Gemini LLM, and renders a beautifully designed HTML and PDF newsletter on a scheduled basis.

## What It Does
- **Automated Scraping**: Periodically fetches the latest cybersecurity articles from the Dark Reading RSS feed.
- **Image Downloading**: Automatically downloads and caches article thumbnail images.
- **Smart Summarization**: Uses Google's Gemini to generate a detailed, long-form letter focusing on the single most critical story.
- **Server Publishing**: Automatically pushes a raw JSON/Markdown payload to your website via a configurable webhook endpoint.
- **PostgreSQL Deduplication**: Tracks scraped articles via Supabase (PostgreSQL) to ensure each newsletter only contains new, unseen content.

## Architecture Diagram

```
RSS Feed → Scraper → SQLite (dedup) → LLM Summarizer → Newsletter Renderer → HTML + PDF
                           ↑                                                       ↓
                      Scheduler (every 2 days) ←─────────────────────────── Output Dir
```

## Tech Stack

| Layer         | Technology                         |
|---------------|------------------------------------|
| Language      | Python 3.11+                       |
| RSS Parsing   | feedparser                         |
| HTTP Client   | requests                           |
| LLM API       | google-genai (official Python SDK) |
| Storage       | SQLite via built-in sqlite3        |
| Templating    | Jinja2                             |
| PDF Output    | WeasyPrint (HTML → PDF)            |
| Scheduler     | APScheduler (BackgroundScheduler)  |
| Config        | python-dotenv                      |
| CLI           | click (manual trigger + status)    |

## Setup & Installation

### Prerequisites
- Python 3.11+
- `pip`

### Step 1: Clone the Repository
```bash
git clone https://github.com/yourusername/darkpulse.git
cd darkpulse
```

### Step 2: Install System Dependencies for WeasyPrint
WeasyPrint requires some system libraries to render PDFs:

**Ubuntu / Debian:**
```bash
sudo apt install libpango-1.0-0 libpangoft2-1.0-0
```

**macOS:**
```bash
brew install pango
```

**Windows:**
You will need to install the [GTK3 runtime](https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer).

### Step 3: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy the example environment file and fill in your details:
```bash
cp .env.example .env
```
Open `.env` and add your `GEMINI_API_KEY`.

## Configuration

The `.env` file controls the pipeline's behavior:

- `GEMINI_API_KEY`: Your Gemini API key (required for summarization).
- `LLM_MODEL`: The Gemini model to use (default: `gemini-2.5-flash`).
- `MAX_ARTICLES`: Maximum number of articles to fetch per run from the RSS feed (default: `10`).
- `SCHEDULE_INTERVAL_DAYS`: Number of days between automated runs (default: `2`).
- `LOG_LEVEL`: Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`).
- `WEBHOOK_URL`: The custom endpoint on your website server where the newsletter payload will be POSTed.
- `WEBHOOK_AUTH_TOKEN`: Secret token used to authenticate with your website endpoint.
- `DATABASE_URL`: Your Supabase (PostgreSQL) connection string (e.g., `postgresql://postgres:password@db.supabase.co:5432/postgres`).

## Usage

DarkPulse provides a simple CLI:

**1. Run one-shot pipeline immediately:**
```bash
python main.py run
```

**2. Start the automated scheduler:**
### Deploying to Vercel
DarkPulse is now configured as a Serverless API! You can deploy it instantly to Vercel.

1. Connect your GitHub repository to Vercel.
2. In the Vercel Dashboard, go to your project's **Settings > Environment Variables** and add:
   - `GEMINI_API_KEY`
   - `DATABASE_URL` (Supabase connection string)
   - `WEBHOOK_URL` (The API endpoint on your frontend)
   - `WEBHOOK_AUTH_TOKEN`
3. Click **Deploy**.

Vercel will automatically read the `vercel.json` file, build the Python environment, and configure a **Cron Job** to trigger the `/api/cron` endpoint every 2 days.

*Warning:* The Vercel Free (Hobby) tier has a 10-second serverless timeout. If the AI summarization takes too long, the function might timeout. Upgrading to Vercel Pro (300s timeout) fixes this.
```json
{
  "title": "DarkPulse Brief: <Article Title>",
  "article_title": "<Article Title>",
  "original_url": "https://source.com/article",
  "published_date": "Wed, 24 Jun 2026...",
  "markdown_content": "## The Threat Context\n...",
  "image_b64": "data:image/jpeg;base64,..."
}
```
You can capture this endpoint on your server to automatically draft or publish a blog post!
*(This will run the pipeline immediately on startup, and then wait for the next interval.)*

**3. Check system status:**
```bash
python main.py status
```
*(Displays DB stats like total articles scraped and last run date.)*

## Output Files

All outputs are structured automatically:
- `output/newsletters/`: Contains the generated `.html` and `.pdf` newsletters.
- `output/images/`: Contains cached thumbnails downloaded from the RSS feed (SHA256 hashed filenames).
- `data/darkpulse.db`: The SQLite database tracking what has been scraped.
- `logs/darkpulse.log`: Rotating application logs.

## How Deduplication Works

DarkPulse avoids re-processing or re-summarizing old articles using a persistent SQLite database.
1. The RSS feed provides a `<guid>` for each article (which is its permanent URL).
2. Before fetching images or calling the Gemini API, DarkPulse queries the SQLite DB using this `guid` as the primary key.
3. If the article exists, it skips it entirely.
4. When a newsletter is generated, all included articles are marked with the newsletter filename (`newsletter_included_in`).
5. Only articles with `newsletter_included_in IS NULL` are pulled for the next edition.

## Newsletter Preview

The generated newsletter features a **dark, professional, cybersecurity-themed** design:
- Deep navy background (`#0d0f14`) with electric teal (`#00c4a7`) accents.
- An AI-generated 2-3 sentence editorial overview at the top.
- A responsive grid of article cards (3 columns on desktop, 1 on mobile).
- Each card includes a 16:9 thumbnail image, category tag, title, AI-generated summary, author, date, and a "Read More" link back to the original article.

## Customization

- **Article Limit**: Change `MAX_ARTICLES` in your `.env` file to fetch more or fewer articles.
- **Schedule Interval**: Modify `SCHEDULE_INTERVAL_DAYS` in your `.env` file.
- **LLM Model**: Switch models by updating `LLM_MODEL`.
- **Template Design**: Modify `templates/newsletter.html` to tweak colors, layout, and fonts. It uses Jinja2 syntax.

## Known Limitations

- **WeasyPrint Font Rendering**: Headless Linux servers might lack the necessary fonts out-of-the-box. Ensure you have standard fonts installed on your OS if PDFs render with missing characters.
- **Rate Limits**: The Gemini API calls include a 1.0-second delay to avoid rate limiting, but massive batches could still trigger 429 errors depending on your tier.

## License

MIT License
