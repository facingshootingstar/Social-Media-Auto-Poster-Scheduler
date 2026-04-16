# 📱 Social Media Auto Poster & Scheduler

A production-ready Python automation tool that schedules and automatically publishes content to **LinkedIn**, **X/Twitter**, and **Instagram** from a **Google Sheet** or **CSV** file. Features a built-in web dashboard for monitoring, retry logic for failed posts, and a cron-based scheduler for hands-free automation.

---

## 📋 About

Managing a consistent social media presence across multiple platforms is time-consuming. This tool solves that by allowing you to prepare all your content in a simple spreadsheet, define when each post should go live, and let the scheduler handle the rest — automatically posting to the right platform at the right time with full logging and retry capabilities.

---

## ✨ Features

- 🚀 **Multi-Platform Posting** — Publish to X/Twitter, LinkedIn, and Instagram from a single source
- 📊 **Google Sheets Integration** — Pull scheduled post content directly from a Google Spreadsheet via service account
- 📄 **CSV Support** — Use local CSV files as your content source for offline workflows
- ⏰ **Cron-Based Scheduler** — APScheduler-powered daemon that polls for due posts on a configurable interval
- 🔄 **Automatic Retry** — Configurable retry logic (attempts + delay) for failed API calls
- 🖼️ **Media Support** — Upload images with posts; auto-download from URLs; per-platform image resizing
- 🌐 **Web Dashboard** — Flask-based monitoring UI with stats, platform status, post history, and schedule view
- 📜 **Post History Tracking** — JSON-persisted log of every post attempt with success/failure status
- 🧵 **Twitter Thread Support** — Post multi-tweet threads as reply chains
- 🎞️ **Instagram Reels & Carousels** — Support for photo posts, video reels, and multi-image carousels
- 🔐 **Session Persistence** — Instagram session reuse to minimize login frequency and reduce detection risk
- 📝 **Rotating Logs** — Production-grade logging with file rotation (5MB, 3 backups)

---

## 🛠️ Tech Stack

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.11+ | Core runtime |
| Tweepy | 4.14.0 | X/Twitter API v2 integration |
| Requests | 2.32.3 | LinkedIn REST API communication |
| Instagrapi | 2.1.3 | Instagram posting (photos, reels, carousels) |
| gspread | 6.1.4 | Google Sheets API integration |
| APScheduler | 3.10.4 | Background job scheduling |
| Flask | 3.1.0 | Web dashboard server |
| Pandas | 2.2.3 | CSV parsing and data processing |
| Pillow | 11.1.0 | Image resizing and format conversion |
| Rich | 13.9.4 | Beautiful CLI output and tables |
| python-dotenv | 1.1.0 | Environment variable management |
| Pytest | 8.3.4 | Unit testing framework |

---

## 📁 Project Structure

```
Social-Media-Auto-Poster-Scheduler/
├── main.py                          # CLI entry point
├── requirements.txt                 # Python dependencies
├── setup.py                         # Package setup
├── .env.example                     # Environment variable template
├── .gitignore
├── LICENSE
├── README.md
│
├── app/
│   ├── __init__.py
│   ├── config.py                    # Settings & credentials management
│   ├── poster.py                    # Multi-platform post orchestrator
│   ├── scheduler.py                 # APScheduler-based automation daemon
│   │
│   ├── platforms/                   # Platform-specific API integrations
│   │   ├── __init__.py
│   │   ├── base.py                  # Abstract poster interface
│   │   ├── twitter_poster.py        # X/Twitter (Tweepy v2 + v1.1 media)
│   │   ├── linkedin_poster.py       # LinkedIn (REST API v2, OAuth 2.0)
│   │   └── instagram_poster.py      # Instagram (instagrapi)
│   │
│   ├── sources/                     # Content source readers
│   │   ├── __init__.py
│   │   ├── csv_reader.py            # CSV file reader & updater
│   │   └── google_sheets.py         # Google Sheets reader (gspread)
│   │
│   ├── models/                      # Data models
│   │   ├── __init__.py
│   │   └── post.py                  # Post model & history tracker
│   │
│   ├── utils/                       # Shared utilities
│   │   ├── __init__.py
│   │   ├── logger.py                # Rotating file + console logger
│   │   └── image_handler.py         # Download, resize, validate images
│   │
│   └── dashboard/                   # Flask web dashboard
│       ├── __init__.py              # App factory
│       ├── routes.py                # Page views & REST API endpoints
│       ├── templates/
│       │   ├── base.html            # Layout with sidebar navigation
│       │   ├── index.html           # Dashboard overview
│       │   ├── history.html         # Post history with pagination
│       │   └── schedule.html        # Scheduled posts view
│       └── static/
│           ├── css/style.css        # Dark theme with glassmorphism
│           └── js/main.js           # Auto-refresh, counters, sorting
│
├── data/
│   ├── sample_posts.csv             # Example CSV with sample posts
│   ├── post_history.json            # Auto-generated post log
│   └── media/                       # Downloaded/processed images
│
├── credentials/                     # API keys & service accounts
│   └── .gitkeep
│
├── logs/                            # Rotating application logs
│   └── .gitkeep
│
└── tests/
    ├── __init__.py
    ├── test_models.py               # Post & history model tests
    ├── test_csv_reader.py           # CSV source reader tests
    ├── test_platforms.py            # Platform poster tests (mocked)
    └── test_dashboard.py            # Flask dashboard route tests
```

