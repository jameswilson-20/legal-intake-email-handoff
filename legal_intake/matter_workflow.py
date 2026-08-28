from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html import escape

from legal_intake.infrai_email import InfraiEmail


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    client_name: str
    client_email: str
    matter_summary: str
    verification_url: str
    signed_document_url: str
    response_deadline: date


@dataclass(frozen=True)
class WorkflowResult:
    matter_id: str
    stage: str
    message_ids: tuple[str, ...]


def needs_deadline_follow_up(deadline: date, today: date) -> bool:
    days_left = (deadline - today).days
    return 0 <= days_left <= 3


class MatterWorkflow:
    def __init__(self, email: InfraiEmail) -> None:
        self.email = email

    def start_signup(self, intake: MatterIntake) -> WorkflowResult:
        name = escape(intake.client_name)
        verification_url = escape(intake.verification_url, quote=True)
        sent = self.email.send(
            to=intake.client_email,
            subject=f"Verify your email for matter {intake.matter_id}",
            html=(
                f"<p>Hi {name},</p><p>Confirm your email to continue your matter "
                f"intake.</p><p><a href=\"{verification_url}\">Verify email</a></p>"
            ),
            idempotency_key=f"{intake.matter_id}:verification",
        )
        return WorkflowResult(
            intake.matter_id, "awaiting_email_verification", (str(sent["message_id"]),)
        )

    def complete_verified_intake(
        self, intake: MatterIntake, today: date
    ) -> WorkflowResult:
        document_url = escape(intake.signed_document_url, quote=True)
        delivered = self.email.send(
            to=intake.client_email,
            subject=f"Signed documents for matter {intake.matter_id}",
            html=(
                "<p>Your intake is verified and the signed documents are ready.</p>"
                f"<p><a href=\"{document_url}\">Open signed documents</a></p>"
            ),
            idempotency_key=f"{intake.matter_id}:signed-document",
        )
        message_ids = [str(delivered["message_id"])]

        if needs_deadline_follow_up(intake.response_deadline, today):
            followed_up = self.email.send(
                to=intake.client_email,
                subject=f"Response due {intake.response_deadline.isoformat()}",
                html=(
                    f"<p>Matter {escape(intake.matter_id)} has a response due on "
                    f"{intake.response_deadline.isoformat()}.</p>"
                ),
                idempotency_key=f"{intake.matter_id}:deadline:{intake.response_deadline}",
            )
            message_ids.append(str(followed_up["message_id"]))

        self.email.get(message_ids[0])
        return WorkflowResult(intake.matter_id, "documents_delivered", tuple(message_ids))
