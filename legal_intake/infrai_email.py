from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE_URL = "https://api.infrai.cc"


@dataclass(frozen=True)
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status: int

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}"


class InfraiEmail:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def send(
        self,
        *,
        to: str,
        subject: str,
        html: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        return self._request(
            method="POST",
            path="/v1/email/send",
            body={"to": to, "subject": subject, "html": html},
            idempotency_key=idempotency_key,
        )

    def get(self, message_id: str) -> dict[str, Any]:
        return self._request(
            method="GET",
            path=f"/v1/email/get/{message_id}",
        )

    def _request(
        self,
        *,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        payload = json.dumps(body).encode() if body is not None else None

        for attempt in range(4):
            request = Request(
                f"{BASE_URL}{path}", data=payload, headers=headers, method=method
            )
            try:
                with urlopen(request) as response:
                    status = response.status
                    response_headers = response.headers
                    envelope = json.loads(response.read())
            except HTTPError as exc:
                status = exc.code
                response_headers = exc.headers
                envelope = json.loads(exc.read())
            except URLError as exc:
                raise RuntimeError(f"Could not reach Infrai: {exc.reason}") from exc

            if status == 429 and attempt < 3:
                retry_after = response_headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    str(error.get("code", "INFRAI_REQUEST_REJECTED")), error, status
                )
            return envelope.get("data") or {}

        raise RuntimeError("Retry schedule ended without a response")

