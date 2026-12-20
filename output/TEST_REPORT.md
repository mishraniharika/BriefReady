# BriefReady Round 2 Test Report

Date: 2026-12-20  
Repository head at start: `8f7b488` (`main`); local changes are uncommitted.  
Python test runtime: Python 3.12.16 in isolated `/tmp/briefready-py312`.  
Live URL: https://briefready-claudes-plan.vercel.app/

## Results

| Area | Result | Evidence |
|---|---|---|
| Backend, engine, API and storage tests | **PASS — 63 passed, 1 warning** | `/tmp/briefready-py312/bin/python -m pytest -q`; final run: 63 passed in 0.36s. |
| Frontend unit tests | **PASS — 7 passed** | `cd web && npm test`; 1 Vitest file passed. |
| Production frontend build | **PASS** | `npm run build`; TypeScript check and Vite production build succeeded. |
| Dependency installation | **PASS** | `npm ci`; lockfile install completed, npm reported 0 vulnerabilities. |
| Browser end-to-end, local updated build | **PASS** | `python tests/browser.py http://127.0.0.1:8100`; all workflow assertions passed. |
| Browser end-to-end, current live deployment | **PASS** | `python tests/browser.py https://briefready-claudes-plan.vercel.app/`; all workflow assertions passed. |
| axe accessibility, local updated build | **PASS** | `python tests/accessibility.py http://127.0.0.1:8100`; entry and five review views each reported no violations. |
| axe accessibility, current live deployment | **PASS** | `python tests/accessibility.py https://briefready-claudes-plan.vercel.app/`; entry and five review views each reported no violations. |
| Fresh SQLite migration | **PASS** | `alembic upgrade head` followed by `alembic current` on an isolated `/tmp` DB returned `71514927d86d (head)`. |
| Changed test files lint | **PASS** | `ruff check tests/test_review.py tests/browser.py`. |
| Whole-repository Ruff | **NOT CLEAN** | Default check reports FastAPI `Depends` defaults (B008); excluding B008 still reports 11 existing style findings in untouched engine/storage/accessibility code. Not auto-fixed because those suggestions are unrelated and some are flagged unsafe. |

The one test warning is a Starlette deprecation warning about the current `httpx` integration in `TestClient`; it did not fail tests. `npm ci` also printed the package manager's install-script approval notice for esbuild/fsevents, but install, tests and build succeeded.

## Mandatory scenario results

| Scenario | Result | What was actually exercised |
|---|---|---|
| 1. Online store | **PASS** | Live `POST /api/analyze` returned e-commerce website and payment option as Confirmed; modern/simple/ASAP Unclear; details, gateway, budget, ownership, acceptance and other Technology fields Missing. Only the two confirmed positive deliverables were in checklist. Observed score was 12, not an asserted quality measure. |
| 2. Negative constraints | **PASS** | `🎨 Build a website. No login. No payment gateway.` produced only `website` in checklist; no login/payment deliverable. Engine unit and browser highlighting checks passed. |
| 3. Conflicting deadlines | **PASS** | Synthetic case and regression checks produced an Unclear conflict containing both dates and a deadline question; no automatic date selection. |
| 4. Client answer | **PASS** | Browser flow entered and attributed an answer, recomputed questions/score, saved a new version, reloaded and reopened versions. |
| 5. Requirement editing | **PASS** | Browser flow edited requirement; it remained user-edit/unclear until a separate verify action. |
| 6. Evidence accuracy | **PASS** | Tests compare each request quote to `text[start:end]`; browser test highlighted “website” after a leading emoji. |
| 7. Persistence | **PASS** | Browser test saved, reloaded, reopened earlier version, saved another version, verified isolation and deleted project/history. SQL API tests cover owner scope, version conflict and cascade deletion. |
| 8. Approval gate | **PASS** | Browser test confirmed guidance locked with unresolved questions; after answers and approval, guidance appeared. Backend prevents review while not ready. |
| 9. Error handling | **PASS, MOCKED WHERE EXTERNAL** | Empty input in browser; excessive input/Pydantic bounds; malformed request returns 422; missing AI key makes no provider request and uses deterministic analysis; mocked timeout, HTTP 503 and malformed JSON safely fall back; invalid offsets rejected; simulated SQLAlchemy outage returns generic 503 without leaking detail. No live provider/database outage was induced. |
| 10. Responsive widths | **PASS** | Browser script checked five tabs at 375, 390, 768, 1024 and 1366 px, plus mobile intake-to-answer flow. |

## Live deployment checks

- Homepage returned HTTP 200.
- `/api/config` returned HTTP 200 with `browser: true` and `ai: false`.
- Sample `POST /api/analyze` returned HTTP 200 and the expected classified findings.
- Existing live browser workflow passed save/reload/version/delete and review-gating assertions.
- Referenced deployment asset and legacy README endpoints returned HTTP 200; README now uses canonical GitHub links rather than those app paths.
- Current live role option is still `Client / business owner`; local source now uses `Client / small business owner` and normalizes old saved values. The local change has not been deployed.

## Not executed / not established

- No live OpenAI request: no key was provided and the live deployment reports AI disabled.
- No PostgreSQL server/credentials: PostgreSQL connection behavior is supported by code but not integration-tested. SQLite API suite and a fresh SQLite migration passed.
- No public push or Vercel deployment: existing changes were not published; no Vercel CLI authorization was established.
- No private/incognito manual link verification: Playwright used fresh isolated browser contexts; human submission checklist still requires opening all links in a private window.
- No comparison with the original Round 1 PDF: it was absent from the local and public repository trees checked.

## Commands executed

```sh
/tmp/briefready-py312/bin/python -m pytest -q
cd web && npm ci && npm test && npm run build
python tests/browser.py http://127.0.0.1:8100
python tests/accessibility.py http://127.0.0.1:8100
python tests/browser.py https://briefready-claudes-plan.vercel.app/
python tests/accessibility.py https://briefready-claudes-plan.vercel.app/
DATABASE_URL=sqlite:////tmp/briefready-migration-check.db alembic upgrade head
```
