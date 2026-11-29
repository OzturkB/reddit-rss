"""
Simple HTTP Server for Reddit RSS Feeds
Serves RSS 2.0 feeds for Reddit subreddits
"""

import http.server
import socketserver
import os
import sys
import threading
import time
from typing import Dict
from urllib.parse import urlparse

import dotenv
from dotenv import load_dotenv

from rss_generator import RedditRSSGenerator

# Load environment variables
load_dotenv()

# Rate limiting to respect Reddit API limits (60 requests/minute)
API_RATE_LIMIT = 60
rate_limit_lock = threading.Lock()
last_request_time = 0
request_count = 0


def check_rate_limit():
    """
    Check if we're within API rate limits
    Blocks if rate limit exceeded
    """
    global last_request_time, request_count
    
    with rate_limit_lock:
        current_time = time.time()
        
        # Reset counter if more than 60 seconds passed
        if current_time - last_request_time >= API_RATE_LIMIT:
            request_count = 0
        
        # Block if we've hit the limit
        if request_count >= API_RATE_LIMIT:
            wait_time = (API_RATE_LIMIT - request_count) + 1 - (current_time - last_request_time)
            time.sleep(wait_time)
            request_count = 0
        
        request_count += 1
        last_request_time = current_time


class RedditRSSHandler(http.server.SimpleHTTPRequestHandler):
    """
    HTTP Handler for serving Reddit RSS feeds
    """
    
    # Subreddit cache to avoid duplicate API calls
    subreddit_cache: Dict[str, RedditRSSGenerator] = {}
    cache_duration = 300  # Cache for 5 minutes
    
    def log_message(self, format, *args):
        """Override to customize logging"""
        print(f"[{self.log_date_time_string()}] {args[0]}")
    
    def do_GET(self):
        """Handle GET requests"""
        try:
            # Check rate limit
            check_rate_limit()
            
            parsed_path = urlparse(self.path)
            path = parsed_path.path
            query_params = parsed_path.query
            
            # Route for RSS feeds
            if path.startswith('/rss/'):
                # Check if this is a search URL
                if 'q=' in query_params:
                    # Search feed URL
                    subreddit_name = path[5:]  # Remove '/rss/' prefix
                    
                    if not subreddit_name:
                        self.send_error(400, "Missing subreddit name")
                        return
                    
                    # Validate subreddit name (alphanumeric and underscores only)
                    if not subreddit_name.isalnum() and '_' not in subreddit_name:
                        self.send_error(400, "Invalid subreddit name")
                        return
                    
                    # Parse query parameters
                    from urllib.parse import parse_qs
                    params = parse_qs(query_params)
                    
                    # Extract search parameters
                    search_q = params.get('q', [''])[0]
                    sort = params.get('sort', ['hot'])[0]
                    time_filter = params.get('t', ['day'])[0]
                    restrict_sr = params.get('restrict_sr', ['1'])[0] == '1'
                    print("asd")
                    print(search_q)
                    print(sort)
                    print(time_filter)
                    
                    if not search_q:
                        self.send_error(400, "Missing search query parameter (q)")
                        return
                    
                    # Check cache first
                    if subreddit_name in self.__class__.subreddit_cache:
                        cached_gen, expiry = self.__class__.subreddit_cache[subreddit_name]
                        if time.time() < expiry:
                            rss_content = cached_gen.generate_rss_search(
                                query=search_q, 
                                sort=sort,
                                time_filter=time_filter,
                                limit=25
                            )
                            self.send_response(200)
                            self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
                            self.send_header('Cache-Control', 'max-age=300')
                            self.send_header('Content-Length', len(rss_content))
                            self.end_headers()
                            self.wfile.write(rss_content)
                            return
                    
                    # Create new generator if not cached
                    client_id = os.getenv('CLIENT_ID')
                    client_secret = os.getenv('CLIENT_SECRET')
                    user_agent = os.getenv('API_USER_AGENT')
                    
                    if not all([client_id, client_secret, user_agent]):
                        self.send_error(500, "API credentials not configured")
                        return
                    
                    generator = RedditRSSGenerator(
                        subreddit_name=subreddit_name,
                        client_id=client_id,
                        client_secret=client_secret,
                        user_agent=user_agent
                    )
                    
                    # Update cache
                    self.__class__.subreddit_cache[subreddit_name] = (generator, time.time() + self.cache_duration)
                    
                    # Generate RSS feed
                    rss_content = generator.generate_rss_search(
                        query=search_q,
                        sort=sort,
                        time_filter=time_filter,
                        limit=25
                    )
                    
                    # Send response
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
                    self.send_header('Cache-Control', 'max-age=300')
                    self.send_header('Content-Length', len(rss_content))
                    self.end_headers()
                    self.wfile.write(rss_content)
                    return
                else:
                    # Regular subreddit feed
                    subreddit_name = path[5:]  # Remove '/rss/' prefix
                    
                    if not subreddit_name:
                        self.send_error(400, "Missing subreddit name")
                        return
                    
                    # Validate subreddit name (alphanumeric and underscores only)
                    if not subreddit_name.isalnum() and '_' not in subreddit_name:
                        self.send_error(400, "Invalid subreddit name")
                        return
                
                # Check cache first
                if subreddit_name in self.__class__.subreddit_cache:
                    cached_gen, expiry = self.__class__.subreddit_cache[subreddit_name]
                    if time.time() < expiry:
                        rss_content = cached_gen.generate_rss(limit=25)
                        self.send_response(200)
                        self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
                        self.send_header('Cache-Control', 'max-age=300')
                        self.send_header('Content-Length', len(rss_content))
                        self.end_headers()
                        self.wfile.write(rss_content)
                        return
                
                # Create new generator if not cached
                client_id = os.getenv('CLIENT_ID')
                client_secret = os.getenv('CLIENT_SECRET')
                user_agent = os.getenv('API_USER_AGENT')
                
                if not all([client_id, client_secret, user_agent]):
                    self.send_error(500, "API credentials not configured")
                    return
                
                generator = RedditRSSGenerator(
                    subreddit_name=subreddit_name,
                    client_id=client_id,
                    client_secret=client_secret,
                    user_agent=user_agent
                )
                
                # Update cache
                self.__class__.subreddit_cache[subreddit_name] = (generator, time.time() + self.cache_duration)
                
                # Generate RSS feed
                rss_content = generator.generate_rss(limit=25)
                
                # Send response
                self.send_response(200)
                self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
                self.send_header('Cache-Control', 'max-age=300')
                self.send_header('Content-Length', len(rss_content))
                self.end_headers()
                self.wfile.write(rss_content)
                
            # Serve static files
            elif path == '/' or path.endswith('.html'):
                self.path = os.path.join('.', 'index.html')
                super().do_GET()
                
            # 404 for other paths
            else:
                self.send_error(404, "Not Found")
                
        except Exception as e:
            print(f"Error handling request: {e}", file=sys.stderr)
            self.send_error(500, "Internal Server Error")
    
    def do_HEAD(self):
        """Handle HEAD requests"""
        try:
            check_rate_limit()
            self.send_response(200)
            self.send_header('Content-Type', 'application/rss+xml; charset=utf-8')
            self.end_headers()
        except Exception as e:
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
    print("RSS Feed URL: http://{host}:{port}/rss/<subreddit_name>".format(host=host, port=port))
    print("Press Ctrl+C to stop the server")
    print()
    
    try:
        server = ThreadedHTTPServer((host, port), RedditRSSHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.shutdown()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        server.shutdown()


if __name__ == '__main__':
    # Parse command line arguments
    host = '0.0.0.0'
    port = 8000
    
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Invalid port number", file=sys.stderr)
            sys.exit(1)
    
    if len(sys.argv) > 2:
        host = sys.argv[2]
    
    run_server(host=host, port=port)
