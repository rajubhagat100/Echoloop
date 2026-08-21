import os
import socket
from dotenv import load_dotenv
import redis

load_dotenv()

def get_redis_url() -> str:
    url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    if "://redis:" in url or "@redis:" in url:
        try:
            socket.gethostbyname("redis")
        except (socket.gaierror, OSError):
            url = url.replace("://redis:", "://localhost:").replace("@redis:", "@localhost:")
    return url

def get_redis_client() -> redis.Redis:
    """Returns a Redis client instance with decoded responses."""
    return redis.from_url(get_redis_url(), decode_responses=True)
