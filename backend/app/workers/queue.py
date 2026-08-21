import json
import logging
import uuid
from typing import Any, Dict, Optional

from app.database.redis_client import get_redis_client

logger = logging.getLogger(__name__)

ANALYSIS_QUEUE = "echoloop:analysis_queue"
TEST_RUN_QUEUE = "echoloop:test_run_queue"


def enqueue_job(queue_name: str, payload: Dict[str, Any]) -> str:
    """Pushes a serialized JSON job onto the given Redis queue.

    Returns the generated job_id.
    """
    job_id = payload.get("job_id") or str(uuid.uuid4())
    payload["job_id"] = job_id

    try:
        redis_client = get_redis_client()
        redis_client.lpush(queue_name, json.dumps(payload))
        logger.info(f"Enqueued job {job_id} into {queue_name}")
    except Exception as e:
        logger.warning(f"Failed to enqueue to Redis queue {queue_name}: {e}. Proceeding in fallback mode.")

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
    except Exception as e:
        logger.error(f"Error reading from Redis queue {queue_name}: {e}")

    return None
