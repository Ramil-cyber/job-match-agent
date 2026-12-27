# Protected Public AI Deployment

This guide describes the protected live workflows in
`portfolio_app.py`.

The separate `web_app.py` deployment remains private.

## Supported Public Tools

- Job Match Agent
- Resume Optimization
- Cover Letter Generator
- Interview Preparation Assistant

Each tool provides a fictional demonstration that does not require
sign-in or OpenAI API calls.

## Feature Controls

The following settings control live public functionality.

```toml
ENABLE_PUBLIC_OPENAI_ANALYSIS = "false"
ENABLE_PUBLIC_RESUME_OPTIMIZATION = "false"
ENABLE_PUBLIC_COVER_LETTER_GENERATION = "false"
ENABLE_PUBLIC_INTERVIEW_PREPARATION = "false"
```

| Setting | Purpose |
|---|---|
| ENABLE_PUBLIC_OPENAI_ANALYSIS | Master public AI switch and Job Match live analysis |
| ENABLE_PUBLIC_RESUME_OPTIMIZATION | Additional resume optimization switch |
| ENABLE_PUBLIC_COVER_LETTER_GENERATION | Additional cover letter generation switch |
| ENABLE_PUBLIC_INTERVIEW_PREPARATION | Additional interview preparation switch |

The master public AI switch must be enabled before any
additional tool can run live.

All live workflows require valid authentication, quota storage,
and server-side credentials.

## Safety Model

Before making an OpenAI request, the application must:

1. Confirm that the requested live feature is enabled.
2. Validate required configuration.
3. Verify the signed-in Google identity.
4. Check persistent usage limits.
5. Validate submitted documents and privacy confirmation.
6. Reserve one shared quota attempt atomically.

OpenAI safety screening is performed before generation.

If authentication, configuration, or quota storage fails,
the application must not initiate the AI workflow.

## Default Limits

| Limit | Default |
|---|---:|
| Attempts per verified account | 3 total |
| Shared daily attempts | 10 per UTC day |
| Overall public allowance | 100 total |
| Resume length | 10,000 characters |
| Job-description length | 10,000 characters |
| Uploaded file size | 5 MB per document |
| General generation output | 3,000 tokens |
| Resume optimization output | At most 2,500 tokens |
| Cover letter generation output | At most 2,500 tokens |
| Interview preparation output | At most 3,000 tokens |
| Job Match agent turns | 1 |

All implemented public career tools share these persistent account,
daily, and overall usage limits.

Reserved attempts remain counted if later processing fails.

## 1. Prepare the Quota Database

Create a dedicated Supabase project containing no unrelated
or private data.

For a new installation, run the contents of:

```text
database/quota_schema.sql
```

in the Supabase SQL editor.

The schema provides:

- Pseudonymous account counters.
- Shared daily counters.
- Overall attempt counters.
- Restricted database access.
- Atomic quota reservations using database locks.

For an existing healthy deployment, the same quota database can
be reused for the additional career tools.

Do not reset existing usage counters when introducing a new tool.

Privately record the project URL and server-only secret key.

Never commit or publicly share the database secret.

If the Supabase project is unavailable or paused, restore its
availability and verify its health before enabling live workflows.

## 2. Configure Google Authentication

Configure a Google OAuth client with the appropriate redirect URIs.

For the default local development port:

```text
http://localhost:8501/oauth2callback
```

For the public deployment:

```text
https://ramil-job-match-demo.streamlit.app/oauth2callback
```

Use the owner's Google test account during initial testing.

The application requests standard identity information and does
not require access to Google Drive or Gmail.

## 3. Generate Independent Secrets

For new installations, generate two independent random values:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Run this command separately for each value.

Use one for the authentication cookie secret and the other for
the pseudonymous user hashing salt.

Existing deployments should retain their configured hashing salt
unless a deliberate security migration is necessary.

Changing the hashing salt changes the derived account identifiers
and may prevent existing per-account counters from being recognized.

## 4. Prepare Local Configuration

For a new local installation only:

```bash
cp .streamlit/secrets.example.toml .streamlit/secrets.toml
```

Fill the ignored secrets file privately.

Do not overwrite an existing working configuration.

Use the local authentication redirect URI when testing locally.

Confirm that Git ignores the real credentials file:

```bash
git check-ignore -v .streamlit/secrets.toml
```

Keep live feature flags disabled during offline testing.

## 5. Verify the Application Locally

Run:

```bash
python -m pytest -q
```

The Phase 9 integration milestone contains 341 passing automated tests.

Start the portfolio:

```bash
python -m streamlit run portfolio_app.py
```

Verify the following:

- All three main workspaces are accessible.
- All four implemented career tools can be selected.
- Fictional examples display without authentication.
- Offline quality evaluations display.
- Interview questions and STAR frameworks are readable.
- Report downloads function correctly.
- Disabled features do not display live submission forms.
- Missing authentication or unavailable quota storage prevents
  live AI requests.

Check the interface at desktop and narrow browser widths.

Verify keyboard navigation, document input controls,
and downloadable report accessibility.

These checks do not require paid API calls.

## 6. Deploy the Updated Application

Merge the verified development branch into the deployment branch.

Allow Streamlit Community Cloud to deploy the updated code.

Keep existing working credentials and live feature settings.

New features should remain disabled until their safeguards
have been reviewed.

Verify the public fictional examples and downloads before
enabling additional live functionality.

## 7. Enable Individual Live Features

After configuration and safeguards have been verified, enable
only the workflows intended for public use.

The following is an example configuration enabling all four
implemented tools:

```toml
ENABLE_PUBLIC_OPENAI_ANALYSIS = "true"
ENABLE_PUBLIC_RESUME_OPTIMIZATION = "true"
ENABLE_PUBLIC_COVER_LETTER_GENERATION = "true"
ENABLE_PUBLIC_INTERVIEW_PREPARATION = "true"
```

