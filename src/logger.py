"""Structured local rApp logs. No installation beyond Python's standard library."""
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar, copy_context
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from time import perf_counter
from uuid import uuid4

logger = logging.getLogger("rapp")
logger.propagate = False
logger.addHandler(logging.NullHandler())
request_id = ContextVar("request_id", default=None)


class EventFormatter(logging.Formatter):
    def format(self, record):
        fields = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": record.getMessage(),
            "module": record.module,
            "thread": record.threadName,
            "request_id": request_id.get(),
            **getattr(record, "fields", {}),
        }
        return json.dumps(fields, default=str, ensure_ascii=True)


def configure():
    close()
    logger.setLevel(os.getenv("RAPP_LOG_LEVEL", "INFO").upper())
    formatter = EventFormatter()
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)
    folder = Path(os.getenv("RAPP_LOG_DIR", Path(__file__).resolve().parents[1] / "logs"))
    try:
        folder.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(folder / "rapp.log", maxBytes=5*1024*1024,
                                  backupCount=5, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        log("file_log.unavailable", logging.WARNING, error=type(exc).__name__)


def close():
    for handler in list(logger.handlers):
        if not isinstance(handler, logging.NullHandler):
            logger.removeHandler(handler)
            handler.close()


def log(name, level=logging.INFO, **fields):
    # Log only the explicitly supplied metadata, never the whole request.
    clean = {k: v[:180] if isinstance(v, str) else v if isinstance(v, (int, float, type(None))) else "[omitted]"
             for k, v in fields.items()}
    logger.log(level, name, extra={"fields": clean}, stacklevel=2)


class ContextPool(ThreadPoolExecutor):
    """Keep request IDs across parsing and ordered executor threads."""
    def submit(self, fn, /, *args, **kwargs):
        return super().submit(copy_context().run, fn, *args, **kwargs)


async def log_request(request, call_next):
    token = request_id.set(uuid4().hex)
    start = perf_counter()
    try:
        log("http.received", logging.DEBUG, method=request.method, path=request.url.path)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id.get()
        status = response.status_code
        level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        log("http.completed", level, method=request.method, path=request.url.path,
              status=status, elapsed_ms=round((perf_counter()-start)*1000, 2))
        return response
    except Exception as exc:
        log("http.failed", logging.ERROR, error=type(exc).__name__)
        raise
    finally:
        request_id.reset(token)
