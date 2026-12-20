# BriefReady Implementation Audit

> Historical baseline from before the Round 2 completion work. For current verification, see `output/FEATURE_COMPLETION_REPORT.md` and `output/TEST_REPORT.md`.

Audit date: 2026-12-20  
Repository: `/Users/pratyush/Projexx/BriefReady`  
Scope: source code, configuration, dependencies, tests, migrations, and deployment files. No application source files were modified.

## 1. Executive Summary

BriefReady is a React/Vite frontend with a FastAPI backend and a substantial, integrated local rule engine. The backend is real and functional in source terms, and it exposes typed analysis and versioned project APIs. The default database mode is SQLAlchemy-backed SQLite (`briefready.db`); PostgreSQL is supported through `DATABASE_URL`, while Vercel can switch the application to browser/IndexedDB storage.

The primary workflow is implemented: a client brief is accepted, analyzed locally, classified as confirmed/unclear/missing, linked to evidence offsets, converted into questions and risks, edited or clarified, scored, saved, and optionally reviewed. Optional OpenAI extraction is real but consent-gated and used only to supplement the local rules. It is not the core implementation.

The repository has no authentication/accounts. SQL mode uses a random 256-bit browser token sent as `X-Brief-Session`; the token is stored by the frontend in `localStorage`, and only its SHA-256 digest is used as the SQL owner key.

The most important gaps are: no CORS configuration or dedicated health endpoint; no structured application logging; no separate evidence/answer entities in SQL storage; no domain-template database entity or template-specific editing workflow; no explicit evidence-coverage score; no evidence retention for `verify` and `reset` histories beyond the change stream in the draft JSON; and no complete production backend verification. The local Python environment is Python 3.9, while the repository declares Python 3.12; the 3.9 environment could not collect the API tests because the source uses Python 3.10+ union syntax.

## 2. Repository Architecture

