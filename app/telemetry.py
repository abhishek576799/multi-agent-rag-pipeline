import logging
import time
from contextlib import contextmanager

logger = logging.getLogger("telemetry")


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )


@contextmanager
def trace_block(name: str, metadata: dict | None = None):
    metadata = metadata or {}
    start = time.perf_counter()
    logger.info("START | %s | %s", name, metadata)
    try:
        yield
        duration = round(time.perf_counter() - start, 4)
        logger.info("END | %s | duration=%s | %s", name, duration, metadata)
    except Exception as exc:
        duration = round(time.perf_counter() - start, 4)
        logger.exception("FAIL | %s | duration=%s | %s | error=%s", name, duration, metadata, exc)
        raise