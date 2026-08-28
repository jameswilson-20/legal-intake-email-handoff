from datetime import date

from legal_intake.matter_workflow import MatterIntake, MatterWorkflow


class RecordingEmail:
    def __init__(self) -> None:
        self.sent: list[dict[str, str]] = []
        self.looked_up: list[str] = []

    def send(self, **message: str) -> dict[str, object]:
        self.sent.append(message)
        return {"message_id": f"msg-{len(self.sent)}"}

    def get(self, message_id: str) -> dict[str, object]:
        self.looked_up.append(message_id)
        return {"message_id": message_id}


def test_verified_intake_delivers_document_and_follows_near_deadline() -> None:
    email = RecordingEmail()
    intake = MatterIntake(
        matter_id="MAT-42",
        client_name="Riley",
        client_email="riley@example.com",
        matter_summary="Contract review",
        verification_url="https://legal.example/verify/token",
        signed_document_url="https://legal.example/documents/MAT-42/signed",
        response_deadline=date(2026, 8, 23),
    )

    result = MatterWorkflow(email).complete_verified_intake(
        intake, today=date(2026, 8, 20)
    )

    assert result.stage == "documents_delivered"
    assert result.message_ids == ("msg-1", "msg-2")
    assert [message["idempotency_key"] for message in email.sent] == [
        "MAT-42:signed-document",
        "MAT-42:deadline:2026-08-23",
    ]
    assert email.looked_up == ["msg-1"]


def test_verified_intake_skips_follow_up_when_deadline_is_not_close() -> None:
    email = RecordingEmail()
    intake = MatterIntake(
        matter_id="MAT-43",
        client_name="Morgan",
        client_email="morgan@example.com",
        matter_summary="Trademark filing",
        verification_url="https://legal.example/verify/token",
        signed_document_url="https://legal.example/documents/MAT-43/signed",
        response_deadline=date(2026, 9, 10),
    )

    result = MatterWorkflow(email).complete_verified_intake(
        intake, today=date(2026, 8, 20)
    )

    assert result.message_ids == ("msg-1",)
    assert len(email.sent) == 1

