import json
import logging
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler


def now():
    return datetime.now(UTC).isoformat()


def setup(root, level):
    folder = root / "logs"
    if folder.is_symlink() or (folder / "events.jsonl").is_symlink():
        raise ValueError("Unsafe log directory")
    folder.mkdir(exist_ok=True)
    log = logging.Logger("kernsight", level)  # noqa: LOG001 - private workspace handler
    log.addHandler(
        RotatingFileHandler(
            folder / "events.jsonl",
            maxBytes=1000000,
            backupCount=4,
            encoding="utf8",
            delay=True,
        )
    )
    return log


def event(log, message, project=None, run=None, reason=None, error=None):
    level = "ERROR" if error else "WARNING" if reason else "INFO"
    log.log(
        getattr(logging, level),
        json.dumps(
            {
                "timestamp": now(),
                "level": level,
                "project": project,
                "run": run,
                "module": "workspace",
                "event": message,
                "error": type(error).__name__ if error else None,
                "reason": reason,
            }
        ),
    )
