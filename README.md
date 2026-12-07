# Reddit RSS Feed Generator

A Python application that generates RSS 2.0 feeds for Reddit subreddits using the [PRAW](https://github.com/praw-dev/praw) (Python Reddit API Wrapper) library.

## Features

- ✅ **RSS 2.0 Compliant** - Generates valid RSS 2.0 feeds that work with all RSS readers
- ✅ **Multiple Subreddits** - Support for any subreddit (r/python, r/news, etc.)
- ✅ **Time Filters** - Filter posts by: all, hour, day, week, month, year
- ✅ **Sort Posts** - Sort posts by: hot, new, top
- ✅ **Search Queries** - Support for Reddit search URLs with query parameters
- ✅ **Caching** - RSS feeds are cached for specified to reduce API calls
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

Or using `uv` (recommended):

```bash
uv sync
```

2. **Configure Environment Variables:**

Create a `.env` file in the project root with your Reddit API credentials:

```env
CLIENT_ID='your_client_id'
CLIENT_SECRET='your_client_secret'
API_USER_AGENT='your_user_agent'
HOST='0.0.0.0'
PORT='8000'
CACHE_DURATION='60'
MAX_CACHE_SIZE='512'
LOG_LEVEL='INFO'
```

To obtain your API credentials:
1. Visit [Reddit App Preferences](https://www.reddit.com/prefs/apps)
2. Create a new app or use an existing one
3. Copy the Client ID, Client Secret, and generate a refresh token
4. Set the `API_USER_AGENT` to a descriptive string (e.g., `RSS-Feed-Generator/1.0`)

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CLIENT_ID` | Reddit API Client ID | Required |
| `CLIENT_SECRET` | Reddit API Client Secret | Required |
| `API_USER_AGENT` | User agent string for API requests | Required |
| `HOST` | Server host address | `0.0.0.0` |
| `PORT` | Server port number | `8000` |
| `CACHE_DURATION` | Cache duration in minutes | `60` |
| `MAX_CACHE_SIZE` | Maximum number of items in cache | `512` |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | `INFO` |

## Docker

### Prerequisites

[Set environment variables before running docker compose.](#environment-variables)

### Build and Run

```bash
# Run in detached mode (background)
docker compose up -d

# Stop the container
docker compose down
```

## Usage

### Starting the Server

```bash
python server.py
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
http://localhost:8000/rss/<subreddit_name>/<sort>
```

Examples:
- `http://localhost:8000/rss/python`
- `http://localhost:8000/rss/worldnews`
- `http://localhost:8000/rss/python/top`
- `http://localhost:8000/rss/worldnews/new`

### Accessing Search RSS Feeds

For search results, use URLs with query parameters:

```
http://localhost:8000/rss/<subreddit_name>?q=<query>&sort=<sort>&t=<time_filter>
```

Examples:
- `http://localhost:8000/rss/FreeGameFindings?q=title%3Aepicgames%20OR%20title%3Aepic&sort=new&t=all`

URL parameters:
- `q` - Search query (required)
- `sort` - Sort order: hot, new, top (default: new)
- `t` - Time filter (all, hour, day, week, month, year, year:all, default: all)

### Time Filters

| Filter | Description |
|--------|-------------|
| `all` | All time (default) |
| `hour` | Past hour |
| `day` | Past 24 hours |
| `week` | Past week |
| `month` | Past month |
| `year` | Past year |

## Caching

RSS feeds are cached for **60 minutes (default)** to reduce API calls. This means:
- First request: API is called
- Subsequent requests (within 60 min): Cache is used
- After 60 min: Fresh feed is generated

You can adjust the cache duration `CACHE_DURATION` environment variable.
