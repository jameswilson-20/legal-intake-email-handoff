from __future__ import annotations

import argparse
from datetime import date, timedelta

from legal_intake.infrai_email import InfraiEmail
from legal_intake.matter_workflow import MatterIntake, MatterWorkflow


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one verified legal intake")
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    today = date.today()
    intake = MatterIntake(
        matter_id="MAT-1042",
        client_name="Avery Chen",
        client_email=args.email,
        matter_summary="Commercial lease review",
        verification_url="https://legal.example/verify/demo-token",
        signed_document_url="https://legal.example/documents/MAT-1042/signed",
        response_deadline=today + timedelta(days=2),
    )
    workflow = MatterWorkflow(InfraiEmail())
    signup = workflow.start_signup(intake)
    print(f"{signup.stage}: {signup.message_ids[0]}")
    completed = workflow.complete_verified_intake(intake, today)
    print(f"{completed.stage}: {', '.join(completed.message_ids)}")


if __name__ == "__main__":
    main()

