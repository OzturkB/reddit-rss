# Reddit RSS Feed Generator

A Python application that generates RSS 2.0 feeds for Reddit subreddits using the [PRAW](https://github.com/prawlib/praw) (Python Reddit API Wrapper) library.

## Features

- ✅ **RSS 2.0 Compliant** - Generates valid RSS 2.0 feeds that work with all RSS readers
- ✅ **Multiple Subreddits** - Support for any subreddit (r/python, r/news, etc.)
- ✅ **Time Filters** - Filter posts by: hot, new, top (all, hour, day, week, month, year)
- ✅ **Rate Limiting** - Built-in rate limiting to respect Reddit's API limits (60 requests/minute)
- ✅ **Caching** - RSS feeds are cached for 5 minutes to reduce API calls
- ✅ **Threading** - Handles multiple concurrent requests efficiently

## Installation

### Prerequisites

- Python 3.12 or higher
- A Reddit account with API credentials

### Setup

1. **Install dependencies:**

```bash
pip install feedgen dotenv praw
```

Or using uv (recommended):

```bash
uv sync
```

2. **Configure API credentials:**

The `.env` file is already configured. Make sure your Reddit app has:
- **Client ID**
- **Client Secret**
- **Refresh Token**
- **User Agent**

You can find these in your [Reddit App](https://www.reddit.com/prefs/apps).

## Usage

### Starting the Server

```bash
python server.py
```

Or with a custom port:

```bash
python server.py 8080
```

Or with uv:

```bash
uv run server.py
```

The server will start on `http://localhost:8000` (or your chosen port).

### Accessing RSS Feeds

Once the server is running, RSS feeds are available at:

```
http://localhost:8000/rss/<subreddit_name>
```

Examples:
- `http://localhost:8000/rss/python`
- `http://localhost:8000/rss/worldnews`
- `http://localhost:8000/rss/learnpython`

### Programmatic Usage

```python
from rss_generator import RedditRSSGenerator

# Initialize generator
generator = RedditRSSGenerator(
    subreddit_name="python",
    client_id="your_client_id",
    client_secret="your_client_secret",
    user_agent="your_user_agent"
)

# Generate RSS feed
rss_content = generator.generate_rss(limit=25, time_filter='day')

# Save to file
generator.generate_rss_file("python_rss.xml", limit=25, time_filter='week')
```

### Time Filters

| Filter | Description |
|--------|-------------|
| `all` | All time |
| `hour` | Past hour |
| `day` | Past 24 hours (default) |
| `week` | Past week |
| `month` | Past month |
| `year` | Past year |

## Environment Variables

Edit the `.env` file (already configured):

```env
CLIENT_ID='your_client_id'
CLIENT_SECRET='your_client_secret'
REFRESH_TOKEN='your_refresh_token'
API_USER_AGENT='your_user_agent'
```

## Rate Limiting

Reddit's API has strict rate limits:
- **60 requests per minute**
- **300 requests per hour**

The server includes built-in rate limiting to avoid hitting these limits. If you exceed the limit, requests will be delayed automatically.

## Caching

RSS feeds are cached for **5 minutes (300 seconds)** to reduce API calls. This means:
- First request: API is called
- Subsequent requests (within 5 min): Cache is used
- After 5 min: Fresh feed is generated

You can adjust the cache duration in `server.py`:

```python
cache_duration = 600  # 10 minutes
```