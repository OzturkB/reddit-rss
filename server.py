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
import logging
from urllib.parse import urlparse, parse_qs
from collections import OrderedDict

from dotenv import load_dotenv
from rss_generator import RedditRSSGenerator

# Load environment variables
load_dotenv()

# Configure logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format='[%(asctime)s] %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

class RedditRSSHandler(http.server.SimpleHTTPRequestHandler):
    """
    HTTP Handler for serving Reddit RSS feeds
    """
    
    # Subreddit cache to store generated RSS XML with LRU eviction and TTL
    subreddit_cache: OrderedDict = OrderedDict()
    cache_duration = int(os.getenv("CACHE_DURATION", 60))  # Cache duration in minutes
    max_cache_size = int(os.getenv("MAX_CACHE_SIZE", 512))  # Maximum number of items in cache
    cache_lock = threading.Lock()  # Thread-safe lock for cache operations
    
    def log_message(self, format, *args):
        """Override to customize logging"""
        pass
    
    def do_GET(self):
        """Handle GET requests"""
        try:
            parsed_path = urlparse(self.path)
            path = parsed_path.path
            query_params = parsed_path.query

            # Don't log healthcheck requests
            if path != "/healthcheck":
                logger.info(f"New connection from {self.client_address[0]} on port {self.client_address[1]} for path {path} and query {query_params}")
            
            # Route for RSS feeds
            if path.startswith('/rss/'): # TODO: support reddit url => /r/ and /search
                remaining = path[5:]  # Remove '/rss/' prefix
                
                # Split on first slash to handle /subreddit/action format
                if '/' in remaining:
                    subreddit_name, action = remaining.split('/', 1)
                else:
                    subreddit_name = remaining
                    action = ''
                
                if not subreddit_name:
                    self.send_error(400, "Missing subreddit name")
                    logger.warning(f"Client {self.client_address[0]} requested RSS without subreddit name")
                    return
                
                # Validate subreddit name (alphanumeric and underscores only)
                if not subreddit_name.replace('_', '').isalnum():
                    self.send_error(400, "Invalid subreddit name")
                    logger.warning(f"Client {self.client_address[0]} requested invalid subreddit name: {subreddit_name}")
                    return
                
                # Validate action (sort type)
                valid_sorts = ['hot', 'new', 'top']
                if action and action not in valid_sorts:
                    self.send_error(400, f"Invalid sort: {action}, accepted values: hot, new, top")
                    logger.warning(f"Client {self.client_address[0]} requested invalid sort: {action}")
                    return
                
                # Parse query parameters
                params = parse_qs(query_params)

                # Extract search parameters
                search_q = params.get('q', [''])[0]
                time_filter = params.get('t', ['all'])[0]
                
                # Use action from path if provided, otherwise use query param
                sort = action if action else params.get('sort', ['new'])[0]
                
                # Create cache key including query parameters
                cache_key = f"{subreddit_name}:{search_q}:{sort}:{time_filter}"
                rss_content = None
                    
                # Check cache first (thread-safe)
                with self.__class__.cache_lock:
                    if cache_key in self.__class__.subreddit_cache:
                        cached_rss, expiry = self.__class__.subreddit_cache[cache_key]
                        if time.time() < expiry:
                            rss_content = cached_rss
                            logger.debug(f"Cache hit for key: {cache_key}")
                        else:
                            # Remove expired entry
                            del self.__class__.subreddit_cache[cache_key]
                            logger.debug(f"Removed expired cache entry for key: {cache_key}")
                
                if not rss_content:
                    logger.debug(f"Cache miss for key: {cache_key}")
                    # TODO: add rate-limiting here, rate-limit should only count in case of a cache miss
                    # Create new generator if not cached
                    generator = RedditRSSGenerator(
                        subreddit_name=subreddit_name,
                        client_id=os.getenv('CLIENT_ID'),
                        client_secret=os.getenv('CLIENT_SECRET'),
                        user_agent=os.getenv('API_USER_AGENT')
                    )
                    
                    # Generate RSS feed
                    rss_content = generator.generate_rss(query=search_q, sort=sort, time_filter=time_filter, limit=25, cache_duration=self.cache_duration)
                    
                    # Update cache with the generated XML (thread-safe with LRU eviction)
                    with self.__class__.cache_lock:
                        self.__class__.subreddit_cache[cache_key] = (rss_content, time.time() + (self.cache_duration * 60))
                        self.__class__.subreddit_cache.move_to_end(cache_key)
                        
                        # Evict oldest entries if cache exceeds max size
                        while len(self.__class__.subreddit_cache) > self.__class__.max_cache_size:
                            oldest_key = next(iter(self.__class__.subreddit_cache))
                            del self.__class__.subreddit_cache[oldest_key]
                            logger.debug(f"Removed excess cache entry for key: {oldest_key}")

                # Send response
                self.send_response(200)
                self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
                self.send_header('Cache-Control', f'max-age={self.cache_duration * 60}')
                self.send_header('Content-Length', len(rss_content))
                self.end_headers()
                self.wfile.write(rss_content)
                logger.info(f"Response sent to {self.client_address[0]}: 200 OK, content length: {len(rss_content)}")
            elif path == "/healthcheck":
                self.send_response(200)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Cache-Control', 'no-cache')
                self.end_headers()
                self.wfile.write(b'{"status": "healthy"}')
                logger.debug("Health check: OK")
            else:
                # 404 for other paths
                self.send_error(404, "Not Found")
                logger.warning(f"Client {self.client_address[0]} requested non-RSS path: {path}")
        except Exception as e:
            logger.error(f"Error handling request for {path}: {e}")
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
    logger.info(f"Starting Reddit RSS Server on {host}:{port}")
    logger.info(f"RSS Feed URL: http://{host}:{port}/rss/<subreddit_name>\n")
    
    server = None
    try:
        server = ThreadedHTTPServer((host, port), RedditRSSHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
        if server:
            server.shutdown()
    except Exception as e:
        logger.error(f"Server error: {e}")
        if server:
            server.shutdown()


if __name__ == '__main__':
    client_id = os.getenv('CLIENT_ID')
    client_secret = os.getenv('CLIENT_SECRET')
    user_agent = os.getenv('API_USER_AGENT')

    if not all([client_id, client_secret, user_agent]):
        logger.error("API credentials not configured")
        sys.exit(1)

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    run_server(host=host, port=port)
