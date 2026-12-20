# Round 2 implementation notes

**BriefReady · Claude's Plan · CodeWarriors India 2026 (official event page)**

- [Working application](https://briefready-claudes-plan.vercel.app/)
- [Public GitHub repository](https://github.com/mishraniharika/BriefReady)
- [Official event page](https://wecodecoders.in/events/codewarriors-india)
- [Round 2 form](https://docs.google.com/forms/d/e/1FAIpQLSc9K7IAQeWepuwqKs638Ra5omWQfMCLki_JdzfGlQrUDVmIZA/viewform)

The official event page currently names CodeWarriors India 2026 and lists the Round 2 window as 19–22 December, with the 72-hour round ending 22 December 2026 at 10:00 IST. The form offers both CodeWarriors India 2026 and CodeUnited India 2026. The actual event option used in this team's Round 1 registration cannot be verified from this repository and must be confirmed by the team.

## What is implemented

| ID | Capability | Implementation and verification |
|---|---|---|
| M1 | Request input | One request up to 6,000 characters; suggested redactions are previewed and only used after Apply. Browser test covers input and redaction. |
| M2 | Requirement extraction | Python rules extract deliverables, functions, dates, budget, owners, constraints and acceptance signals. Synthetic cases and live example tested. |
| M3 | Classification | Confirmed, Unclear and Missing fields include reasons/origin. Backend and live UI tested. |
| M4 | Evidence mapping | Exact request spans use Unicode code-point offsets; client answers are separately attributed. Regression and browser tests include emoji before evidence. |
| M5 | Ambiguity | Rules cover subjective, tentative, comparative and time-related wording such as modern, simple and ASAP. Tested with synthetic and live example. |
| M6 | Missing decisions | Domain field templates create missing items without fabricated quotes. Tested; templates may still ask broad domain-relevant questions. |
| M7 | Structured brief | Output retains original request and groups objective, scope, functionality, deadline/budget, responsibilities and acceptance; unresolved fields are labeled to be confirmed. |
| M8 | Checklist | Only confirmed positive deliverables appear; exclusions and unresolved suggestions are absent. Completion and revalidation are tested. |
| M9 | Client questions | Questions carry reason, risk, blocker and dependency data and are prioritized. Users can edit and copy them. Exact duplicate wording is contextualized, not combined across requirement identities. |
| M10 | Editable output | Edits, flags, verification, manual deliverables and attributed answers are recorded separately; edits do not auto-confirm. |
| M11 | Separate outputs | Brief, checklist and questions have independent copy and text-download actions. |
| C1 | Evidence-backed AI | Server-side optional OpenAI strict-schema adapter; opt-in required; exact source offsets and local checks; timeout/provider/schema failures safely return to deterministic mode. Mocked tests pass; live AI is disabled on Vercel and no live provider call was made. |
| C2 | Readiness | Weighted category completeness with the proposal's 15/25/20/15/10/15 weights, normalization, recomputation and approval gate. Backend tests verify scores. |
| C3 | Scope risks | `Impact × Likelihood`, each 1–3, with severity, consequence and critical blockers. Backend and browser workflow tested. Ratings are design assumptions. |
| C4 | Context | Seven independent role and seven domain choices. The client/small-business-owner label is standardized and legacy saved label is normalized. Role/domain guidance and analysis are distinct. |
| C5 | Contradictions | Dates, amounts, exclusive platforms and positive/negative statements are checked; conflicts remain open until an attributed client answer resolves them. Synthetic tests cover conflicting dates and positive/negative requirements. |
| C6 | Prioritization | Sorts by blocker, risk, dependency and stable order. Identical question wording is made requirement-specific; merging multiple requirement identities is not implemented. |
| C7 | Live updates | Client answer source is recorded; result, questions, score and checklist recompute; saving creates a version. Browser and API tests cover this. |
| C8 | Definition of Done | Missing/unmeasurable acceptance decisions stay open with specific template questions; no success threshold is invented. |

### Persistence and gated advice

SQLAlchemy models and Alembic migrations implement SQLite development storage and PostgreSQL-compatible connections. SQL mode includes owner isolation, immutable original request text, version checking, retrieval and cascade deletion. Browser mode uses IndexedDB; the live Vercel `/api/config` returned `browser: true` and `ai: false` when checked 20 December 2026. Therefore live saves are browser-profile data, not hosted PostgreSQL. SQL persistence can be enabled on a persistent host with a valid `DATABASE_URL`; managed PostgreSQL credentials/service were not available to test.

The live browser workflow was tested from input through saved revision, reload, earlier version opening, answer, update, approval and deletion. Advice is locked while required questions remain and does not become confirmed scope.

## Architecture and changes from Round 1

React/TypeScript sends drafts to FastAPI. Pydantic validates input. A deterministic Python extraction engine produces requirement items and evidence; an optional consent-gated OpenAI adapter may add candidate spans, which must pass local exact-text validation. The engine classifies findings, prioritizes questions and computes risk/readiness. The persistence abstraction supports SQLAlchemy/SQLite/PostgreSQL and IndexedDB.

Deterministic analysis is the key-free default. The OpenAI adapter remains optional and was not live-enabled. The public Vercel deployment uses browser IndexedDB for persistence; it does not use hosted PostgreSQL. The database code supports PostgreSQL, but no managed instance was configured or verified. The current local source adds regression coverage for no-key fallback, provider errors, Unicode evidence, negative constraints and the requested role label. Changes are local and have not yet been pushed or redeployed.

The original Round 1 PDF was not found in the repository or public GitHub tree; direct proposal-to-code comparison remains unverified. No user survey or user-testing results are claimed. The illustrative 18-person scenario in earlier project material is not research evidence. Prior repository notes disclose Codex assistance; this completion used GitHub Copilot. The team must confirm all tools and contributions in its final disclosure.

## Exactly three Round 3 improvements

1. **Cross-message evidence and contradictions.** Allow multiple separately attributed client messages. Distinguish a superseding decision from a conflict, preserve both source spans and let the reviewer resolve conflicting information.
2. **Dependency-aware readiness.** Introduce explicit prerequisites between requirements, distinguish launch blockers from optional work and simulate the impact of postponing decisions.
3. **Client clarification and sign-off.** Provide a limited, expiring review link for selected questions. Capture client answers, compare versions and invalidate approval when scope changes.

These are future commitments and are not implemented in Round 2.

## Team ownership

- Niharika Mishra — AI / backend / data.
- Pratyush Tripathi — product / frontend / QA.

The stated division comes from the task context; members must verify actual contributions and personal role descriptions before filing.

## Submission and verification notes

The supplied Google Form says only the team leader submits once, while the official event page says every participant must submit individually. The team should request written organizer clarification before submission. The form also requires the updated PDF to be shared from Drive as “Anyone with the link” Viewer; this repository does not upload documents or submit the form.

See `output/FEATURE_COMPLETION_REPORT.md`, `output/TEST_REPORT.md`, `output/ROUND_2_FORM_ANSWERS.md` and `output/REMAINING_HUMAN_ACTIONS.md` for current evidence and pending actions.
