import logging
import time
from typing import Any, Callable, Optional, TypeVar

logger = logging.getLogger("echoloop.retry")

T = TypeVar("T")


def execute_with_retry(
    operation_name: str,
    fn: Callable[[], T],
    max_retries: int = 3,
    initial_delay: float = 0.5,
    backoff_factor: float = 2.0,
    on_failure_callback: Optional[Callable[[Exception, int], None]] = None,
) -> Optional[T]:
    """Executes a callable with exponential backoff retry.

    - Retries up to `max_retries` times on exceptions.
    - Logs each retry attempt with backoff interval.
    - If all retries fail, invokes `on_failure_callback` (e.g. to transition state to 'needs_human_review').
    - Returns the result of `fn()` on success, or None if retries were exhausted.
    """
    delay = initial_delay
    last_exception: Optional[Exception] = None

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"[{operation_name}] Attempt {attempt}/{max_retries} starting...")
            result = fn()
            if attempt > 1:
                logger.info(f"[{operation_name}] Succeeded on retry attempt {attempt}.")
            return result
        except Exception as e:
            last_exception = e
            logger.warning(
                f"[{operation_name}] Attempt {attempt}/{max_retries} failed with {type(e).__name__}: {e}"
            )
            if attempt < max_retries:
                logger.info(f"[{operation_name}] Waiting {delay:.2f}s before next retry...")
                time.sleep(delay)
                delay *= backoff_factor

    logger.error(
        f"[{operation_name}] Exhausted all {max_retries} retry attempts. Final error: {last_exception}"
    )

    if on_failure_callback and last_exception:
        try:
            on_failure_callback(last_exception, max_retries)
        except Exception as cb_err:
            logger.error(f"[{operation_name}] Error executing on_failure_callback: {cb_err}", exc_info=True)

    return None
