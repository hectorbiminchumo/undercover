"""The agent's connection to the UnderCover backend."""

from typing import Any

import httpx
from langchain_core.tools import ToolException

BACKEND_URL = "http://127.0.0.1:8000"
CLIENT_ERROR = range(400, 500)


class Refused(ToolException):
    """The backend turned a request down, and said why."""


def client() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def request(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    """Call the backend and return its reply."""
    with client() as backend:
        response = backend.request(method, path, json=body)
    if response.status_code in CLIENT_ERROR:
        detail = response.json()["detail"]
        if not isinstance(detail, str):
            detail = " ".join(error["msg"] for error in detail)
        raise Refused(detail)
    response.raise_for_status()
    return response.json()
