"""
Simple HTTP Server for Reddit RSS Feeds
Serves RSS 2.0 feeds for Reddit subreddits
"""

import http.server
import socketserver
import os
import sys
import time
import threading
from urllib.parse import urlparse, parse_qs
from collections import OrderedDict

from dotenv import load_dotenv

from rss_generator import RedditRSSGenerator

# Load environment variables
load_dotenv()


class RedditRSSHandler(http.server.SimpleHTTPRequestHandler):
    """
    HTTP Handler for serving Reddit RSS feeds
    """
    
    # Subreddit cache to store generated RSS XML with LRU eviction and TTL
    subreddit_cache: OrderedDict = OrderedDict()
    cache_duration = int(os.getenv("CACHE_DURATION", 3600))  # Cache duration in seconds (3600 is 60 minutes)
    max_cache_size = int(os.getenv("MAX_CACHE_SIZE", 512))  # Maximum number of items in cache
    cache_lock = threading.Lock()  # Thread-safe lock for cache operations
    
    def log_message(self, format, *args):
        """Override to customize logging"""
        print(f"[{self.log_date_time_string()}] {args[0]}")
    
    def do_GET(self):
        """Handle GET requests"""
        try:
            parsed_path = urlparse(self.path)
            path = parsed_path.path
            query_params = parsed_path.query
            
            # Route for RSS feeds
            if path.startswith('/rss/'):
                subreddit_name = path[5:]  # Remove '/rss/' prefix
                
                if not subreddit_name:
                    self.send_error(400, "Missing subreddit name")
                    return
                
                # Validate subreddit name (alphanumeric and underscores only)
                if not subreddit_name.replace('_', '').isalnum():
                    self.send_error(400, "Invalid subreddit name")
                    return

                # Parse query parameters
                params = parse_qs(query_params)

                # Extract search parameters
                search_q = params.get('q', [''])[0]
                sort = params.get('sort', ['new'])[0]
                time_filter = params.get('t', ['all'])[0]
                
                # Create cache key including query parameters
                cache_key = f"{subreddit_name}:{search_q}:{sort}:{time_filter}"
                rss_content = None
                    
                # Check cache first (thread-safe)
                with self.__class__.cache_lock:
                    if cache_key in self.__class__.subreddit_cache:
                        cached_rss, expiry = self.__class__.subreddit_cache[cache_key]
                        if time.time() < expiry:
                            rss_content = cached_rss
                        else:
                            # Remove expired entry
                            del self.__class__.subreddit_cache[cache_key]
                
                if not rss_content:
                    # Create new generator if not cached
                    generator = RedditRSSGenerator(
                        subreddit_name=subreddit_name,
                        client_id=os.getenv('CLIENT_ID'),
                        client_secret=os.getenv('CLIENT_SECRET'),
                        user_agent=os.getenv('API_USER_AGENT')
                    )
                    
                    # Generate RSS feed
                    if search_q != "":
                        rss_content = generator.generate_rss_search(
                            query=search_q,
                            sort=sort,
                            time_filter=time_filter,
                            limit=25
                        )
                    else:
                        rss_content = generator.generate_rss(sort=sort, time_filter=time_filter, limit=25)
                    
                    # Update cache with the generated XML (thread-safe with LRU eviction)
                    with self.__class__.cache_lock:
                        self.__class__.subreddit_cache[cache_key] = (rss_content, time.time() + self.cache_duration)
                        self.__class__.subreddit_cache.move_to_end(cache_key)
                        
                        # Evict oldest entries if cache exceeds max size
                        while len(self.__class__.subreddit_cache) > self.__class__.max_cache_size:
                            oldest_key = next(iter(self.__class__.subreddit_cache))
                            del self.__class__.subreddit_cache[oldest_key]

                self.print_cache_stats()
                # Send response
                self.send_response(200)
                self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
                self.send_header('Cache-Control', f'max-age={self.cache_duration}')
                self.send_header('Content-Length', len(rss_content))
                self.end_headers()
                self.wfile.write(rss_content)
            else:
                # 404 for other paths
                self.send_error(404, "Not Found")
        except Exception as e:
            print(f"Error handling request: {e}", file=sys.stderr)
            self.send_error(500, "Internal Server Error")
    

class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    """
    Threading HTTP server to handle multiple concurrent requests
    """
    allow_reuse_address = True
    daemon_threads = True

def run_server(host: str = '0.0.0.0', port: int = 8000):
    """
    Start the RSS server
    
    Args:
        host: Host to bind to
        port: Port to listen on
    """
    print(f"Starting Reddit RSS Server on {host}:{port}")
    print(f"RSS Feed URL: http://{host}:{port}/rss/<subreddit_name>")
    print("Press Ctrl+C to stop the server")
    print()
    
    server = None
    try:
        server = ThreadedHTTPServer((host, port), RedditRSSHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        if server:
            server.shutdown()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if server:
            server.shutdown()


if __name__ == '__main__':
    client_id = os.getenv('CLIENT_ID')
    client_secret = os.getenv('CLIENT_SECRET')
    user_agent = os.getenv('API_USER_AGENT')

    if not all([client_id, client_secret, user_agent]):
        print("API credentials not configured")
        sys.exit(1)

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    run_server(host=host, port=port)
