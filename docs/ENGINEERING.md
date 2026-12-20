# Engineering and evaluation notes

## Data flow

The client sends a draft to POST /api/analyze. The current role, domain and redacted text select the policy. A rules pass identifies known noun phrases, action patterns, quantities, dates, owners and constraints. Each candidate refers to zero-based Unicode code point offsets with an exclusive end. The UI highlights those positions even after emoji. The question template supplies no evidence for missing decisions.

With explicit consent and a key, OpenAI receives fixed extraction instructions, the domain and source. It has no tool access. Pydantic checks the schema. Offsets must match the exact source. Overlapping suggestions cannot replace rule findings. Unknown AI noun phrases need explicit nearby action wording and pass modality, negation and ambiguity checks before confirmation. An invalid response or timeout gets one retry, then the API falls back to the rules. This is a bounded heuristic verifier. It is not a general language entailment model.

A draft contains an append-only change stream. Client answers are separately labeled evidence. User edits stay unclear until verified and cannot resolve conflicting source statements through self-verification. Editing a requirement clears its completion flag. Reviewing after changes requires fresh approval. Suggestions are computed from the role and domain only after open questions reach zero and some work is confirmed. These are planning suggestions, never guarantees.

## Scoring and questions

Each applicable category contributes weight × confirmed decisions / total applicable decisions. Normalize by the sum of applicable weights and round the final percentage. Objective 15, scope 25, functionality 20, deadline and budget 15, responsibilities 10, acceptance 15. The score does not measure how much work is completed. Bands are below 50 for significant gaps, 50–79 for clarification and 80+ for well defined. Approval has a separate hard gate.

A field's impact and likelihood are each 1 to 3. Products 1–2 are low, 3–4 medium and 6–9 high. A critical dependency can elevate severity. Conflicts lead the queue. Ties use dependency priority, then stable extraction or template order. These values are design assumptions for evaluation.

## REST interface

| Route | Purpose |
|---|---|
| GET /api/config | Available roles, domains, AI and storage mode |
| POST /api/analyze | Stateless analysis of {draft, consent} |
| GET /api/projects | List this anonymous session’s saved SQL briefs |
| POST /api/projects | Save a new SQL brief with {draft} |
| GET /api/projects/{id}?version=1 | Reopen the specified version, default latest |
| POST /api/projects/{id}/versions | Save with {draft, version}, rejecting stale writes |
| POST /api/projects/{id}/analyze | Recompute the saved draft |
| PATCH /api/projects/{id}/requirements/{key} | Append a reviewed change with {change, version} |
| POST /api/projects/{id}/answers | Append an attributed answer to a saved project |
| POST /api/projects/{id}/review?version=N | Approve a fully resolved version with a JSON body |
| DELETE /api/projects/{id} | Remove all versions through cascading deletion |

SQL routes require a 64-character lowercase hexadecimal X-Brief-Session token. The browser repository implements list, save, version reads and deletion locally when browser storage is enabled. The UI stages all changes in memory until an explicit save. Reopening an earlier version starts a separate copy.

## Responsible use

- Submissions are untrusted data. The frontend renders text through React. No code or client messages are executed. The API enforces input size, JSON content, response headers, parameterized database operations and process-local rate limits. For high traffic use a shared limiter and provider spending limits.
- Only save anonymized requests you have permission to process. Review automatic replacements manually. Raw request logging is disabled in the supplied launch command. Deployment operators must check infrastructure logs and backup policies.
- SQL storage rejects expired records after 30 days since the last save. Writes and list requests prune expired rows. IndexedDB prunes during storage access. Expiry is lazy, so physical deletion may occur later. Manual deletion removes live versions, not copies someone previously exported.
- The browser session is a bearer capability. Clearing the token loses access. Anyone with access to the same browser profile may read it. There is no cross-device recovery in demo mode.

## Evaluation protocol

Tests cover 40 synthetic requests, including ten explicit edge or adversarial cases, and separate regression tests. These are repeatable software checks, not human-annotated quality measurements. Browser checks cover source highlights, independent copies, client answers, review lock, persistence, versioning, deletion and responsive widths. axe-core checks the intake screen and five review tabs. No claim of full accessibility conformance follows.

For the next study, obtain consent from 15–20 adults across freelancers, student teams, managers and small businesses. Ask about incomplete requests, changes, time spent clarifying, delays, payment disputes, documentation methods and interest. Collect one anonymized example if consented. Interview one or two from each group. Record counts and denominators separately for multiple-choice answers.

Two reviewers should label the same anonymized requests independently, reconcile disagreements, and freeze a held-out set. Compare a manual template, a direct model prompt and this pipeline. Record model and prompt versions, unsupported confirmations, elapsed minutes, relevance and task completion. Report precision, recall and F1 for extraction, ambiguity and missed decisions. For paired timed tests counterbalance task order with 8–10 consenting users. Publish sample sizes, medians, ranges and failures. The proposed targets are extraction and ambiguity F1 ≥ 0.85, missing decisions F1 ≥ 0.80, unsupported confirmations ≤ 5%, median time saved ≥ 30%, question rating ≥ 4/5, unassisted completion ≥ 90% and valid runs ≥ 95%. These remain targets.
