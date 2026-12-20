# Round 2 feature and submission notes

**BriefReady · Claude’s-Plan · CodeUnited India 2026**

- [Working application](https://briefready-claudes-plan.vercel.app/)
- [Public source repository](https://briefready-claudes-plan.vercel.app/source/)
- [Updated project PDF](https://briefready-claudes-plan.vercel.app/round-2.pdf)
- [Repository ZIP](https://briefready-claudes-plan.vercel.app/BriefReady.zip)

## What shipped

| ID | Capability | What a judge can check |
|---|---|---|
| M1 | Single request | Paste up to 6,000 characters. Preview common redactions before choosing the immutable source. |
| M2 | Typed extraction | Identify outputs, features, owners, dates, budget, constraints and acceptance details. |
| M3 | Classification | Filter Confirmed, Unclear and Missing, with reasons and provenance. |
| M4 | Evidence mapping | Select a finding. Read the exact highlighted span or the separately attributed answer. |
| M5 | Ambiguity | Inspect subjective, comparative, tentative and time-sensitive wording. |
| M6 | Missing decisions | Domain questions identify open fields without fabricated quotations. |
| M7 | Structured brief | Original request, six grouped sections, explicitly unresolved fields and reviewer notes. |
| M8 | Checklist | Track confirmed work, excluding unresolved suggestions and negative constraints. |
| M9 | Client questions | Rank blockers and dependencies. Correct wording or copy a single question. |
| M10 | Editable output | Edit an item, flag it for review, verify, add a task, undo changes or record answers. |
| M11 | Separate copy | Copy or download the brief, checklist or question set as text. |
| C1 | Evidence-backed AI | Optional OpenAI adapter and local source checks. Live demo runs deterministic extraction. AI failure and invalid spans were tested without a live key. |
| C2 | Readiness | Inspect category fractions, weights and gating conditions. |
| C3 | Scope risk | Each gap has an impact, likelihood, consequence and severity. |
| C4 | Context | Select one of seven roles and seven independent domains, then change either during review. |
| C5 | Contradictions | Conflicting dates, fees, exclusive platforms, counts and positive/negative requests stay open. |
| C6 | Prioritization | Repeated matching fields share evidence. Criticality, risk, dependency and field order determine question order. |
| C7 | Live updates | Record attributed answers and recompute findings, questions, tasks and readiness together. |
| C8 | Definition of done | Ask for measurable tests or named sign-off if no usable acceptance check exists. |
| Additional | Persistence | Explicitly save versions. Search, reopen or delete a project and its history. |
| Additional | Review-gated advice | Approval unlocks role and domain suggestions kept out of copied scope. |

## Implementation and changes from Round 1

React, TypeScript, Tailwind CSS, FastAPI, Pydantic, Python rules, SQLAlchemy, Alembic and an optional OpenAI adapter implement the planned architecture. The frontend and API run together on Vercel. This simplifies setup and keeps the app same-origin. In the public demo, persistent saves live in the browser. PostgreSQL is implemented and exercised locally, with SQLite for setup. No managed PostgreSQL instance or paid model credential is required to judge the workflow.

The rule path was promoted to the default for predictable, key-free use. AI suggestions require explicit consent if a server key is configured. The live review flow includes features originally planned for later hardening. We added searchable versions, reviewer notes, original text inspection, an example library, text downloads and manual additions. The proposal's sample percentage is illustrative. Its six weights are applied to the actual active fields.

## Evidence and ownership

Testing used synthetic requests. The 18-person scenario in the proposal is excluded from results. No primary user findings, time-saved percentage, extraction F1, or participant-authored commits are claimed. The repository includes automated tests and a reproducible evaluation plan. The planned responsibilities remain AI/backend/data for the team leader and product/frontend/QA for the second member. Confirm individual contributions before filing. Codex assisted with application code, fixtures, verification, documentation and deployment.

## Exactly three Round 3 improvements

1. **Cross-message evidence and contradictions.** Import a sequence of separately attributed client messages. Distinguish a superseding decision from a conflict, retain both spans and ask a reviewer which applies. Compare unsupported confirmations against a prompt-only baseline on held-out requests.
2. **Dependency-aware readiness.** Let reviewers model prerequisites, distinguish launch blockers from optional work and simulate what changes if a decision is deferred. Verify score deltas against hand-calculated cases in every domain.
3. **Client clarification and sign-off.** Generate a limited, expiring review link for selected questions. Capture client answers, compare versions side by side, and invalidate approval when scope changes. Test permissions, expiry and review completion with consenting users.

## Leader checklist

Verify the three public URLs on an independent device, check the event's current AI-use and submission rules, add required participant details privately and file one entry through the official link. The supplied notice lists 23 December 2026 at 10 AM IST as the close. This project does not submit an entry automatically.
