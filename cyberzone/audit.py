import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


class Journal:
    def __init__(self, directory):
        path = Path(directory).resolve() / "events.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(f"cyberzone.audit.{path}")
        self.logger.propagate = False
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = RotatingFileHandler(
                path, maxBytes=256000, backupCount=2, encoding="utf-8", delay=True
            )
            handler.setFormatter(
                logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            )
            self.logger.addHandler(handler)

    def record(self, level, operation, stage, reference, code=""):
        self.logger.log(
            getattr(logging, level),
            "operation=%s stage=%s ref=%s code=%s",
            operation,
            stage,
            reference,
            code or "-",
        )