```text
BriefReady/
├── api/index.py                 FastAPI application, routes, guards, and static frontend mount
├── briefready/
│   ├── ai.py                    Consent-gated OpenAI extraction adapter
│   ├── engine.py                Rules, extraction, evidence, changes, scoring, and readiness
│   ├── storage.py               SQLAlchemy models and version/ownership operations
│   └── templates.py             Field catalogue, weights, domains, roles, and prompts
├── migrations/
│   ├── env.py                   Alembic environment
│   └── versions/...             Initial SQL schema
├── web/src/
│   ├── main.tsx                 React UI and workflows
│   ├── data.ts                  API client, browser repository, types, and rendering helpers
│   └── data.test.ts             Frontend unit tests
├── tests/
│   ├── test_review.py           Engine, AI fallback, API, and SQL tests
│   ├── browser.py               Playwright end-to-end script
│   ├── accessibility.py         axe-core accessibility script
│   └── cases.json               Synthetic evaluation cases
├── Dockerfile                   Combined frontend build plus FastAPI container
├── vercel.json                  Vercel frontend build and `/api/*` rewrite
├── .github/workflows/test.yml   CI integration workflow
├── .env.example                 Sample environment variable names
├── briefready.db                Existing local SQLite database
└── README.md / docs/            Operational and engineering documentation
```

Important runtime flow:

1. `web/src/main.tsx` submits a `Draft` to `POST /api/analyze`.
2. `api/index.py` optionally invokes `briefready.ai.extract_ai`.
3. `briefready.engine.analyze()` combines rule extraction, optional AI candidates, change replay, classification, question ranking, and scoring.
4. Saved SQL projects are created or versioned by `briefready.storage.save()` and stored in SQLAlchemy entities.
5. Browser-storage deployments use `web/src/data.ts:repository()` and IndexedDB instead of SQL routes.

## 3. Technology Stack

### Confirmed technologies in use

| Area | Technology | Evidence |
|---|---|---|
| Frontend | React 19, TypeScript | `web/package.json`, `web/src/main.tsx` |
| Build tooling | Vite 7, Tailwind CSS 4 | `web/package.json`, `web/vite.config.ts` |
| Backend | Python FastAPI, Pydantic 2 | `api/index.py`, `requirements.txt` |
| Server | Uvicorn | `README.md`, `Dockerfile`, requirements |
| Database | SQLAlchemy 2, SQLite default | `briefready/storage.py:75-82`, `briefready.db` |
| Database alternative | PostgreSQL with psycopg | `briefready/storage.py:75-76`, `requirements.txt` |
| Browser persistence | IndexedDB | `web/src/data.ts:repository()` |
| AI provider | OpenAI Chat Completions, consent-gated | `briefready/ai.py:28-69` |
| Schema migration | Alembic | `alembic.ini`, `migrations/` |
| Frontend testing | Vitest | `web/package.json`, `web/src/data.test.ts` |
| API/engine testing | pytest, FastAPI TestClient | `tests/test_review.py` |
| Browser testing | Playwright + axe-core | `tests/browser.py`, `tests/accessibility.py` |
| Deployment | Docker, Vercel, GitHub Actions | `Dockerfile`, `vercel.json`, `.github/workflows/test.yml` |

### Installed but unused dependencies

- No evidence was found that Tailwind utility packages beyond Vite integration are used outside normal CSS.
- Playwright is installed in the Python environment and in frontend dev dependencies, but Playwright execution is not verifiable in the current environment.
- No Supabase, MongoDB, ORM libraries other than SQLAlchemy, or AI SDK is declared.

### Planned technologies not found

- No Gemini/Anthropic integration.
- No Supabase client/server integration.
- No Redis/shared rate limiter.
- No authentication provider or account system.
- No dedicated queue, worker, or background job system.
- No separate search database or vector store.

### Technologies that could not be verified

- The availability of PostgreSQL in deployment.
- The actual Vercel serverless function runtime.
- External provider reachability and credentials.
- Production database migration/backup behavior.

## 4. Feature-by-Feature Audit

The status counts in the final section use every row in this table exactly once. A row can cover multiple closely related subfeatures.

| Feature | Status | File Location | Evidence | Missing Work |
|---|---|---|---|---|
| Backend application entry point | **IMPLEMENTED** | `api/index.py:14-26` | FastAPI app has lifespan startup and SQLite table creation. | No dedicated ASGI entry export beyond `app`; production command is external. |
| Backend framework | **IMPLEMENTED** | `api/index.py:1-15`, `requirements.txt` | FastAPI/Pydantic/Uvicorn are declared and imported. | None found for framework selection. |
| Server configuration | **IMPLEMENTED** | `Dockerfile:15-17`, `api/index.py:188-190` | Uvicorn host/port and static mount are configured. | CORS and shared production server configuration are absent. |
| Environment variable management | **IMPLEMENTED** | `briefready/storage.py:75-82`, `briefready/ai.py:28-32`, `.env.example` | Process environment variables are read for database, AI, and browser mode. | No typed settings system or startup validation of conflicting modes. |
| CORS configuration | **MISSING** | `api/index.py:47-84` | No `CORSMiddleware` or allowed-origin policy exists. | Add same-origin CORS policy only if a separate frontend host is required. |
| Request/response validation | **IMPLEMENTED** | `api/index.py:108-188`, `briefready/engine.py:22-49` | Pydantic models validate analysis, snapshots, and changes; custom request validation is handled. | Route-level database parameters are mostly strings; no OpenAPI schema exposure is enabled. |
| Error handling | **PARTIALLY IMPLEMENTED** | `api/index.py:84-96`, `api/index.py:137-188` | Custom validation 422, HTTP errors, JSON 415/413/429 are implemented. | No centralized logging or correlation IDs; storage integrity failures are narrow. |
| Structured logging | **MISSING** | Repository-wide search; `api/index.py` | Raw request/response logging is intentionally absent. | No operational application logs, redaction-safe warnings, or audit logger. |
| Health-check endpoint | **MISSING** | `api/index.py:101-188` | `/api/config` is reachable but is configuration, not a health check. | Add `/health` or `/api/health` with service/database readiness. |
| Dependency management | **IMPLEMENTED** | `requirements.txt`, `requirements-dev.txt`, `web/package.json` | Backend and frontend dependencies are pinned by ranges or lockfiles. | Venv currently uses Python 3.9 instead of documented 3.12. |
| Separation of concerns | **IMPLEMENTED** | `api/index.py`, `briefready/engine.py`, `briefready/storage.py`, `briefready/templates.py` | Routes, engine, storage, AI, and templates are separate modules. | Storage and route logic remain tightly coupled for owner/version checks. |
| New project creation | **IMPLEMENTED** | `api/index.py:137-140`, `briefready/storage.py:124-171` | SQL route creates a UUID project and initial revision. | Browser mode creates UUID locally instead. |
| Client brief/project description | **IMPLEMENTED** | `briefready/engine.py:22-49`, `api/index.py:108-114` | `Draft.text` accepts 1–6000 characters and null-byte checks. | No server-side semantic brief-specific validation beyond length/readability. |
| Input validation | **IMPLEMENTED** | `briefready/engine.py:22-49`, `api/index.py:84-96` | Pydantic and middleware validate fields, document size, JSON type, and role/domain names. | Text is not scanned for secrets before storage; only frontend preview redaction. |
| Unique project ID | **IMPLEMENTED** | `briefready/storage.py:158` | SQL mode uses `uuid.uuid4()`; browser mode uses `crypto.randomUUID()`. | No user-facing ID format beyond UUID. |
| Saving original client brief | **IMPLEMENTED** | `briefready/storage.py:147-171`, `briefready/storage.py:201-220` | Original text is in `Revision.draft` and `Source(kind="request")`; SQL immutability prevents text changes. | Browser save stores the draft directly in IndexedDB. |
| Retrieving projects | **IMPLEMENTED** | `api/index.py:132-145`, `briefready/storage.py:94-117` | Owner-scoped list/read routes and browser repository list/read exist. | No pagination or server search. |
| Updating project information | **PARTIALLY IMPLEMENTED** | `api/index.py:153-187`, `briefready/storage.py:124-171` | Versioned changes and answers append a new revision. Title/domain/role are updated during save. | No dedicated project metadata PATCH; only immutable text plus change stream. |
| Deleting projects | **IMPLEMENTED** | `api/index.py:147-150`, `briefready/storage.py:233-236` | SQL owner check plus cascade deletion; IndexedDB delete exists. | Browser delete removes live local record only. |
| Persistence between sessions | **PARTIALLY IMPLEMENTED** | `briefready/storage.py:75-82`, `web/src/data.ts:260-299` | SQL and IndexedDB modes both persist records. | Persistence mode depends on deployment env; SQL records need PostgreSQL for cross-instance production. |
| OpenAI provider integration | **PARTIALLY IMPLEMENTED** | `briefready/ai.py:28-69` | Real OpenAI HTTP call is made only with consent and API key. | Local environment/API reachability and provider account quota are unverified. |
| AI prompt management | **IMPLEMENTED** | `briefready/ai.py:34-59` | Fixed system prompt, domain, source text, and strict JSON schema are present. | No prompt version registry or external prompt configuration. |
| Requirement extraction | **PARTIALLY IMPLEMENTED** | `briefready/engine.py:205-444`, `briefready/engine.py:735-826` | Local regex/rule extraction is substantial; optional AI candidates supplement it. | Extraction is heuristic and English-oriented, with documented limits. |
| Structured JSON output | **IMPLEMENTED** | `briefready/ai.py:19-24`, `briefready/ai.py:51-59` | Pydantic `Extraction` and `response_format` JSON schema are used. | OpenAI API response structure remains provider-dependent. |
| Extracted requirement validation | **IMPLEMENTED** | `briefready/engine.py:444-443?` plus exact-span logic | AI candidates are rechecked for exact offsets and local semantic rules. | No general entailment model. |
| Malformed AI response handling | **IMPLEMENTED** | `briefready/ai.py:60-70` | Pydantic/JSON errors trigger a retry and then local fallback. | HTTP status parsing and malformed body handling are provider-error limited. |
| AI timeout/API failure handling | **IMPLEMENTED** | `briefready/ai.py:60-70` | 9-second timeout and one retry are implemented. | No exponential backoff, cancellation, circuit breaker, or spending budget. |
| AI/routing separation | **IMPLEMENTED** | `api/index.py:116-129`, `briefready/ai.py:24-69` | Route only calls `extract_ai`; provider logic is in a service module. | AI call is only on initial analysis, not on saved/answer recomputation. |
| CONFIRMED/UNCLEAR/MISSING classification | **IMPLEMENTED** | `briefready/engine.py:205-444`, `briefready/engine.py:735-826` | Extracted text is confirmed/unclear, and absent template fields become missing. | Classification quality depends on regex and heuristics. |
| Classification pipeline integration | **IMPLEMENTED** | `api/index.py:116-129`, `briefready/engine.py:735-826` | Initial analysis and every recomputation use the same `analyze(d)` pipeline. | No external ML model pipeline. |
| Original brief retained | **IMPLEMENTED** | `briefready/storage.py:201-220`, `briefready/engine.py:22-49` | Draft text and `Source(kind="request")` retain the original request. | Browser storage retains original in its draft versions. |
| Evidence linked to requirements | **IMPLEMENTED** | `briefready/engine.py:205-444`, `briefready/engine.py:735-826` | Every extracted item carries evidence objects; missing items intentionally carry no evidence. | User edits add separate client/verified evidence objects. |
| Exact supporting quotations | **IMPLEMENTED** | `briefready/engine.py:217-244` | Evidence stores `source`, `quote`, `start`, and exclusive `end`. | Existing tests require quote slices match source text. |
| Quote existence verification | **IMPLEMENTED** | `briefready/engine.py:444-475`, `tests/test_review.py:74-90` | `exact(text,a,b,q)` is required before AI evidence can be added. | Rule extraction verifies text slices through construction, but is not a separate audit layer. |
| Unsupported AI claims blocked | **IMPLEMENTED** | `briefready/engine.py:444-475`, `tests/test_review.py:74-90` | AI candidates are discarded unless exact, local, verbatim, explicit, and semantically valid. | Unsupported claims may still appear as missing/template questions. |
| Evidence-backed vs inferred distinction | **PARTIALLY IMPLEMENTED** | `briefready/engine.py:735-826`, `web/src/data.ts:29-53` | `origin`, evidence source, and request/template origin distinguish sources. | No formal confidence value or separate provenance type for rule-vs-AI-vs-template inference. |
| Evidence tracked per requirement | **IMPLEMENTED** | `briefready/storage.py:46-53`, `briefready/storage.py:206-220` | Requirement JSON stores evidence and question data per revision. | Evidence for each requirement is snapshot-like and not a separate normalized entity. |
| Vague requirement detection | **IMPLEMENTED** | `briefready/engine.py:77-96`, `briefready/engine.py:572-615` | `VAGUE` patterns detect style, simplicity, speed, time, cost, and scope wording. | English patterns only; indirect or new jargon can be missed. |
| Ambiguity detection | **IMPLEMENTED** | `briefready/engine.py:205-444` | Conditional, uncertain, negated, and question-language context marks items unclear. | Detection is conservative heuristic rather than semantic entailment. |
| Contradiction detection | **IMPLEMENTED** | `briefready/engine.py:205-235`, `briefready/engine.py:444-475` | Repeated/negative or exclusive statements set `conflict=True` and clear/mark items unclear. | Contradictions outside known categories or platform families may be missed. |
| Incomplete specification detection | **IMPLEMENTED** | `briefready/engine.py:735-826` | Domain and base field templates create missing items. | It cannot infer every possible requirement outside catalogue fields. |
| Unclear requirement explanations | **IMPLEMENTED** | `briefready/templates.py:117-413`, `briefready/engine.py:735-826` | Every missing/unclear item includes `reason` and `consequence`. | Explanations are template text and not dynamically generated. |
| Additional information suggestions | **IMPLEMENTED** | `briefready/templates.py:117-413`, `briefready/engine.py:735-826` | Field-specific `ask` and domain/role prompts are generated. | Suggestions are not generated by AI. |
| Domain-specific reusable templates | **IMPLEMENTED** | `briefready/templates.py:413-478`, `briefready/engine.py:735-826` | Seven domains contain field lists and domain-specific advice. | Templates are Python constants, not database entities or admin-managed content. |
| Web development template coverage | **PARTIALLY IMPLEMENTED** | `briefready/templates.py:413-443`, `briefready/engine.py:79-95` | Platform, performance, security, hosting/deployment/API patterns, SEO, and analytics exist. | Hosting/domain/maintenance are not complete dedicated fields; authentication is represented by general login/payment fields. |
| Mobile application template coverage | **PARTIALLY IMPLEMENTED** | `briefready/templates.py:413-443`, `briefready/engine.py:79-95` | Platform detection covers Android/iOS and app patterns exist. | Push, offline, app distribution, and store release fields are mostly missing or generic. |
| E-commerce template coverage | **PARTIALLY IMPLEMENTED** | `briefready/templates.py:413-443`, `briefready/engine.py:79-95` | Catalogue, cart, payment, checkout, search, shipping, returns, inventory and refund vocabulary exist. | No dedicated reusable e-commerce template entity or complete shipping/refund/inventory field set. |
| Domain-template field completeness | **IMPLEMENTED** | `briefready/templates.py:413-478` | Base and domain fields cover objective, scope, functionality, deadline, budget, responsibilities, acceptance, and role/domain additions. | It is broad, not a special e-commerce/mobile/web template hierarchy. |
| Requirement completeness scoring | **IMPLEMENTED** | `briefready/engine.py:954-979` | Weighted category score is calculated from confirmed/total applicable items. | Missing requirements are only template fields; coverage is not human-calibrated. |
| Requirement clarity scoring | **PARTIALLY IMPLEMENTED** | `briefready/engine.py:954-979` | Confirmed items count toward readiness, while unclear/missing do not. | No separate clarity-only metric or displayed clarity score. |
| Evidence coverage scoring | **MISSING** | `briefready/engine.py:954-979` | No metric distinguishes evidence coverage independently. | Add explicit evidence coverage score and formula. |
| Overall readiness score | **IMPLEMENTED** | `briefready/engine.py:954-979` | Final score is rounded weighted completeness, returned in API/UI. | It measures decision confirmation, not work completion or external approval. |
| Risk identification | **IMPLEMENTED** | `briefready/templates.py:117-413`, `briefready/engine.py:835-895` | Field metadata supplies impact/likelihood/critical/dependency data. | Risk values are static design assumptions. |
| Risk categorization and prioritization | **IMPLEMENTED** | `briefready/engine.py:835-895` | Low/Medium/High severity and blocker flags are derived; questions sort by blocker/risk/dependency/order. | No persistent risk register separate from requirements. |
| Explanation of risk scores | **IMPLEMENTED** | `briefready/engine.py:835-895`, `briefready/templates.py:117-413` | `consequence`, `risk`, `impact`, `likelihood`, and severity are calculated and displayed. | Formula is not explained in every UI detail, but backend formula is documented. |
| Readiness formula and weights | **IMPLEMENTED** | `briefready/templates.py:4-11`, `briefready/engine.py:954-979` | `Objective 15, Scope 25, Functionality 20, Deadline & budget 15, Responsibilities 10, Acceptance 15`; confirmed fraction is weighted and normalized. | No formula for evidence coverage or confidence. |
| Clarification question generation | **IMPLEMENTED** | `briefready/engine.py:735-895` | Missing/unclear items produce questions. | AI is not used to rewrite or expand questions. |
| Missing/unclear question targeting | **IMPLEMENTED** | `briefready/engine.py:835-895` | Only non-confirmed items are inserted into questions. | `Confirmed` items with a conflict are non-confirmed and excluded until resolved. |
| Question prioritization | **IMPLEMENTED** | `briefready/engine.py:835-895` | Sort order is blocker, descending risk, dependency, extraction order. | Priority values are static. |
| Duplicate question removal | **PARTIALLY IMPLEMENTED** | `briefready/engine.py:835-895` | Duplicate `ask` strings are renamed with item context. | It does not semantically deduplicate; only exact prompt text is checked. |
| Manual question editing | **IMPLEMENTED** | `api/index.py:168-187`, `briefready/engine.py:810-830`, `web/src/main.tsx:1775-1838` | `question` change kind updates `ask` and is replayed. | Saving alone uses versioned SQL/browser data; no separate question editor entity. |
| Saving clarification questions | **IMPLEMENTED** | `briefready/storage.py:183-220` | `unresolved` JSON and requirement `question` JSON are stored per revision. | Questions are derived/recomputed and not a separate CRUD entity. |
| Capturing client answers | **IMPLEMENTED** | `api/index.py:169-187`, `briefready/engine.py:810-830`, `web/src/main.tsx:1775-1838` | `Change(kind="client")` stores answer text/source and recomputes status. | No independent answer table or client identity verification. |
| Associating answers with requirements | **IMPLEMENTED** | `briefready/engine.py:810-830`, `web/src/data.ts:405-417` | Answer/change uses `key` and appends evidence source `Client · <source>`. | Keyed association is draft JSON, not normalized SQL rows. |
| Re-evaluate readiness after answers | **IMPLEMENTED** | `api/index.py:168-187`, `web/src/main.tsx:373-417` | Change replay calls `analyze(d)` and returns a new score/version. | The SQL route does not expose a separate answer endpoint outside `/projects/{id}/answers`. |
| Project SQL entity | **IMPLEMENTED** | `briefready/storage.py:29-38`, `migrations/versions/...:27-61` | Project fields and CRUD methods exist. | 30-day lazy pruning is implemented, with no durable archive. |
| Source/original brief SQL entity | **PARTIALLY IMPLEMENTED** | `briefready/storage.py:55-61`, `briefready/storage.py:201-220` | `sources` stores original request and change sources per revision. | No source offset normalization or independent source-table operations; body is JSON. |
| Requirement SQL entity | **PARTIALLY IMPLEMENTED** | `briefready/storage.py:46-53`, `briefready/storage.py:206-220` | Requirement rows are written for every analyzed item per revision. | Read/list/load routes return only the draft JSON, not independent requirement rows. |
| Evidence SQL entity | **PARTIALLY IMPLEMENTED** | `briefready/storage.py:46-53`, `briefready/storage.py:206-220` | Evidence is stored inside `Requirement.evidence` JSON. | No normalized Evidence entity or integrity verifier. |
| Question SQL entity | **PARTIALLY IMPLEMENTED** | `briefready/storage.py:46-53`, `briefready/storage.py:183-220` | Questions are stored in revision JSON and requirement JSON. | No independent question/answer CRUD entities or answer table. |
| Answer SQL entity | **PARTIALLY IMPLEMENTED** | `briefready/storage.py:201-220` | Answers are stored in `Draft.changes` JSON and source records. | No answer entity or per-answer requirements mapping. |
| Brief version SQL entity | **IMPLEMENTED** | `briefready/storage.py:40-44`, `briefready/storage.py:124-171` | Immutable-by-text revisions contain draft, unresolved, checklist, and confirmed data. | No dedicated versions listing endpoint. |
| Domain template SQL entity | **MISSING** | `briefready/templates.py:413-478` | Templates are Python constants. | No database entity, migration, or template-management CRUD. |
| SQL persistence integration | **IMPLEMENTED** | `briefready/storage.py:75-82`, `briefready/storage.py:94-236` | SQL mode uses SQLAlchemy sessions and owner checks. | Live external PostgreSQL/Supabase is unverified. |
| Browser persistence integration | **IMPLEMENTED** | `web/src/data.ts:260-299` | IndexedDB repository implements list/read/save/delete and version retention. | Browser data is profile-specific and has no account recovery. |
| Actual API suite | **PARTIALLY IMPLEMENTED** | `api/index.py:101-188` | One config, analyze, project CRUD, version, answer/change, review, and saved-analyze route set exists. | No top-level `/projects/{id}/versions` GET, `/projects` PATCH, `/answers`, or `/review` endpoint. |
| Frontend-real backend calls | **IMPLEMENTED** | `web/src/data.ts:215-232`, `web/src/main.tsx:320-417` | Config, analysis, and repository calls use `/api`. | Browser mode intentionally bypasses SQL APIs. |
| Loading states | **IMPLEMENTED** | `web/src/main.tsx:261-267`, `web/src/main.tsx:790-798` | Busy state, disabled buttons, and spinner text are present. | No progress percentages or cancellation. |
| Error states | **IMPLEMENTED** | `web/src/main.tsx:320-333`, `web/src/main.tsx:393-402`, `web/src/data.ts:215-232` | API errors become visible alerts and service unavailable messages. | No retry UI or typed error codes. |
| Mock/simulated runtime data | **MOCK / SIMULATED** | `web/src/main.tsx:57-69`, `web/src/data.ts:73-120` | Example briefs and fallback config are static UI data. | Static examples are not backend results; only fallback config is replaced on successful `/api/config`. |
| Unsaved local component state | **PARTIALLY IMPLEMENTED** | `web/src/main.tsx:245-267`, `web/src/main.tsx:373-417` | Unsaved draft, tabs, filters, modal values, and checklist state are local React state. | This is intentional until explicit save; before saving there is no recovery after reload. |
| Python unit/engine tests | **IMPLEMENTED** | `tests/test_review.py` | Test module covers 40 synthetic cases plus extraction, scoring, provenance, conflicts, and storage. | Execution failed in available Python 3.9 environment due syntax incompatibility. |
| Python API tests | **PARTIALLY IMPLEMENTED** | `tests/test_review.py:139-220` | FastAPI TestClient, storage isolation, owner, version, answer, and deletion tests exist. | API test collection could not run under available Python 3.9. |
| AI service tests | **PARTIALLY IMPLEMENTED** | `tests/test_review.py:74-90` | Timeout, malformed response, candidate span, and fallback behavior are tested with mocks. | Live provider integration is not tested. |
| Database tests | **PARTIALLY IMPLEMENTED** | `tests/test_review.py:139-220` | Temporary SQLite storage and owner/version/cascade behavior are tested. | PostgreSQL integration is not tested. |
| Frontend unit tests | **IMPLEMENTED** | `web/src/data.test.ts`, `npm test` | Six Vitest tests passed in this audit. | Tests cover formatting/redaction only, not full UI state. |
| Frontend integration tests | **UNVERIFIED** | `web/src/data.test.ts` | No Vitest integration test mocks repository/API behavior. | `/api` integration is only covered by browser scripts and source inspection. |
| End-to-end tests | **UNVERIFIED** | `tests/browser.py` | Comprehensive Playwright script exists for intake through deletion. | Script execution could not be performed; it depends on a running compatible backend. |
| Environment configuration example | **IMPLEMENTED** | `.env.example` | Database, OpenAI, model, and browser mode variables are documented. | No Docker env file or checked-in production secrets; no secrets should be committed. |
| Docker deployment | **IMPLEMENTED** | `Dockerfile` | Multi-stage frontend build and Python 3.12 Uvicorn container are configured. | Container behavior and database migration in the target host are unverified. |
| Production platform configuration | **PARTIALLY IMPLEMENTED** | `vercel.json`, `.github/workflows/test.yml` | Vercel build/rewrite and GitHub Actions CI are configured. | CI only runs future mirror; Vercel persistent SQL requires external PostgreSQL and environment setup. |

## 5. Backend API Inventory

| Method | Actual route | Purpose | Request schema | Response schema | Storage/business logic | Frontend status |
|---|---|---|---|---|---|---|
| GET | `/api/config` | Return roles, domains, AI availability, and browser mode | None | `{roles,domains,ai,browser}` | `briefready.engine` constants; `store.BROWSER` | **Integrated** |
| POST | `/api/analyze` | Stateless initial or unsaved analysis | `{draft: Draft, consent?: boolean}` | `{result: Analysis,candidates,message}` | Optional `extract_ai`; always `analyze` | **Integrated** |
| GET | `/api/projects` | List owner projects | Header token | `Meta[]` | SQL `listing(owner)` or browser repository bypass | **Integrated** |
| POST | `/api/projects` | Create project initial revision | `{draft: Draft, version?: number}` | Project `Meta` | SQL `save(owner,draft)` | **Integrated** |
| GET | `/api/projects/{pid}` | Read latest or requested version | Header token; optional `version` query | `{meta,draft}` | SQL `load(owner,pid,v)` | **Integrated** |
| DELETE | `/api/projects/{pid}` | Delete project and cascade versions | Header token | `{deleted:true}` | SQL owner check/cascade or browser delete | **Integrated** |
| POST | `/api/projects/{pid}/versions` | Save a new version/check conflict | `{draft: Draft, version: number}` | Project `Meta` | SQL optimistic version check | **Integrated** |
| POST | `/api/projects/{pid}/analyze` | Re-analyze a saved latest draft | Header token | `Analysis` | Loads draft then `analyze` | **Not called by current frontend** |
| PATCH | `/api/projects/{pid}/requirements/{key}` | Append a reviewed change | `{version,change: Change}` | Project `Meta` | Loads, validates key, appends change, recomputes, saves | **Equivalent browser calls use local analysis; SQL frontend currently bypasses saved-route after analysis** |
| POST | `/api/projects/{pid}/answers` | Append client answer/change | `{version,change: Change}` | Project `Meta` | Same change logic as requirement patch | **Frontend stages answers and saves drafts, but does not call this route** |
| POST | `/api/projects/{pid}/review?version=N` | Approve fully ready project | Header token, optional JSON body | Project `Meta` | Checks `ready`, sets approved, saves | **Frontend approves locally; does not call this route** |

### Missing expected endpoints

| Expected route | Status | Actual equivalent |
|---|---|---|
| `POST /projects` | **MISSING** exact route | Actual `/api/projects` |
| `POST /projects/{id}/analyze` | **MISSING** exact route | Actual `/api/projects/{pid}/analyze` |
| `GET /projects/{id}` | **MISSING** exact route | Actual `/api/projects/{pid}` |
| `GET /projects` | **MISSING** exact route | Actual `/api/projects` |
| `PATCH /requirements/{id}` | **MISSING** exact route | Actual `/api/projects/{pid}/requirements/{key}` |
| `POST /answers` | **MISSING** exact route | Actual `/api/projects/{pid}/answers` |
| `POST /review` | **MISSING** exact route | Actual `/api/projects/{pid}/review` |
| `GET /projects/{id}/versions` | **MISSING** | Frontend loads a version with `GET /api/projects/{pid}?version=N`; no server version list endpoint. |
| `DELETE /projects/{id}` | **MISSING** exact route | Actual `/api/projects/{pid}` |

## 6. Database Audit

The confirmed SQL database is SQLite in SQL mode; PostgreSQL is supported. Browser/IndexedDB mode is an alternate repository, not SQL/Supabase.

| Entity/equivalent | Schema location | Fields/relationship | Integration status |
|---|---|---|---|
| Projects | `briefready/storage.py:29-38`; migration | `id`, owner digest, updated, version, title, domain, role, score, approved; root of revisions | SQL create/list/load/update/delete implemented. |
| Brief revisions | `briefready/storage.py:40-44`; migration | `id=pid:version`, project FK cascade, created, draft JSON, template version, unresolved, checklist, confirmed | SQL create/load, optimistic versioning, browser versions implemented. |
| Sources | `briefready/storage.py:55-61`; migration | revision FK cascade, kind, body JSON | Original request and change sources are inserted, but no independent read CRUD. |
| Requirements | `briefready/storage.py:63-71`; migration | revision FK cascade, field key, status, details/evidence/question JSON | Written as snapshots; no independent route/repository reads. |
| Evidence | Requirement `evidence` JSON | Source, quote, Unicode offsets, change index | Real quote logic in the engine; normalized SQL entity missing. |
| Questions | Revision `unresolved`/requirement `question` JSON | Derived question text and requirement status | Real generation and change replay; independent CRUD missing. |
| Answers | `Draft.changes` JSON and Source JSON | Change key/kind/text/source | Real capture and recomputation; separate Answer entity missing. |
| Brief versions | `brief_versions` table and browser `versions[]` | Full draft snapshots | SQL and browser versions implemented; no listing-only API. |
| Domain templates | Python constants | Field metadata and domain lists | Integrated into analysis, but no database/persistence entity. |

Persistence operations: SQL create, list, load, version save, owner check, delete, and lazy 30-day pruning are implemented. Browser create/list/read/version/save/delete are implemented. Existing `briefready.db` contains the schema but has zero rows in each main table. Production PostgreSQL or Supabase connectivity is unverified.

## 7. AI Integration Audit

OpenAI integration is real only when `OPENAI_API_KEY` is configured and the user opts in. The API is called with the fixed model (default `gpt-4.1-mini`) and a Pydantic-derived strict JSON schema. The request content is the brief text and domain. The provider call has a 9-second timeout and two attempts.

The output is `Extraction.candidates`, limited to 25 candidates. Local logic verifies that every candidate quote exactly matches the `start/end` slice in the original text, rejects overlaps, uncertain/negated spans, vague terms, and unsupported noun phrases, and marks only clearly explicit scope/features as confirmed.

Fallback behavior is real: missing key, timeout, HTTP failure, malformed JSON, schema validation failure, or invalid span results return no AI candidates and a local-analysis message. Live provider execution, key validity, quota, latency, provider retention behavior, and exact response compatibility are not verifiable from the repository.

No Gemini, other AI provider, external model orchestration, embeddings, fine-tuning, or AI database is implemented. AI suggestions are only an optional input to the same deterministic rules.

## 8. Frontend–Backend Integration Audit

The React frontend uses `fetch("/api/"+path)`, with a same-origin base. SQL project calls include `X-Brief-Session`. Browser mode bypasses SQL and uses IndexedDB. `/api/config` is fetched at startup to determine roles, domains, AI availability, and storage mode.

Integrated frontend features:

- Brief creation and local/AI analysis.
- Requirement dashboard and evidence highlighting.
- Risk/readiness ring and result bands.
- Clarification questions and manual question editing.
- Requirement editing, client answer recording, and verification.
- Checklist state and copy/download.
- Project save/load/version/delete.
- Loading and API error states.

Actual mock/simulated surfaces:

- Eight named example briefs in `web/src/data.ts`.
- `sampleConfig` in `main.tsx` is a startup fallback replaced by `/api/config`.
- Unsaved drafts use React state and are not persisted until Save.
- Browser mode is real IndexedDB persistence, not a mock.

The frontend calls `POST /api/analyze` for answers and edits rather than the saved-project PATCH/answer routes. The SQL project routes for changes, answers, and review exist, but the current frontend does not call them; browser mode implements these semantics locally in the draft/analysis pipeline.

## 9. Security & Configuration Audit

| Area | Status | Evidence |
|---|---|---|
| Secret management | **PARTIALLY IMPLEMENTED** | API key and database URL are server environment variables; `.env.example` contains no values. Frontend never receives the key. |
| Secret exposure | **No confirmed exposure** | No source file prints keys or database credentials. Reported locations only. |
| SQL owner authentication | **PARTIALLY IMPLEMENTED** | 64-character lowercase hex bearer token, SHA-256 digest as owner. No account recovery or server-side secret signing. |
| Authorization | **PARTIALLY IMPLEMENTED** | All SQL project operations perform owner matching. The token is a bearer capability. |
| CORS | **MISSING** | No `CORSMiddleware`. Same-origin/Vite proxy is the supported setup. |
| Input validation | **IMPLEMENTED** | Pydantic field limits, null-byte check, content type/size/rate guards. |
| Prompt injection protection | **PARTIALLY IMPLEMENTED** | AI prompt labels source text untrusted and `INJECT` patterns are skipped in rule extraction. It is heuristic only. |
| HTTP security headers | **IMPLEMENTED** | CSP, nosniff, referrer policy, cache-control, and frame protections are set. |
| Process logging | **MISSING** | No application logger or structured audit log. |
| Database safety | **PARTIALLY IMPLEMENTED** | Parameterized SQLAlchemy operations and cascade migration. SQL role restrictions/backups are operator responsibility. |
| Retention | **IMPLEMENTED** | SQL and browser records expire after 30 days through lazy pruning/access. |

No authentication/account system, RBAC, CSRF defense, MFA, audit trail, encryption-at-rest setup, or secret rotation mechanism is implemented.

## 10. Testing & Deployment Audit

- Python test suite exists and covers engine, 40 synthetic cases, provenance, AI fallback, SQL storage, owner isolation, version conflicts, and retention.
- API test collection is not executable in the available Python 3.9 environment because source syntax uses `int | None`; no compatible 3.10+ interpreter was available for this audit.
- Frontend Vitest: 6 tests passed.
- Frontend build: `tsc --noEmit && vite build` passed and produced `web/dist`.
- Playwright browser script exists but was not executed.
- axe-core accessibility script exists but was not executed.
- No unit test framework for the FastAPI route suite was executed successfully.
- No live AI provider test was run.
- No live PostgreSQL/Supabase test was run.
- Alembic migration files exist and the local SQLite database contains all migrated tables; no migration execution was needed or performed.
- `.github/workflows/test.yml` includes Python 3.12, Node 24, pytest, Vitest, build, migrations, Uvicorn, browser, and accessibility checks.
- Docker uses a combined multi-stage build and Alembic startup migration.
- Vercel uses a static build and rewrites `/api/:path*` to the Python function.
- No Kubernetes, Terraform, or infrastructure-as-code configuration was found.

## 11. Missing Components

### P0 — Critical

1. **Reliable production backend execution verification** — Available Python 3.9 is incompatible with the declared Python 3.12 code. Relevant: `api/index.py`, environment, CI.  
2. **External production database verification** — SQLite is local; PostgreSQL/Supabase deployment is not verified. Relevant: `briefready/storage.py`, `Dockerfile`, environment.
3. **Health/readiness endpoint** — Needed for deployment and database readiness. Relevant: `api/index.py`.
4. **CORS and separate-origin policy decision** — Needed if frontend and API are deployed separately. Relevant: `api/index.py`, `vercel.json`.

### P1 — High

1. **Dedicated SQL answer/question/evidence entities** — Normalized persistence and independent CRUD are missing.
2. **Frontend integration with saved-project PATCH/answer/review routes** — Local/browser semantics are not equivalent to SQL route usage.
3. **Explicit evidence coverage score** — Readiness does not independently measure source coverage.
4. **Mobile, push, offline, distribution, and full domain-template fields** — Mobile and e-commerce coverage remains partial.
5. **Full web/e-commerce field catalogue** — Dedicated hosting/domain/SEO/maintenance/shipping/refund/inventory fields are incomplete.
6. **Live OpenAI/provider and PostgreSQL tests** — Real external behavior is unverified.
7. **Structured logging/audit trail** — No operational or data-access audit log.

### P2 — Medium

1. **Top-level project/requirement/answer/review/version-list endpoints** — Equivalent routes exist, but expected API paths do not.
2. **Semantic duplicate question removal** — Current deduplication is exact-string only.
3. **Separate clarity score** — Clarity is inferred from confirmed status.
4. **Prompt/result versioning** — No AI prompt version or provider response audit record.
5. **Shared rate limiter** — Current process-memory limiter does not work across serverless/process replicas.

### P3 — Low

1. **Admin-managed domain templates** — Templates are code constants.
2. **User-facing risk formula explanation** — Formula is in code/docs but not fully in the UI.
3. **Archive/export integration** — Copy/download exists, but no account or external project tracking.

## 12. Recommended Implementation Roadmap

| Task | Priority | Why required | Relevant files | Dependencies | Expected outcome | Acceptance criteria |
|---|---|---|---|---|---|---|
| Create a Python 3.12-compatible validation environment | P0 | The available 3.9 environment cannot collect the backend suite. | `.github/workflows/test.yml`, requirements, `api/index.py` | Compatible interpreter/runtime | Backend tests execute under the declared runtime. | Python 3.12 `pytest -q` passes or failures are reproduced with exact evidence. |
| Add health/readiness endpoint | P0 | Deployments need database/service status. | `api/index.py`, storage, Docker/Vercel config | Storage mode selection | `/api/health` reports process and database readiness. | GET returns success for healthy SQLite/PostgreSQL and non-success when DB unavailable. |
| Verify and document production database mode | P0 | SQLite is not durable across serverless instances; PostgreSQL behavior is unverified. | `briefready/storage.py`, `.env.example`, deployment docs | External database credentials supplied outside source | One durable SQL mode is verified. | Migrations, CRUD, versions, deletion, and token isolation pass against target DB. |
| Decide and implement CORS policy | P0 | Separate frontend/API hosts require explicit browser behavior. | `api/index.py`, `vercel.json` | Deployment origin | Cross-origin configuration is explicit or no-op same origin. | Allowed origins and preflight are tested; no wildcard with credentials. |
| Normalize questions/answers/evidence | P1 | Independent CRUD and reliable provenance need normalized entities. | `briefready/storage.py`, migration, `api/index.py` | Project/revision schema | Separate durable entities and relationships. | CRUD and cascade tests cover evidence, questions, answers, and versions. |
| Integrate frontend with SQL project mutation routes | P1 | SQL mode currently stages changes only and bypasses route logic. | `web/src/data.ts`, `web/src/main.tsx`, `api/index.py` | Normalized mutation semantics | Answers/edits/reviews persist through SQL routes. | Browser and SQL modes produce equivalent versioned revisions and conflict behavior. |
| Add evidence coverage score | P1 | Current readiness does not expose source coverage. | `briefready/engine.py`, `web/src/data.ts`, UI | Evidence provenance definition | Separate evidence metric and overall formula remain transparent. | Formula is documented and edge tests cover no-evidence, partial, and full evidence. |
| Complete domain field catalogues | P1 | MVP domain coverage is partial for mobile, web, and e-commerce. | `briefready/templates.py`, `briefready/engine.py`, tests | Domain-template design | Dedicated fields exist for hosting/domain/SEO/maintenance/auth, mobile release/support/offline, and e-commerce operations. | Cases assert these fields/questions and template weights. |
| Run external AI/provider tests | P1 | Timeout/fallback code is mock-tested but live behavior is unverified. | `briefready/ai.py`, tests | OpenAI test key and budget | Live integration evidence exists without secrets. | Success, malformed, timeout, retry, and key-failure scenarios pass. |
| Add structured logging | P1 | Operational failures need safe diagnostics. | `api/index.py`, storage/AI modules | Redaction policy | Safe JSON/log events include route, status, duration, no secrets/text. | Log test demonstrates no brief text/token/key in output. |
| Replace process-local rate limiting | P2 | Serverless/replicated deployments need shared limiting. | `api/index.py`, infrastructure | Shared store | One rate-limit policy across instances. | Load test verifies limits and reset behavior across replicas. |
| Add API/OpenAPI and version-list documentation | P2 | Actual route paths differ from the requested API contract. | `api/index.py`, README/docs | Route decision | Public route inventory is stable. | OpenAPI-like route tests cover every supported route and version query. |
| Implement semantic duplicate question logic | P2 | Exact prompt deduplication misses equivalent questions. | `briefready/engine.py`, tests | Question model | Duplicates are removed without suppressing distinct decisions. | Regression cases preserve distinct questions and merge duplicates. |
| Add template persistence/admin layer | P3 | Domain templates are static constants. | `briefready/templates.py`, storage/migrations | Product requirement | Templates can be versioned and managed. | Template entity, migration, CRUD, and engine version tests pass. |

## 13. Final Implementation Scorecard

**Counting method:** one count for each row in the Feature-by-Feature Audit table. Statuses are mutually exclusive, and each audited feature or component has exactly one status. Percentages are rounded to one decimal place.

The table contains 90 audited feature rows.

| Status | Count | Percentage |
|---|---:|---:|
| **IMPLEMENTED** | 61 | 67.8% |
| **PARTIALLY IMPLEMENTED** | 22 | 24.4% |
| **PRESENT BUT NOT INTEGRATED** | 0 | 0.0% |
| **MOCK / SIMULATED** | 1 | 1.1% |
| **MISSING** | 5 | 5.6% |
| **UNVERIFIED** | 2 | 2.2% |

**No audited feature was classified PRESENT BUT NOT INTEGRATED**, because code with equivalent integration (for example saved project mutation routes) was counted as PARTIALLY IMPLEMENTED rather than disconnected. The 90-row total is evidence rows, not a line-by-line source metric.
