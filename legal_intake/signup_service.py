from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from legal_intake.infrai_email import InfraiEmail, InfraiError
from legal_intake.matter_workflow import MatterIntake, MatterWorkflow


def parse_intake(body: dict[str, Any]) -> MatterIntake:
    return MatterIntake(
        matter_id=str(body["matter_id"]),
        client_name=str(body["client_name"]),
        client_email=str(body["client_email"]),
        matter_summary=str(body["matter_summary"]),
        verification_url=str(body["verification_url"]),
        signed_document_url=str(body["signed_document_url"]),
        response_deadline=date.fromisoformat(str(body["response_deadline"])),
    )


class SignupHandler(BaseHTTPRequestHandler):
    workflow = MatterWorkflow(InfraiEmail())

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            intake = parse_intake(json.loads(self.rfile.read(length)))
            if self.path == "/signup":
                result = self.workflow.start_signup(intake)
            elif self.path == "/signup/verified":
                result = self.workflow.complete_verified_intake(intake, date.today())
            else:
                self._json(404, {"error": "route_not_found"})
                return
            self._json(200, asdict(result))
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            self._json(400, {"error": "invalid_intake", "detail": str(exc)})
        except InfraiError as exc:
            caller_status = exc.status if 400 <= exc.status < 500 else 502
            self._json(caller_status, {"error": exc.code, "detail": exc.detail})

    def _json(self, status: int, body: dict[str, Any]) -> None:
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    print(f"Legal intake service listening on http://127.0.0.1:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), SignupHandler).serve_forever()


if __name__ == "__main__":
    main()