---

## ⚙️ Installation

### 1. Clone the Repository

```bash
git clone https://github.com/facingshootingstar/Social-Media-Auto-Poster-Scheduler.git
cd Social-Media-Auto-Poster-Scheduler
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your API credentials:

```env
# X/Twitter — https://developer.twitter.com/en/portal
TWITTER_API_KEY=your_key
TWITTER_API_SECRET=your_secret
TWITTER_ACCESS_TOKEN=your_token
TWITTER_ACCESS_TOKEN_SECRET=your_token_secret

# LinkedIn — https://www.linkedin.com/developers/
LINKEDIN_ACCESS_TOKEN=your_token
LINKEDIN_PERSON_URN=your_urn

# Instagram
INSTAGRAM_USERNAME=your_username
INSTAGRAM_PASSWORD=your_password

# Google Sheets (optional)
GOOGLE_SHEET_ID=your_sheet_id
```

### 5. Set Up Google Sheets (Optional)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a service account and download the JSON key
3. Place it at `credentials/google_service_account.json`
4. Share your Google Sheet with the service account email

---

## 🚀 How to Use

### Prepare Your Content

Create a CSV or Google Sheet with these columns:

| id | content | platforms | scheduled_time | image_path | hashtags | status | link |
|---|---|---|---|---|---|---|---|
| 1 | My first post! | twitter | 2026-04-16 09:00:00 | | #Hello | pending | |
| 2 | Check this out | twitter,linkedin | 2026-04-16 12:00:00 | data/media/pic.jpg | #Tech | pending | https://example.com |

### CLI Commands

```bash
# Post immediately from a CSV file
python main.py post-now --source data/sample_posts.csv --platforms twitter,linkedin

# View scheduled posts
python main.py schedule --source data/sample_posts.csv

# Start the automated scheduler daemon
python main.py run

# View post history
python main.py history --limit 20

# Launch the web dashboard
python main.py dashboard --port 5000
```

### Start the Scheduler Daemon

```bash
python main.py run
```

The scheduler will:
1. Check all CSV files in `data/` and connected Google Sheets
2. Find posts with `status: pending` or `status: scheduled` that are due
3. Publish them to the specified platforms
4. Update the status to `posted`
5. Repeat on the configured interval (default: every 5 minutes)

### Web Dashboard

```bash
python main.py dashboard
```

Open `http://127.0.0.1:5000` to view:
- 📊 Real-time posting statistics
- 🔗 Platform connection status
- 📜 Full post history with search
- 📅 Upcoming scheduled posts

---

## 🧪 Running Tests

```bash
pytest tests/ -v --tb=short
```

With coverage report:

```bash
pytest tests/ -v --cov=app --cov-report=term-missing
```

---

## 📸 Screenshots

> *Dashboard Overview*

![Dashboard](screenshots/dashboard.png)

> *Schedule View*

![Schedule](screenshots/schedule.png)

> *Post History*

![History](screenshots/history.png)

> *CLI Output*

![CLI](screenshots/cli.png)

---

## 🗓️ CSV / Google Sheet Format

| Column | Required | Description |
|---|---|---|
| `id` | No | Unique post identifier (auto-generated if missing) |
| `content` | **Yes** | The post text content |
| `platforms` | **Yes** | Comma-separated: `twitter`, `linkedin`, `instagram` |
| `scheduled_time` | No | When to post (`YYYY-MM-DD HH:MM:SS`). Empty = immediate |
| `image_path` | No | Local path to an image file |
| `image_url` | No | URL to download an image from |
| `hashtags` | No | Hashtags appended to the post |
| `status` | No | `pending` (default), `scheduled`, `posted`, `failed` |
| `link` | No | URL to include in the post |

---

## 🔧 Configuration

All settings are managed via environment variables (`.env` file):

| Variable | Default | Description |
|---|---|---|
| `SCHEDULER_INTERVAL_MINUTES` | `5` | How often to check for due posts |
| `SCHEDULER_RETRY_ATTEMPTS` | `3` | Number of retries on failure |
| `SCHEDULER_RETRY_DELAY_SECONDS` | `60` | Delay between retries |
| `SCHEDULER_TIMEZONE` | `UTC` | Timezone for scheduling |

---

## ⚠️ Ethical Usage

This tool is intended for **automating your own social media accounts**. Please:

- Only post to accounts you own or have explicit authorization to manage
- Respect each platform's Terms of Service and API rate limits
- Do not use this tool for spam, impersonation, or any malicious activity
- Use Instagram automation responsibly — excessive automation may trigger account restrictions

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
