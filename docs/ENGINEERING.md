# Engineering notes

## Architecture and data flow

`web/src/main.tsx` collects one request, selected role/domain and optional redaction edits. It sends the draft to `POST /api/analyze`. The FastAPI route validates the Pydantic `Draft`, optionally calls the OpenAI adapter only when the user opted in, then calls the deterministic `briefready.engine.analyze()` pipeline. AI candidates are not trusted as requirements: the engine validates exact source offsets, quote equality, explicit local wording, negation, uncertainty and overlap before use.

The local engine uses English regex/vocabulary rules for deliverables, functions, dates, money, responsibility, constraints and acceptance criteria. Each request evidence item stores a source identifier, exact quotation, and zero-based Unicode code-point offsets with an exclusive end. The React source view uses `Array.from()` so those offsets still align when the original includes emoji or other astral Unicode characters. Missing template fields have no fabricated source quote.

Client answers and reviewer changes are appended to a `Draft.changes` stream. A client answer is recorded separately from the immutable request, associated with a requirement key and attributed to the source entered by the reviewer. User edits remain unclear until explicit verification; conflicts cannot be cleared by merely editing or self-verifying. Any changed analysis is recomputed before the reviewer saves another version.

## Classification, questions and checklist

- Extracted request items are Confirmed or Unclear; absent applicable fields are Missing.
- Negative statements may be confirmed as exclusions but are never included in the positive deliverables checklist.
- Vague, tentative, comparative and time-sensitive wording is marked Unclear by configured patterns.
- Questions are created for every non-confirmed field. They are ordered by critical blocker, descending impact × likelihood risk, dependency rank, and stable insertion order.
- When exact duplicate question wording occurs, the engine adds requirement-specific context. It does not merge separate requirement identities into a single multi-requirement question.
- Only confirmed, positive deliverables appear in the checklist. Edits clear the associated checked state.
- Approval is permitted only when no required questions remain and at least one deliverable is confirmed. Role/domain advice is generated only after approval and is not included as confirmed scope.

## Readiness and risk

For each applicable category `g`, compute `weight(g) × confirmed(g) / total(g)`. Sum those values, divide by the sum of weights for categories present, multiply by 100, and round to an integer:

`score = round(100 × Σ(weight × confirmed / total) / Σ(weight))`

Weights are Objective 15, Scope 25, Functionality 20, Deadline/Budget 15, Responsibilities 10 and Acceptance 15. The score is a weighted requirement-confirmation measure, not project completion or a probability of success. Missing and unclear fields do not count as confirmed. Approval has an additional hard gate.

Each field has configured impact and likelihood on a 1–3 scale; risk is their product. Severity is Low for 1–2, Medium for 3–4, High for 6–9, with critical fields promoted to High. Conflict items use the highest configured impact/likelihood. These are expert-authored design assumptions, not empirically calibrated measurements.

## Persistence

SQL mode uses SQLAlchemy entities in `briefready/storage.py`: `Project`, `Revision`, `Source` and `Requirement`. A revision stores its full draft snapshot and derived unresolved questions/checklist/confirmed keys. Sources and requirement evidence are also persisted as JSON-backed snapshot fields. SQL mode supports SQLite by default and PostgreSQL via `DATABASE_URL`; Alembic migrations are in `migrations/`. SQL project routes require `X-Brief-Session`, a random 64-hex browser token whose SHA-256 digest is stored as the owner key. Records are lazily pruned after 30 days.

Browser mode uses IndexedDB in `web/src/data.ts` for project metadata and draft versions. The current public Vercel deployment reports `browser: true` and `ai: false` through `/api/config` (checked 2026-12-20). Its persistence is local to the browser profile; it is not hosted PostgreSQL or cross-device storage.

## AI adapter

`briefready/ai.py` calls OpenAI Chat Completions only after explicit consent and only when server-side `OPENAI_API_KEY` exists. The default model is `gpt-4.1-mini`, configurable using `OPENAI_MODEL`. It requests strict JSON-schema output for at most 25 candidates, uses a 9-second HTTP timeout, retries once, and returns to deterministic rules on unavailable keys, provider errors, malformed output or schema failures. The request text is not logged by this module. The adapter does not have tools or direct database access.

The current public deployment reports AI disabled. Local tests mock timeout, provider error and malformed response behavior; no live provider call was made for this completion. A key is optional and must never be exposed as a frontend variable.

## HTTP API

| Method and route | Purpose |
|---|---|
| `GET /api/config` | Returns roles, domains, AI-availability and browser-storage flags. |
| `POST /api/analyze` | Stateless analysis of `{draft, consent}`; returns analysis, candidates and fallback message. |
| `GET /api/projects` | Lists SQL projects owned by the session token. |
| `POST /api/projects` | Creates and persists a new SQL project/revision. |
| `GET /api/projects/{pid}?version=N` | Loads a selected SQL project revision. |
| `DELETE /api/projects/{pid}` | Deletes an owner-scoped project and cascaded revisions. |
| `POST /api/projects/{pid}/versions` | Saves a new immutable-text revision with optimistic version checking. |
| `POST /api/projects/{pid}/analyze` | Recomputes a saved draft. |
| `PATCH /api/projects/{pid}/requirements/{key}` | Appends a reviewer change to a saved project. |
| `POST /api/projects/{pid}/answers` | Appends an attributed client answer to a saved project. |
| `POST /api/projects/{pid}/review?version=N` | Approves a ready saved project; version is a query parameter. |

The React UI submits analysis and stages changes through `POST /api/analyze`; it saves complete versions through the repository abstraction. In browser mode, the repository implements list/read/save/delete in IndexedDB. The SQL mutation routes for answers, requirements and review exist, but the current frontend does not call those routes directly.

## Security and operations

API middleware checks JSON content type, request size, and a process-local rate limit; sets cache-control and security headers; and has a custom request-validation response. There is no CORS middleware, dedicated health endpoint, authentication account system, structured application logger, or shared multi-instance rate limiter. Same-origin deployment is the documented setup. Browser SQL tokens are bearer capabilities without recovery. Operators must configure TLS, least-privilege DB credentials, infrastructure logs, backups and provider policies.

## Validation and known limits

`tests/test_review.py` exercises synthetic requirement cases, exact evidence, rules, scoring, answer replay, owner isolation, optimistic version conflicts, retention, and mocked AI failure. `tests/browser.py` covers the main browser workflow and responsive widths; `tests/accessibility.py` checks the intake and five review tabs using axe-core. Results are reported in `output/TEST_REPORT.md`; test outcomes do not establish extraction accuracy for real customer requests.

The rules are English-focused and can miss indirect wording, novel terminology, complex negation, alternatives, contextual dates, multiple currencies and release boundaries. Human review remains necessary. The original Round 1 proposal PDF was not present in the repository or public repository tree during this audit, so proposal wording and prior template provenance cannot be independently checked.
