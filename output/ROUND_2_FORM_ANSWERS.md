# Round 2 Form — Draft Answers (Not Submitted)

Prepared 2026-12-20. Replace bracketed placeholders only after the team verifies them. Do not tick the final confirmation boxes until every link is independently opened in a private window and the publication/Drive settings are correct.

## 1. Hackathon name

**Draft answer:** `CodeWarriors India 2026` — this is the name on the official event page.

**Human verification required:** The form offers both `CodeUnited India 2026` and `CodeWarriors India 2026`. Confirm which option was used in the team's Round 1 registration before selecting one.

## 2. Team name

`Claude's Plan`

Confirm that this exactly matches the Round 1 submission.

## 3. Team leader — full name

`Niharika Mishra`

Confirm against Round 1 registration.

## 4. Team leader — email address

`[ENTER THE SAME TEAM-LEADER EMAIL USED IN ROUND 1 — do not place it in public materials]`

## 5. Team members

`Niharika Mishra, Pratyush Tripathi`

Confirm the complete roster against the submitted Round 1 registration; do not add/remove members based only on this draft.

## 6. Working project link

`https://briefready-claudes-plan.vercel.app/`

The site and main workflow were independently checked on 2026-12-20. Open it again in a private window before submitting.

## 7. Source-code repository

`https://github.com/mishraniharika/BriefReady`

GitHub reports this repository as public. Local completion changes are not pushed yet; publish and verify the final source before submission.

## 8. Updated PDF link

`[UPLOAD output/BriefReady_Round_2_Submission.pdf TO GOOGLE DRIVE; SET “ANYONE WITH THE LINK” AS VIEWER; PASTE THE RESULTING LINK HERE]`

The PDF has not been uploaded. Verify the Drive link in a private window.

## 9. Completed features — ready-to-copy draft

```text
Paste one client request and preview/apply suggested redactions before analysis.
Deterministic requirement extraction with Confirmed, Unclear and Missing classifications.
Exact source evidence with selectable highlighting and attributed client-answer evidence.
Detection of vague wording, missing decisions, negative constraints and supported contradictions.
Risk-prioritized clarification questions with editable wording.
Structured brief with unresolved decisions clearly marked for confirmation.
Confirmed-positive deliverables checklist with editable completion tracking.
Weighted readiness score with risk details and recomputation after answers.
Requirement editing with provenance, separate verification, and attributed client answers.
Save, reopen, version and delete project briefs; current public deployment persists saves in browser IndexedDB.
Review-gated role/domain recommendations.
Independent copy and text-download outputs for project brief, checklist and clarification questions.
```

Do not claim live OpenAI extraction: the current public `/api/config` reports AI disabled. Do not claim hosted PostgreSQL: the current live deployment reports browser storage.

## 10. Technology and implementation details — ready-to-copy draft

```text
React 19, TypeScript and Vite frontend; FastAPI and Pydantic backend; deterministic Python requirement-analysis engine; SQLAlchemy and Alembic persistence layer; SQLite for local development and PostgreSQL support through DATABASE_URL; browser IndexedDB for the current Vercel deployment. The API validates request schemas and size, computes classifications, evidence, questions, risk and weighted readiness, and returns structured JSON. Optional server-side OpenAI extraction uses strict JSON-schema output only after explicit user consent and exact source-span validation. The current public deployment has AI disabled and uses browser storage.
```

## 11. What changed from Round 1, and why? — ready-to-copy draft

```text
The original Round 1 proposal PDF was not present in the repository or public repository tree available for this review, so a precise proposal-to-code diff cannot be verified. The implementation uses deterministic extraction as the default so the core workflow works without paid AI credentials. OpenAI remains an optional, consent-gated server-side adapter. The live Vercel deployment uses browser IndexedDB for saved briefs because a serverless filesystem is not durable; SQLAlchemy/Alembic support remains in the code for SQLite and PostgreSQL deployments. The role label was aligned with the Round 2 specification while preserving compatibility with saved drafts using the previous label.
```

## 12. What does NOT work yet? — ready-to-copy draft

```text
OpenAI extraction is not enabled on the public deployment; no live provider call was made. PostgreSQL support is present but no managed PostgreSQL instance was configured or tested. Browser saves are local to the browser profile and are not shared across devices. Exact duplicate question wording is made requirement-specific but not merged across multiple requirement identities. The latest local fixes and documentation have not yet been pushed or redeployed, so the public app does not yet include the updated role label/error response. Extraction is English-pattern-based and needs human review. The event name in the team's Round 1 registration and the correct form submitter procedure still require confirmation.
```

## 13. Three Round 3 improvements — exact commitments

### Improvement 1 — Cross-message evidence and contradictions

Allow multiple separately attributed client messages. Distinguish a superseding decision from a conflict, preserve both source spans and let the reviewer resolve conflicting information.

### Improvement 2 — Dependency-aware readiness

Introduce explicit prerequisites between requirements, distinguish launch blockers from optional work and simulate the impact of postponing decisions.

### Improvement 3 — Client clarification and sign-off

Provide a limited, expiring review link for selected questions. Capture client answers, compare versions and invalidate approval when scope changes.

## 14. Final verification checklist

Do not confirm the form's statements until all apply:

- [ ] Event choice matches the team's Round 1 registration.
- [ ] Team name, leader, leader email and complete roster match Round 1.
- [ ] Organizer has clarified the submitter conflict: the form says leader-only, while the official event page says every participant submits individually.
- [ ] Updated source changes are pushed to the confirmed public repository.
- [ ] Updated application is deployed or the currently live build is intentionally submitted; test the actual final link in a private window.
- [ ] PDF is uploaded to Drive and shared as Anyone with the link / Viewer.
- [ ] Every submitted link opens in a private window.
- [ ] Completed features describe only the tested live build.
- [ ] Each participant verifies their own role, contribution and AI-assisted-development disclosure.
- [ ] Only the authorized participant(s), after organizer clarification, submit the official form.

**The form has not been submitted.**
