"""
Test script for Reddit RSS Generator
"""

import os
import sys

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from rss_generator import RedditRSSGenerator

def test_generator():
    """Test the RSS generator"""
    
    try:
        # Initialize generator
        generator = RedditRSSGenerator(
            subreddit_name="python",
            client_id=os.getenv('CLIENT_ID'),
            client_secret=os.getenv('CLIENT_SECRET'),
            user_agent=os.getenv('API_USER_AGENT')
        )
        
        print("✓ Successfully connected to Reddit API")
        print(f"✓ Subreddit: r/python")
        print()
        
        # Test fetching posts
        print("Fetching recent posts...")
        posts = generator.fetch_posts(limit=5, time_filter='day')
        print(f"✓ Fetched {len(posts)} posts")
        print()
        
        # Display first post
        if posts:
            post = posts[0]
            print(f"Latest post:")
            print(f"  Title: {post['title'][:80]}...")
            print(f"  Author: @{post['author']}")
            print(f"  Score: {post['score']}")
            print(f"  URL: {post['permalink']}")
            print()
        
        # Generate RSS feed
        print("Generating RSS feed...")
        rss_content = generator.generate_rss(limit=5, time_filter='day')
        print(f"✓ RSS feed generated ({len(rss_content)} bytes)")
        
        # Save to file
        output_file = "test_rss.xml"
        generator.generate_rss_file(output_file, limit=5, time_filter='day')
        print(f"✓ RSS feed saved to {output_file}")
        print()
        
        # Display RSS preview
        print("RSS Preview:")
        print("=" * 60)
        print(rss_content.decode('utf-8')[:500])
        print("...")
        print()
        
        print("All tests passed! ✓")
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_generator()
    sys.exit(0 if success else 1)
