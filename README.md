# BriefReady

**Team:** Claude's Plan

[Open the working application](https://briefreadyclaudesplan.vercel.app/) · [Public source repository](https://github.com/mishraniharika/BriefReady)

BriefReady turns one client request into a reviewable project brief. It identifies stated requirements, uncertainty and missing decisions; links extracted items to exact source text; prioritizes questions by risk; and produces a confirmed-deliverables checklist and readiness score. Reviewers can edit and verify requirements, record attributed client answers, save versions and approve a resolved brief to unlock role/domain guidance.

The public Vercel instance was checked on 2026-12-20. Its `/api/config` reported browser storage enabled and AI disabled. Saved projects on that deployment use browser IndexedDB, not hosted PostgreSQL. The application remains usable without an AI credential.

## Features

- Paste one request up to 6,000 characters or add multiple attributed follow-up messages and plain-text `.txt`/`.md` uploads; preview suggested redactions and apply only after confirmation.
- Analyze deterministically with local Python rules; classify requirements as Confirmed, Unclear or Missing, and track requirement changes (`supersedes`, `contradiction`, `unclear_revision`, `new`) across messages with reviewer conflict resolution.
- Inspect exact Unicode character spans, attributed client-answer evidence, and requirement dependencies (`critical_blockers`, `deferrable_items`) with non-mutating what-if scope simulations.
- Create time-limited, single-use client clarification links (`POST /api/projects/{pid}/links`, `GET/POST /api/clarify/{token}`) using SHA-256 hashed tokens, compare brief versions, and record versioned approvals (automatically invalidated on subsequent edits).
- Identify vague, tentative, conflicting, negative and missing requirements.
- Generate risk-prioritized clarification questions and a confirmed-only checklist.
- Edit and verify extracted requirements without converting an unverified edit into a client commitment.
- Recompute readiness after answers; save, reopen, version and delete projects.
- Copy or download the project brief, checklist and questions independently.
- Optionally request OpenAI extraction with explicit user consent when a server-side key is configured.

## Technology and architecture

- Frontend: React 19, TypeScript, Vite, Tailwind CSS, Lucide.
- Backend: FastAPI, Pydantic, Uvicorn.
- Analysis: deterministic Python rules in `briefready/engine.py`; optional OpenAI adapter in `briefready/ai.py`.
- Persistence: SQLAlchemy 2 and Alembic with SQLite by default, PostgreSQL supported via `DATABASE_URL`, and IndexedDB for browser storage.
- Tests: pytest, Vitest, Playwright, axe-core.

The React app sends drafts to `POST /api/analyze`. The API optionally adds consented AI candidates, validates evidence against the original text, and runs the same local analysis pipeline. SQL mode stores owner-scoped project/revision snapshots. The browser repository stores versions in IndexedDB. Role and domain guidance is unlocked only after the user approves a ready brief.

## Requirements

- Python 3.12
- Node.js 22.12+ or 24, npm

## Install and run locally

From the repository root:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
cd web
npm ci
npm run build
cd ..
alembic upgrade head
uvicorn api.index:app --host 127.0.0.1 --port 8100 --no-access-log
```

Open http://127.0.0.1:8100. For UI development, leave the API on port 8100 and run `npm run dev` from `web`; Vite proxies `/api` to the backend. The backend creates SQLite tables on startup for local convenience; Alembic is the versioned schema path.

## Environment configuration

The application reads process environment variables; it does not automatically load `.env`. Use `.env.example` as a safe reference and export values in the launch environment. Never put secrets in frontend variables, browser storage, messages, or Git.

- Default local storage is `sqlite:///briefready.db`. For PostgreSQL, set a SQLAlchemy-compatible `DATABASE_URL` (for example `postgresql+psycopg://...`) and run `alembic upgrade head`. Use TLS, restricted credentials, backups and retention appropriate to the host.
- Set `BRIEF_STORAGE=browser` to use IndexedDB. This is the active mode on the current Vercel deployment because its filesystem is not durable across serverless instances. Browser data is isolated to the browser profile and can be lost when site data is cleared.
- To enable optional AI, set server-side `OPENAI_API_KEY`; `OPENAI_MODEL` defaults to `gpt-4.1-mini`. The UI shows the opt-in only when the API reports a key is configured. Without a key, deterministic analysis remains available. No key is required for local development or the public demo.
- Do not set `OPENAI_API_KEY` as a `VITE_*` variable or expose it to client code.

## Testing

```sh
python -m pytest -q
cd web
npm ci
npm test
npm run build
cd ..
python -m playwright install chromium
# Start the application in another terminal first.
python tests/browser.py
python tests/accessibility.py
```

## Deployment

The current public deployment is https://briefreadyclaudesplan.vercel.app/. `vercel.json` configures the Vite build and routes `/api/*` to `api/index.py`. Vercel mode uses IndexedDB for saved projects. The repository also includes a Dockerfile for a Python-capable host; configure a durable external PostgreSQL URL and apply Alembic migrations there. No deployment credentials are stored in the repository. This local work has not been pushed or redeployed.

## Known limitations

- Extraction is deterministic and English-oriented; indirect wording, novel terminology, complex negation, alternatives, contextual dates and multiple releases can be missed.
- The optional AI path depends on a valid server-side provider key and was not live-tested here; the current public deployment reports AI disabled.
- Risk impact/likelihood are design assumptions, not empirically calibrated.
- Questions are generated from templates. Repeated exact wording is disambiguated in context rather than consolidated into one multi-requirement question.
- SQL mode uses an anonymous browser token without account recovery; PostgreSQL service availability and production backups depend on deployment configuration.
- Browser persistence is profile-specific and is not shared across devices.
- No client portal, automated client contact, contract generation or external project management integration is included.

## Project structure

```text
api/                 FastAPI entry point and routes
briefready/          Analysis engine, templates, AI adapter, SQL storage
migrations/          Alembic migrations
web/src/             React application and browser persistence
tests/               Engine/API, browser and accessibility checks
output/              Generated audit, QA and submission deliverables
```

## AI and third-party disclosures

Runtime AI: optional OpenAI Chat Completions API, called only after explicit user consent and only when server configuration provides a key. The public deployment checked for this report has AI disabled. No model is used to train on submitted briefs.

Development assistance: this completion work used GitHub Copilot for repository inspection, regression tests and documentation. The existing Round 2 notes also disclose Codex assistance. Team members must verify the complete AI-tool disclosure and their individual contributions before submitting.

External libraries and frameworks are listed in `requirements.txt`, `requirements-dev.txt` and `web/package.json`. React, FastAPI, SQLAlchemy, Pydantic, Alembic, Vite, Vitest, pytest, Playwright, axe-core, Fontsource and Lucide are used. No original proposal PDF was present in the repository or public repository tree during this audit; prior authored templates/code beyond those dependencies could not be independently verified.
