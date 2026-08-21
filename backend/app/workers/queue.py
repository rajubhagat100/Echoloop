import json
import logging
import uuid
from typing import Any, Dict, Optional
import redis

from app.database.redis_client import get_redis_client

logger = logging.getLogger(__name__)

ANALYSIS_QUEUE = "echoloop:analysis_queue"
TEST_RUN_QUEUE = "echoloop:test_run_queue"


class QueueUnavailableError(Exception):
    """Raised when Redis queue service is unreachable or fails to enqueue."""
    pass


def enqueue_job(queue_name: str, payload: Dict[str, Any], raise_on_error: bool = True) -> str:
    """Pushes a serialized JSON job onto the given Redis queue.

    Returns the generated job_id.
    Raises QueueUnavailableError if raise_on_error is True and Redis is down.
    """
    job_id = payload.get("job_id") or str(uuid.uuid4())
    payload["job_id"] = job_id

    try:
        redis_client = get_redis_client()
        redis_client.lpush(queue_name, json.dumps(payload))
        logger.info(f"Enqueued job {job_id} into {queue_name}")
        return job_id
    except (redis.exceptions.ConnectionError, redis.exceptions.TimeoutError, redis.exceptions.RedisError, OSError) as e:
        logger.error(f"Redis queue unreachable for {queue_name}: {e}")
        if raise_on_error:
            raise QueueUnavailableError(f"Background queue service is currently unavailable: {e}") from e
        return job_id


def dequeue_job(queue_name: str, timeout: int = 5) -> Optional[Dict[str, Any]]:
    """Pops and deserializes a JSON job from the Redis queue.

    Blocks up to `timeout` seconds.
    """
    try:
        redis_client = get_redis_client()
        result = redis_client.brpop(queue_name, timeout=timeout)
        if result:
            _queue, job_data = result
            return json.loads(job_data)
    except (redis.exceptions.ConnectionError, redis.exceptions.TimeoutError, redis.exceptions.RedisError, OSError) as e:
        logger.error(f"Error reading from Redis queue {queue_name}: {e}")
    except Exception as e:
        logger.error(f"Unexpected error in dequeue_job for {queue_name}: {e}")

    return None
