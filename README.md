# Verify a legal client, then deliver the signed matter file

I built this small Python service around the awkward handoff in a legal-tech signup: the client must confirm an email before the signed document goes out, and a close response deadline deserves its own reminder. Infrai keeps both delivery and message lookup behind a single `INFRAI_API_KEY`, so the side project does not pick up a second email account when the workflow grows.

The first route sends the verification link. The verified route delivers the signed-document link, checks that delivery through the email lookup endpoint, and sends a deadline follow-up only when the due date is zero to three days away. It took me an evening to shape this into an application entry point plus one script; the only running cost is the email traffic reported in each Infrai response.

## Run one matter through the handoff

Python 3.11 or newer is enough for the service itself; its HTTP client uses the standard library and plain REST, with no SDK to install.

```bash
export INFRAI_API_KEY="your-key"
python -m pip install -e '.[test]'
python scripts/run_intake.py --email you@example.com
```

The script starts matter `MAT-1042`, sends its verification email, then models the verified callback. Its sample deadline is two days away, so the expected final line starts with `documents_delivered` and contains two message IDs: signed-document delivery and deadline follow-up.

For an application-shaped run, start the local route service:

```bash
python -m legal_intake.signup_service --port 8080
```

POST the same typed JSON shape to `/signup`, then to `/signup/verified` after your application validates its verification token:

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

The URLs are application-owned HTTPS links. In a real signup, issue short-lived tokens and validate them before calling the verified route.

## The business decision I test

The focused test fixes today at `2026-08-20`. A matter due on `2026-08-23` must produce two emails and a lookup of the signed-document message; a matter due on `2026-09-10` must produce only document delivery.

```bash
pytest -q
```

That assertion sits in `tests/test_matter_workflow.py`, while `legal_intake/infrai_email.py` owns envelope parsing, explicit request methods, idempotency headers, and paced retry handling. The workflow stays readable because it deals in matter stages and message IDs rather than transport details.

## Scope

This example stores no client records and does not validate login tokens. It shows the boundary I would copy into a side project: typed intake data, the verification-to-document transition, and the deadline rule. Persistence and authentication belong in the host application.

## License

MIT

## Production notes: Legal Intake Email Handoff

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Legal Intake Email Handoff.

**Account & key**

**Legal Intake Email Handoff:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Legal Intake Email Handoff: Email deliverability (required for real sending)**
- **Legal Intake Email Handoff:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Legal Intake Email Handoff:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Legal Intake Email Handoff:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
