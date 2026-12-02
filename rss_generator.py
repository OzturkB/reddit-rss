"""
RSS Feed Generator for Reddit using PRAW API
Generates RSS 2.0 feeds for Reddit subreddits
"""

from datetime import datetime, timezone
from typing import List
import time

from dotenv import load_dotenv
import feedgen.feed
import praw

# Load environment variables
load_dotenv()

REDDIT_HOSTNAME = "https://reddit.com"


class RedditRSSGenerator:
    """
    Generate RSS 2.0 feeds for Reddit subreddits using PRAW API
    """
    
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
        self.subreddit = self.reddit.subreddit(subreddit_name)
    
    def fetch_posts(self, sort: str = 'new', time_filter: str = 'all', limit: int = 25) -> List[dict]:
        """
        Fetch posts from subreddit with optional time filter
        
        Args:
            sort: Sort order - 'hot', 'new', 'top'
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
            limit: Number of posts to include (max 100)
        
        Returns:
            List of post dictionaries with post data
        """
        valid_sorts = ['hot', 'new', 'top']
        if sort not in valid_sorts:
            sort = 'new'
        
        valid_filters = ['all', 'hour', 'day', 'week', 'month', 'year']
        if time_filter not in valid_filters:
            time_filter = 'all'
        
        # Get posts with specified limit and time filter
        match sort:
            case 'hot':
                posts = self.subreddit.hot(limit=limit)
            case 'new':
                posts = self.subreddit.new(limit=limit)
            case 'top':
                posts = self.subreddit.top(limit=limit, time_filter=time_filter)
        
        return [self._get_post_data(post) for post in posts] # TODO: reverse the order
    
    def generate_rss(self, sort: str = 'new', time_filter: str = 'all', limit: int = 25) -> bytes:
        """
        Generate an RSS 2.0 feed from subreddit posts
        
        Args:
            sort: Sort order - 'hot', 'new', 'top'
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
            limit: Number of posts to include (max 100)
        
        Returns:
            RSS feed as bytes
        """
        # Fetch posts
        posts = self.fetch_posts(sort=sort, time_filter=time_filter, limit=limit)
        
        # Create RSS 2.0 feed using new feedgen API
        fg = feedgen.feed.FeedGenerator() # TODO: replicate generate_rss_search
        fg.title(f"r/{self.subreddit_name} - RSS Feed")
        fg.link(href=f"{REDDIT_HOSTNAME}/r/{self.subreddit_name}", rel="alternate")
        fg.description(f"Latest posts from r/{self.subreddit_name} on Reddit")
        fg.author(name="Reddit RSS Feed Generator")
        fg.language('en')
        
        # Add each post as an RSS item
        for post in posts:
            # Format creation date for RSS
            created_date = datetime.fromtimestamp(post['created_utc'], timezone.utc)
            pub_date = created_date.strftime('%a, %d %b %Y %H:%M:%S GMT')
            
            author_name = post['author']
            
            # Create feed entry
            entry = fg.add_entry()
            entry.id(post['permalink'])
            entry.title(post['title'])
            entry.link(href=post['permalink'])
            entry.author({'name': author_name})
            entry.pubDate(pub_date)
            
            # Add description/summary # TODO: description gets cut
            # if post['selftext'] and post['selftext'].strip():
            #     entry.description(post['selftext'][:500])
            # else:
            #     entry.description(f"Posted by @{author_name} on r/{self.subreddit_name}")
            if not post['selftext']:
                entry.description(f"Posted by @{author_name} on r/{self.subreddit_name}")
            else:
                entry.description(post['selftext'])
            
            # Add link if it's not a self-post (external link)
            if not post['is_self'] and post['url']:
                try:
                    entry.link(href=post['url'])
                except:
                    pass
        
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
            'url': post.url or post.permalink,
            'permalink': f"{REDDIT_HOSTNAME}{post.permalink}",
            'author': author_name,
            'created_utc': post.created_utc,
            'selftext': post.selftext,
            'is_self': post.is_self
        }
    
    def fetch_search_posts(self, query: str, sort: str = 'new', time_filter: str = 'all', limit: int = 25) -> List[dict]:
        """
        Fetch posts from Reddit search results
        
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
        
        posts = self.subreddit.search(query, sort=sort, time_filter=time_filter, limit=limit)
        
        return [self._get_post_data(post) for post in posts] # TODO reverse the order
    
    def generate_rss_file(self, filename: str, limit: int = 25, time_filter: str = 'all') -> bytes:
        """
        Generate RSS feed and save to file
        
        Args:
            filename: Output filename
            limit: Number of posts to fetch (max 100 per request)
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
        
        Returns:
            RSS feed as bytes
        """
        rss_content = self.generate_rss(limit=limit, time_filter=time_filter)
        
        # Add XML declaration
        with open(filename, 'wb') as f:
            f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n') # TODO: check if this line is necessary
            f.write(rss_content)
        
        return rss_content
    
    def generate_rss_search(self, query: str, sort: str = 'new', time_filter: str = 'all', limit: int = 25) -> bytes: # TODO: remove duplicate code
        """
        Generate an RSS 2.0 feed from Reddit search results
        
        Args:
            query: Search query string
            sort: Sort order - 'hot', 'new', 'top'
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
            limit: Number of posts to fetch (max 100 per request)
        
        Returns:
            RSS feed as bytes
        """
        # Fetch search posts
        posts = self.fetch_search_posts(query=query, sort=sort, time_filter=time_filter, limit=limit)
        
        # Create RSS 2.0 feed
        fg = feedgen.feed.FeedGenerator()
        fg.title(f"Reddit RSS Feed - r/{self.subreddit_name}")
        fg.link(href=f"{REDDIT_HOSTNAME}/search?q={query.replace(' ', '+')}", rel="alternate")
        fg.description(f"Search results from Reddit for: {query}")
        
        # Add each post as an RSS item
        for post in posts:
            # Format creation date for RSS
            created_date = datetime.fromtimestamp(post['created_utc'], timezone.utc)
            pub_date = created_date.strftime('%a, %d %b %Y %H:%M:%S GMT')
            
            author_name = post['author']
            
            # Create feed entry
            entry = fg.add_entry()
            entry.id(post['permalink'])
            entry.title(post['title'])
            entry.link(href=post['permalink'])
            entry.author({'name': author_name})
            entry.pubDate(pub_date)
            
            if not post['selftext']:
                entry.description(f"Posted by @{author_name} on r/{self.subreddit_name}")
            else:
                entry.description(post['selftext'])
            
            # Add link if it's not a self-post (external link)
            if not post['is_self'] and post['url']:
                try:
                    entry.link(href=post['url'])
                except:
                    pass
        
        # Serialize to bytes
        rss_bytes = fg.rss_str(pretty=True)
        return rss_bytes
    
    def generate_rss_search_file(self, query: str, filename: str, sort: str = 'new', time_filter: str = 'all', limit: int = 25) -> bytes:
        """
        Generate RSS feed from search results and save to file
        
        Args:
            query: Search query string
            filename: Output filename
            sort: Sort order - 'hot', 'new', 'top'
            limit: Number of posts to fetch (max 100 per request)
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
        
        Returns:
            RSS feed as bytes
        """
        rss_content = self.generate_rss_search(query=query, sort=sort, time_filter=time_filter, limit=limit)
        
        # Add XML declaration
        with open(filename, 'wb') as f:
            f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n') # TODO: check if this line is necessary
            f.write(rss_content)
        
        return rss_content
