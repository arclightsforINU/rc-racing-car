"""The HTTP side of Espressif's CameraWebServer: /status and /control on one port, /stream on another."""
from __future__ import annotations

import http.client
import json
from typing import Dict, Tuple
from urllib.parse import urlencode

ERROR_TEXT_BYTES = 300


class CameraError(Exception):
    """The camera could not be reached or refused a request; str() says why."""


def _get(host: str, port: int, path: str, timeout_s: float) -> Tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
    connection = http.client.HTTPConnection(host, port, timeout=timeout_s)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
    except (OSError, http.client.HTTPException) as error:
        connection.close()
        raise CameraError(str(error) or type(error).__name__) from None
    if response.status != 200:
        reason = _error_text(response)
        connection.close()
        raise CameraError(reason)
    return connection, response


def _error_text(response: http.client.HTTPResponse) -> str:
    """The firmware answers 503 with the reason (a failed camera init) as the body."""
    try:
        text = response.read(ERROR_TEXT_BYTES).decode("utf-8", "replace").strip()
    except (OSError, http.client.HTTPException):
        text = ""
    return text or f"HTTP {response.status} {response.reason}".strip()


def _body(host: str, port: int, path: str, timeout_s: float) -> bytes:
    connection, response = _get(host, port, path, timeout_s)
    try:
        return response.read()
    except (OSError, http.client.HTTPException) as error:
        raise CameraError(str(error) or type(error).__name__) from None
    finally:
        connection.close()


def fetch_status(host: str, port: int, timeout_s: float) -> Dict[str, int]:
    """The integer settings of /status by name (booleans as 0/1); other entries are dropped.
    Raises CameraError, also for an answer that is not a JSON object or carries an "error" text."""
    try:
        raw = json.loads(_body(host, port, "/status", timeout_s))
    except ValueError:
        raise CameraError("/status did not answer with JSON") from None
    if not isinstance(raw, dict):
        raise CameraError("/status did not answer with a JSON object")
    if isinstance(raw.get("error"), str) and raw["error"]:
        raise CameraError(raw["error"])
    return {name: int(value) for name, value in raw.items() if isinstance(value, (int, bool))}


def send_control(host: str, port: int, name: str, value: int, timeout_s: float) -> None:
    """Raises CameraError; the firmware answers 500 for a variable it does not know."""
    _body(host, port, "/control?" + urlencode({"var": name, "val": value}), timeout_s)


def open_stream(host: str, port: int, timeout_s: float) -> Tuple[http.client.HTTPConnection, http.client.HTTPResponse]:
    """The open /stream response; the caller closes the connection. Raises CameraError, also when
    the answer is not a multipart stream (another device on that address)."""
    connection, response = _get(host, port, "/stream", timeout_s)
    kind = response.getheader("Content-Type", "")
    if not kind.lower().startswith("multipart/"):
        connection.close()
        raise CameraError(f"/stream answered with {kind or 'no content type'}, not a video stream")
    return connection, response