This example is not a recommendation to enable every tool
simultaneously.

Enable only the features appropriate for the available
OpenAI budget and operational requirements.

These settings belong in server-side Streamlit secrets.

Feature flags must be placed at the TOML root level, not inside
the `[auth]` section.

Enabling a feature does not itself initiate AI generation.

A valid submitted workflow may consume OpenAI credits.

## 8. Optional Live Acceptance Testing

When the owner authorizes API usage:

1. Sign in using the verified test account.
2. Confirm the available shared quota.
3. Submit empty inputs and verify that no attempt is consumed.
4. Verify document extraction without generation.
5. Submit one fictional live request.
6. Confirm the expected decrement in shared account allowance.
7. Review the generated result and supporting evidence.
8. Verify the downloadable documents.
9. Inspect Supabase counters and OpenAI usage.

For interview preparation, additionally verify:

- Exactly six questions are generated.
- The required interview category distribution is preserved.
- Experience-based answers contain supporting resume excerpts.
- Conceptual answers do not claim undocumented experience.
- STAR frameworks do not introduce unsupported details.
- Skill-gap questions distinguish missing evidence
  from confirmed lack of experience.

A successful offline demonstration does not establish that the
live provider workflow has been tested end to end.

Avoid unnecessary paid requests.

## 9. Cover Letter Exports

The Cover Letter Generator provides:

- A preview of the generated letter.
- Supporting resume excerpts.
- Separate review notes.
- PDF download.
- Word (DOCX) download.
- Markdown download.

The downloaded letter excludes internal review notes and
supporting evidence.

An optional applicant-name field is applied locally and does not
initiate a new AI request.

The PDF exporter targets a single page. Word pagination may vary,
and some characters may require a different export format.

Users must review the letter before submitting it.

## 10. Interview Preparation Assistant

The Interview Preparation Assistant generates a structured
preparation guide containing six personalized questions:

- Two technical questions.
- Two behavioral questions.
- One HR and motivation question.
- One skill-gap clarification question.

### Answer Modes

The assistant distinguishes three answer modes:

1. Experience-based answers use documented resume evidence.
2. Conceptual answers demonstrate technical understanding
   without claiming undocumented professional experience.
3. Clarification-based answers help candidates identify
   and prepare missing personal or professional details.

### STAR Framework

Experience-based behavioral answers may contain a STAR framework:

- Situation
- Task
- Action
- Result

The assistant is instructed to omit the framework when
the available resume evidence is insufficient.

The validation layer checks the report structure, supporting
resume excerpts, answer-mode constraints, category distribution,
duplicate questions, and certain unsupported numerical claims.

These checks cannot guarantee the factual or semantic accuracy
of every generated statement.

### Interview Preparation Interface

The interface provides:

- Overall preparation guidance.
- Personalized interview questions.
- Explanations of why questions may be asked.
- Suggested answers.
- Supporting resume excerpts.
- STAR frameworks where appropriate.
- Individual preparation tips.
- Overall preparation recommendations.

### Interview Report Exports

Users can download:

- Professional multipage PDF reports.
- Editable Word (DOCX) reports.
- Portable Markdown reports.

All three formats use the same structured report content.

Reports include questions, suggested answers, STAR frameworks,
supporting evidence, preparation tips, and recommendations.

If the PDF font cannot display particular characters,
Word and Markdown exports remain alternative formats.

### Fictional Demonstration

The manually authored example includes seven offline quality checks.

It requires no Google sign-in or OpenAI API calls.

The checks evaluate the fictional scenario and do not establish
the general accuracy of the AI model.

### Protected Live Workflow

Live interview preparation is disabled by default.

It requires both of the following settings to be enabled:

```toml
ENABLE_PUBLIC_OPENAI_ANALYSIS = "true"
ENABLE_PUBLIC_INTERVIEW_PREPARATION = "true"
```

All live requests share the existing persistent account,
daily, and overall usage limits.

The workflow performs safety screening and one constrained
generation request without automatic generation retries.

Generated interview answers require human verification.

The tool does not guarantee interview success.

## 11. Stored Data and Privacy

The quota database stores:

- Salted pseudonymous account identifiers.
- Per-account attempt counts.
- Shared daily attempt counts.
- Overall attempt counts.
- Counter timestamps.

The application does not store resumes, job descriptions,
generated public reports, or Google email addresses in the
quota database.

Uploaded documents are processed in memory.

Generated public reports remain in the active session.

Submitted text is sent to OpenAI during live processing and
remains subject to the provider's data-handling terms.

Users should submit only fictional or carefully redacted
information.

## 12. Cost Controls

All public career tools share the same persistent usage allowance.

Every accepted submission reserves an attempt before any OpenAI
request.

Fictional demonstrations and local document downloads do not
consume an AI attempt.

Application quotas limit the number of permitted workflows,
but they do not guarantee an exact monetary spending ceiling.

Monitor OpenAI usage and available credits.

Do not assume that each newly implemented tool receives
a separate account allowance.

## Emergency Stop

Disable the master public AI setting:

```toml
ENABLE_PUBLIC_OPENAI_ANALYSIS = "false"
```

Optionally disable the additional feature flags:

```toml
ENABLE_PUBLIC_RESUME_OPTIMIZATION = "false"
ENABLE_PUBLIC_COVER_LETTER_GENERATION = "false"
ENABLE_PUBLIC_INTERVIEW_PREPARATION = "false"
```

Verify that new live submissions are unavailable while fictional
examples remain accessible.

Previously initiated requests may still complete.

If a credential has been exposed, disable affected workflows
and revoke and replace the exposed credential.