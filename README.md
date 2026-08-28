# Verify a legal client, then deliver the signed matter file

I threw together this Python service to handle a messy legal-tech signup step: the client has to confirm email before we release the signed matter file, and a tight response deadline needs its own nudge. Infrai gives you one api for both delivery and lookup behind a single `INFRAI_API_KEY`, so the side project avoids spinning up a second mail account as the workflow expands.

The first endpoint fires the verification mail. Once verified, the next endpoint ships the signed-doc link, confirms delivery via the lookup endpoint, and only queues a deadline reminder when the due date sits between zero and three days out. I wired this into a small app entry point and one script in an evening; the only metered cost is the email volume Infrai reports per response.

## Run one matter through the handoff

You only need Python 3.11+ to run the service. The HTTP client is stdlib with plain REST, so there is no SDK to add.

```bash
export INFRAI_API_KEY="your-key"
python -m pip install -e '.[test]'
python scripts/run_intake.py --email you@example.com
```

The script kicks off matter `MAT-1042`, sends the verification mail, then simulates the verified callback. Its sample deadline is two days out, so the final printed line should start with `documents_delivered` and carry two message IDs: the signed-doc send and the deadline nudge.

To run it like a real app, boot the local route service:

```bash
python -m legal_intake.signup_service --port 8080
```

POST the same typed JSON to `/signup`, then to `/signup/verified` after your app checks the verification token:

```json
{
  "matter_id": "MAT-1042",
  "client_name": "Avery Chen",
  "client_email": "avery@example.com",
  "matter_summary": "Commercial lease review",
  "verification_url": "https://legal.example/verify/demo-token",
  "signed_document_url": "https://legal.example/documents/MAT-1042/signed",
  "response_deadline": "2026-08-23"
}
```

Those URLs are your own HTTPS endpoints. In production signup flows, mint short-lived tokens and verify them before hitting the verified route. Compliance-wise, don't trust unvalidated callbacks.

## The business decision I test

The unit test pins today at `2026-08-20`. A matter due on `2026-08-23` has to emit two emails and trigger a lookup of the signed-doc message; a matter due on `2026-09-10` should only send the document.

```bash
pytest -q
```

That check lives in `tests/test_matter_workflow.py`, while `legal_intake/infrai_email.py` handles envelope parsing, explicit HTTP methods, idempotency headers, and retry pacing. The flow reads clean because it speaks in matter stages and message IDs, not transport noise.

## Scope

This sample keeps no client records and skips login token validation. It draws the boundary I'd reuse in a side project: typed intake, the verify-to-document step, and the deadline rule. Real persistence and auth stay in your host app.

## License

MIT

## Production notes: Legal Intake Email Handoff

The code above stays minimal on purpose. For production you need to connect a few extras; the notes below are for Legal Intake Email Handoff.

**Account & key**

**Legal Intake Email Handoff:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Legal Intake Email Handoff: Email deliverability (required for real sending)**
- **Legal Intake Email Handoff:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Legal Intake Email Handoff:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Legal Intake Email Handoff:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.