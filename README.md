# BriefReady

**CodeUnited India 2026 · Round 2 · Team Claude’s-Plan**

[Open BriefReady](https://briefready-claudes-plan.vercel.app/) · [Browse the Git repository](https://briefready-claudes-plan.vercel.app/source/) · [Download source](https://briefready-claudes-plan.vercel.app/BriefReady.zip) · [Round 2 project report](https://briefready-claudes-plan.vercel.app/round-2.pdf)

BriefReady turns a single English-language request into a reviewable brief. The demo has no sign-in, provider key, or account requirement. Pick **Try an example → Online store**, analyze, and select **payment option** to inspect the exact characters in context. Change the deadline from “ASAP” to a client-confirmed date in Questions and watch readiness update. Each of the three outputs can be copied or downloaded separately.

## Run locally

Use Python 3.12, Node.js 22.12+ or 24, and npm. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cd web
npm ci
npm run build
cd ..
alembic upgrade head
uvicorn api.index:app --port 8100 --no-access-log
```

On Windows PowerShell activate the environment with `.venv\Scripts\Activate.ps1`. Visit http://127.0.0.1:8100. For live UI changes, keep the API on 8100 and run `npm run dev` inside `web`. Vite proxies the API. A Dockerfile is supplied for a combined build. Give the service a durable database before using it beyond development.

## Configuration

The app reads process environment variables. The commented `.env.example` describes the available keys. Do not put credentials in frontend variables, messages, or Git.

- The default local database is SQLite in the working directory. To use PostgreSQL, export `DATABASE_URL` with a psycopg-compatible URL, require TLS for remote connections and run `alembic upgrade head` before serving. Use a restricted database role, encrypted storage and a controlled backup retention period.
- The live Vercel demo uses the same Python analysis API and keeps explicitly saved versions in browser IndexedDB. A serverless filesystem cannot retain SQL data across instances. Set `BRIEF_STORAGE=browser` locally to exercise this mode. Users sharing a browser profile share access. Private windows usually clear data on close.
- SQL mode generates a 256-bit anonymous browser token. The API requires the token for project access and stores only its digest as the owner identifier. There is no account recovery. Clearing site data loses access.
- Optional OpenAI extraction needs server-side `OPENAI_API_KEY` and uses `OPENAI_MODEL` (default `gpt-4.1-mini`). The UI only offers this option when configured. Each initial analysis requires an opt-in. Only request text and domain go to the provider. Check provider retention, permission, quota and billing before enabling. Later edits and answers use the local rules. No model was trained.
- Vercel deployment uses `vercel.json` from the repository root. For a persistent SQL host, build the Dockerfile on a Python-capable service, supply the external PostgreSQL URL and expose the service port behind HTTPS. No third-party platform import is required.

## Test

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
cd web && npm test && npm run build && cd ..
python -m playwright install chromium
# With the app running on 8100 in a second terminal
python tests/browser.py
python tests/accessibility.py
```

Set `CHROMIUM` to an installed executable if desired. The Python browser scripts accept an optional base URL. They use synthetic fixtures and fresh browser profiles. Tests create and delete their own project. For an isolated database set a temporary SQLite URL or use a dedicated PostgreSQL database. GitHub Actions configuration is included for a future GitHub mirror.

## Repository map

| Location | Responsibility |
| --- | --- |
| `briefready/engine.py` | Evidence offsets, rule vocabulary, classification, change replay, scoring, approval |
| `briefready/templates.py` | Field catalogue, role prompts, domain choices and suggestions |
| `briefready/ai.py` | Consent-gated provider adapter and schema |
| `briefready/storage.py`, `migrations/` | Version transactions, ownership checks, expiration, SQL schema |
| `api/index.py` | Typed FastAPI routes, request controls and static entry point |
| `web/src/` | React components, output formatting, browser repository, CSS |
| `tests/` | 40 cases, verification tests and browser checks |
| `docs/` | Round 2 coverage, design decisions, evaluation and roadmap |

The project includes an original SVG illustration. Inter and Manrope are bundled from Fontsource under the SIL Open Font License. Lucide icons use the ISC license. See the npm lockfile and Python requirements for dependencies.

## Limits

English rules favor explicit phrases. Complex negation, indirect requests, new jargon, contextual dates, multiple currencies, multiple releases, alternatives and implied approvals can be missed or misread. Verification checks the words and recorded reviewer actions. It cannot authenticate a client's identity. Inspect the quotes, flag errors and verify any correction before sharing. No automated client contact, contracts, financial advice or external project tracking. See [engineering details](docs/ENGINEERING.md) and [Round 2 coverage](docs/ROUND-2.md).
