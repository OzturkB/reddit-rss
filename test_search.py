"""
Test script for Reddit RSS Search Generator
"""

import os
import sys

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from rss_generator import RedditRSSGenerator

def test_search_generator():
    """Test the RSS search generator"""
    
    try:
        # Initialize generator
        generator = RedditRSSGenerator(
            subreddit_name="CrackWatch",
            client_id=os.getenv('CLIENT_ID'),
            client_secret=os.getenv('CLIENT_SECRET'),
            user_agent=os.getenv('API_USER_AGENT')
        )
        
        print("Successfully connected to Reddit API")
        print(f"Subreddit: r/CrackWatch")
        print()
        
        # Test fetching search posts
        print("Testing search: flair_name:\"Denuvo release\"")
        posts = generator.fetch_search_posts(query='flair_name:"Denuvo release"', time_filter='day', limit=5)
        print(f"Fetched {len(posts)} posts")
        print()
        
        if posts:
            post = posts[0]
            print("Latest post:")
            print(f"  Title: {post['title'][:80]}...")
            print(f"  Author: @{post['author']}")
            print(f"  Score: {post['score']}")
            print(f"  URL: {post['permalink']}")
            print()
        
        # Generate RSS search feed
        print("Generating RSS search feed...")
        rss_content = generator.generate_rss_search(
            query='flair_name:"Denuvo release"',
            time_filter='day',
            limit=5
        )
        print(f"RSS search feed generated ({len(rss_content)} bytes)")
        
        # Save to file
        output_file = "test_search_denuvo.xml"
        generator.generate_rss_search_file(
            query='flair_name:"Denuvo release"',
            filename=output_file,
            time_filter='day',
            limit=5
        )
        print(f"RSS search feed saved to {output_file}")
        print()
        
        # Test second search
        print("Testing search: title:epicgames OR title:epic")
        posts2 = generator.fetch_search_posts(query='title:epicgames OR title:epic', time_filter='all', limit=5)
        print(f"Fetched {len(posts2)} posts")
        print()
        
        rss_content2 = generator.generate_rss_search(
            query='title:epicgames OR title:epic',
            time_filter='all',
            limit=5
        )
        print(f"RSS search feed generated ({len(rss_content2)} bytes)")
        
        output_file2 = "test_search_epic.xml"
        generator.generate_rss_search_file(
            query='title:epicgames OR title:epic',
            filename=output_file2,
            time_filter='all',
            limit=5
        )
        print(f"RSS search feed saved to {output_file2}")
        print()
        
        print("All tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_search_generator()
    sys.exit(0 if success else 1)
