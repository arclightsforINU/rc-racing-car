"""The program's own log, so a build without a console still leaves a record to debug from:
~/WheelMonitor/app.log (rotated), stderr when there is one, plus Qt/QML warnings and exceptions
nobody caught on any thread."""
from __future__ import annotations

import logging
import logging.handlers
import sys
import threading
from pathlib import Path

from PySide6.QtCore import QtMsgType, qInstallMessageHandler

from carlink import paths

LOG_BYTES = 1_000_000
LOG_BACKUPS = 2
FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_QT_LEVELS = {QtMsgType.QtDebugMsg: logging.DEBUG, QtMsgType.QtInfoMsg: logging.INFO,
              QtMsgType.QtWarningMsg: logging.WARNING, QtMsgType.QtCriticalMsg: logging.ERROR,
              QtMsgType.QtFatalMsg: logging.CRITICAL}


def default_log_path() -> Path:
    return paths.data_dir() / "app.log"


def log_files(path: Path) -> list:
    return [path, *(path.with_name(f"{path.name}.{n}") for n in range(1, LOG_BACKUPS + 1))]


def setup(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handlers = [logging.handlers.RotatingFileHandler(path, maxBytes=LOG_BYTES, backupCount=LOG_BACKUPS,
                                                     encoding="utf-8")]
    if sys.stderr is not None:   # a windowed build has no stderr
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format=FORMAT, handlers=handlers, force=True)
    qt = logging.getLogger("qt")
    qInstallMessageHandler(lambda kind, context, message: qt.log(_QT_LEVELS.get(kind, logging.INFO), message))
    crash = logging.getLogger("uncaught")
    sys.excepthook = lambda kind, value, trace: crash.critical("uncaught", exc_info=(kind, value, trace))
    threading.excepthook = lambda args: crash.critical(
        "uncaught in thread %s", args.thread.name if args.thread else "?",
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
