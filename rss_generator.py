"""
RSS Feed Generator for Reddit using PRAW API
Generates RSS 2.0 feeds for Reddit subreddits
"""

from datetime import datetime, timezone
from typing import List
from urllib.parse import quote_plus, urlencode

import feedgen.feed
import praw

class RedditRSSGenerator:
    """
    Generate RSS 2.0 feeds for Reddit subreddits using PRAW API
    """
    REDDIT_HOSTNAME = "https://reddit.com"
    
    def __init__(self, subreddit_name: str, client_id: str, client_secret: str, user_agent: str) -> None:
        """
        Initialize the RSS generator with subreddit and API credentials
        
        Args:
            subreddit_name: Name of the subreddit (without 'r/')
            client_id: Reddit API client ID
            client_secret: Reddit API client secret
            user_agent: User agent string for API requests
        """
        self.subreddit_name = subreddit_name
        self.reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent
        )
        self.reddit.read_only = True
        self.subreddit = self.reddit.subreddit(subreddit_name)
    
    def fetch_posts(self, query: str = '', sort: str = 'new', time_filter: str = 'all', limit: int = 25) -> List[dict]:
        """
        Fetch posts from subreddit with optional time filter
        
        Args:
            query: Search query string (e.g., "flair_name" or "title")
            sort: Sort order - 'hot', 'new', 'top'
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
            limit: Number of posts to fetch (max 100 per request)
        
        Returns:
            List of post dictionaries with post data
        """
        valid_sorts = ['hot', 'new', 'top']
        if sort not in valid_sorts:
            sort = 'new'
        
        valid_filters = ['all', 'hour', 'day', 'week', 'month', 'year']
        if time_filter not in valid_filters:
            time_filter = 'all'

        # Clamp limit variable
        if limit > 100:
            limit = 100
        elif limit < 1:
            limit = 1

        # Get posts with specified limit and time filter
        if query != '':
            posts = self.subreddit.search(query, sort=sort, time_filter=time_filter, limit=limit)
        else:
            match sort:
                case 'hot':
                    posts = self.subreddit.hot(limit=limit)
                case 'new':
                    posts = self.subreddit.new(limit=limit)
                case 'top':
                    posts = self.subreddit.top(limit=limit, time_filter=time_filter)

        return [self._get_post_data(post) for post in posts][::-1]
    
    def generate_rss(self, query: str = '', sort: str = 'new', time_filter: str = 'all', limit: int = 25, cache_duration: int = 60) -> bytes:
        """
        Generate an RSS 2.0 feed from subreddit posts
        
        Args:
            query: Search query string (e.g., "flair_name" or "title")
            sort: Sort order - 'hot', 'new', 'top'
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
            limit: Number of posts to fetch (max 100 per request)
            cache_duration: Cache Duration (ttl) in minutes
        
        Returns:
            RSS feed as bytes
        """
        # Fetch posts
        posts = self.fetch_posts(query=query, sort=sort, time_filter=time_filter, limit=limit)
        
        # Create RSS 2.0 feed
        fg = feedgen.feed.FeedGenerator()
        fg.load_extension("dc", rss=True)
        fg.title(f"Reddit RSS Feed - r/{self.subreddit_name}")
        fg.ttl(cache_duration)
        if query != "":
            # Build query parameters safely with proper URL encoding
            params = {
                'q': quote_plus(query),
                'sort': sort,
                't': time_filter
            }
            encoded_params = urlencode(params)
            link = f"{self.__class__.REDDIT_HOSTNAME}/r/{self.subreddit_name}/search?{encoded_params}"
            fg.link(href=link, rel="alternate")
            fg.description(f"Search results from Reddit for: {query} - sort:{sort}")
        else:
            fg.link(href=f"{self.__class__.REDDIT_HOSTNAME}/r/{self.subreddit_name}/{sort}?t={time_filter}", rel="alternate")
            fg.description(f"Posts from r/{self.subreddit_name}/{sort} on Reddit")
        
        # Add each post as an RSS item
        for post in posts:
            # Format creation date for RSS
            created_date = datetime.fromtimestamp(post['created_utc'], timezone.utc)
            pub_date = created_date.strftime('%a, %d %b %Y %H:%M:%S GMT')
            
            author_name = post['author']
            if not post['selftext']:
                description = f"<p>Posted by <a href='https://www.reddit.com/user/{author_name}/'>u/{author_name}</a> on <a href='https://www.reddit.com/r/{self.subreddit_name}/'>r/{self.subreddit_name}</a></p>"
            else:
                description = post['selftext']
            
            # Create feed entry
            entry = fg.add_entry()
            entry.id(post['id'])
            entry.title(post['title'])
            entry.pubDate(pub_date)
            entry.category({'term': f'r/{self.subreddit_name}'})
            entry.link(href=post['permalink'], rel="alternate")
            entry.dc.dc_creator(author_name)
            
            # Add link if it's not a self-post (external link)
            if not post['is_self'] and post['url']:
                description += f"\n<p><a href='{post['url']}'>[link]</a></p>"

            entry.description(description)
        
        # Serialize to bytes
        rss_bytes = fg.rss_str(pretty=True)
        return rss_bytes
    
    def _get_post_data(self, post) -> dict:
        """
        Helper method to extract post data efficiently.
        Caches author and subreddit to avoid redundant attribute lookups.
        """
        author = post.author
        author_name = getattr(author, "name", None)
        if author_name is None:
            author_name = getattr(author, "fullname", "deleted")
        
        return {
            'id': post.id,
            'title': post.title,
            'url': post.url,
            'permalink': f"{self.__class__.REDDIT_HOSTNAME}{post.permalink}",
            'author': author_name,
            'created_utc': post.created_utc,
            'selftext': post.selftext_html,
            'is_self': post.is_self
        }