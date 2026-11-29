"""
RSS Feed Generator for Reddit using PRAW API
Generates RSS 2.0 feeds for Reddit subreddits
"""

from datetime import datetime
from typing import Optional, List
import feedgen.feed
import os
import dotenv
from dotenv import load_dotenv
import praw

# Load environment variables
load_dotenv()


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
    
    def fetch_posts(self, limit: int = 25, time_filter: str = 'day') -> List[dict]:
        """
        Fetch posts from subreddit with optional time filter
        
        Args:
            limit: Number of posts to fetch (max 100 per request)
            time_filter: One of 'all', 'hour', 'day', 'week', 'month', 'year'
        
        Returns:
            List of post dictionaries with post data
        """
        valid_filters = ['all', 'hour', 'day', 'week', 'month', 'year']
        if time_filter not in valid_filters:
            time_filter = 'day'
        
        # Get posts with specified limit and time filter
        # In newer PRAW versions, time_filter is passed via params
        params = {'t': time_filter}
        posts = self.subreddit.hot(limit=limit, params=params)
        post_data = []
        
        for post in posts:
            post_info = {
                'id': post.id,
                'title': post.title,
                'url': post.url or post.permalink,
                'permalink': f"https://reddit.com{post.permalink}",
                'author': post.author.fullname if post.author else 't2_deleted',
                'subreddit': post.subreddit.fullname,
                'score': post.score,
                'num_comments': post.num_comments,
                'created_utc': post.created_utc,
                'type': 'post',
                'selftext': getattr(post, 'selftext', ''),
                'is_self': getattr(post, 'is_self', False)
            }
            post_data.append(post_info)
        
        return post_data
    
    def generate_rss(self, limit: int = 25, time_filter: str = 'day') -> bytes:
        """
        Generate an RSS 2.0 feed from subreddit posts
        
        Args:
            limit: Number of posts to include (max 100)
            time_filter: Time filter for posts
        
        Returns:
            RSS feed as bytes
        """
        # Fetch posts
        posts = self.fetch_posts(limit=limit, time_filter=time_filter)
        
        # Create RSS 2.0 feed using new feedgen API
        fg = feedgen.feed.FeedGenerator()
        fg.title(f"r/{self.subreddit_name} - RSS Feed")
        fg.link(href=f"https://reddit.com/r/{self.subreddit_name}", rel="alternate")
        fg.description(f"Latest posts from r/{self.subreddit_name} on Reddit")
        fg.author(name="Reddit RSS Feed Generator")
        fg.language('en')
        
        # Add each post as an RSS item
        for post in posts:
            # Format creation date for RSS
            created_date = datetime.utcfromtimestamp(post['created_utc'])
            pub_date = created_date.strftime('%a, %d %b %Y %H:%M:%S GMT')
            
            # Format author name (convert fullname like 't2_abc' to username)
            author_name = post['author']
            if author_name.startswith('t2_'):
                author_name = author_name[3:]  # Remove 't2_' prefix
            elif author_name.startswith('u_'):
                author_name = author_name[2:]  # Remove 'u_' prefix
            elif author_name == 't2_deleted':
                author_name = 'deleted'
            
            # Create feed entry
            entry = fg.add_entry()
            entry.id(post['permalink'])
            entry.title(post['title'])
            entry.link(href=post['permalink'])
            entry.author({'name': author_name})
            entry.pubDate(pub_date)
            
            # Add description/summary
            if post['selftext'] and post['selftext'].strip():
                entry.description(post['selftext'][:500])
            else:
                entry.description(f"Posted by @{author_name} on r/{self.subreddit_name}")
            
            # Add link if it's not a self-post (external link)
            if not post['is_self'] and post['url']:
                try:
                    entry.link(href=post['url'])
                except:
                    pass
        
        # Serialize to bytes
        rss_bytes = fg.rss_str(pretty=True)
        return rss_bytes
    
    def generate_rss_file(self, filename: str, limit: int = 25, time_filter: str = 'day') -> bytes:
        """
        Generate RSS feed and save to file
        
        Args:
            filename: Output filename
            limit: Number of posts to include
            time_filter: Time filter for posts
        
        Returns:
            RSS feed as bytes
        """
        rss_content = self.generate_rss(limit=limit, time_filter=time_filter)
        
        # Add XML declaration
        with open(filename, 'wb') as f:
            f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write(rss_content)
        
        return rss_content
