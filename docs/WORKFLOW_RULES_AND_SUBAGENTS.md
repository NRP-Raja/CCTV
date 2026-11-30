# Working Rules, Guidance and Agent Workflow

This document governs future work on the CCTV Smart Home Security project. The official assignment brief remains authoritative. Keep Phase 5 (Railway/deployment) parked unless the user explicitly reopens it.

## 1. Working principles

1. **Inspect before editing.** Read the current README, relevant docs, source, tests, and recent git history. Confirm the actual files/functions and existing patterns.
2. **Scope tightly.** Work only on the ticket(s) approved. No opportunistic refactors, dependency changes, renaming, or new features.
3. **Plan first.** Provide a short plan, affected files, risks and test plan. If requirements conflict or are ambiguous, ask rather than invent.
4. **Branch first.** Use a feature branch named `feat/<ticket>-short-name` or `fix/<ticket>-short-name`. Do not work directly on `main`.
5. **Small commits.** Commit related changes only, with messages such as `feat(UI1-01): single-video upload`.
6. **Preserve existing architecture.** Reuse current pipeline, detector, storage and event metadata. Avoid duplicate pipelines or business logic in UI pages.
7. **Test before declaring done.** Run focused tests, then full tests (`python -m pytest -q`) when feasible. Include manual steps for browser/camera-only behavior.
8. **Evidence matters.** Record test output, screenshots (where useful), manual observations, and commit SHA. Never claim a test was run if it was not.
9. **Update docs/tracker.** Mark tickets only when acceptance criteria are verified. Status values: Proposed, In Progress, Blocked, Done, Verified. “Done” requires evidence.
10. **Review and merge.** Inspect diff for accidental changes, secrets, footage, database files, temp output, and unrelated formatting. Merge only after review and checks.
11. **Privacy by default.** Only synthetic, licensed or consented footage. Do not store, share, or commit personal camera recordings without permission. Never commit `data/`, clips, SQLite DBs, logs, credentials or environment files.
12. **Be truthful about limitations.** Motion detection is not proof of intrusion. Heuristic categories are not reliable AI identification. Do not invent accuracy, performance, timelines or rubric claims.

## 2. Standard ticket execution

For each ticket:

### A. Start
- Read ticket and dependencies.
- Check branch status and latest main.
- Inspect existing implementation and related tests.
- Confirm ticket acceptance criteria and avoid expanding scope.
- Create feature branch.

### B. Design / plan
- Explain the user flow and data/state changes.
- Identify files and API boundaries.
- Note backward compatibility and failure modes.
- Define test cases before code.

### C. Implement
- Prefer the smallest coherent change.
- Keep UI presentation separate from pipeline logic.
- Add explicit states and error handling.
- Avoid blocking the Streamlit UI with long-running work.
- Protect resources (VideoCapture, VideoWriter, temp files, DB connections) using guaranteed cleanup.
- Use safe paths; validate uploads before processing.
- Do not fake progress or timelines.

### D. Verify
- Run focused tests, lint/type/compile checks only if project supports them.
- Run full test suite.
- Manual smoke tests required for Streamlit UI, browser playback, responsive layout and webcam.
- Check terminal output and app logs for errors.
- Check the diff: `git diff --check`, `git status`, `git diff`.
- Record test result and any remaining caveats.

### E. Finish
- Update ticket status and docs.
- Commit only related changes.
- Provide summary: changes, files, tests, evidence, limitations, commit/branch.
- Open PR or request review; do not merge without approval if the workflow requires it.

## 3. Git and branch rules

- Never force-push or rewrite shared history without explicit permission.
- Do not push directly to main.
- Before branching, fetch/pull latest main and check whether it is clean.
- Use one ticket or tightly related tickets per branch.
- Keep commits readable and reversible.
- If main has advanced, rebase/merge only after checking conflicts and ask if risky.
- Do not delete branches until merge and verification are confirmed.
- Secrets must not be placed in code, screenshots, docs, logs, or commits.

Suggested names:
- `feat/UI1-01-single-upload`
- `feat/UI1-02-progress-states`
- `feat/UI2-03-event-timeline`
- `feat/UI3-01-responsive-layout`
- `feat/UI4-01-webcam-source`

## 4. Testing policy

### Automated
- Unit tests for pure functions and state transitions.
- Pipeline tests with synthetic video frames.
- App tests for user-facing state and controls where testable.
- Regression tests for bugs before/alongside fixes.
- Run `python -m pytest -q`; report exact pass/fail/skip count.

### Manual
Record:
- Environment (OS, Python, browser, display width).
- Test file type, resolution, duration, FPS and synthetic/consented status.
- Actions taken.
- Expected vs actual.
- Screenshot/video evidence location (do not commit private footage).
- Any errors, limitations or unresolved behavior.

### Do not overclaim
- Synthetic tests prove expected behavior for those generated inputs, not real-world accuracy.
- FPS/ETA should be measured, not guessed.
- Timeline data must come from source timestamps/metadata.
- Browser playback must be checked in a browser; OpenCV decode alone is not proof.

## 5. AI and subagent usage

Subagents are optional helpers. They must not all edit the same files concurrently. The main agent owns architecture, integration, tests, final review and commit.

### Role A — Repo Scout (read-only)
**Task:** Inspect relevant modules/docs/tests, trace the current flow, list files and findings, and identify likely risks.  
**Output:** File/function map, observed behavior, evidence, unknowns.  
**Restrictions:** No edits; do not guess when source is missing.

### Role B — UI/UX Reviewer (read-only)
**Task:** Compare the requested screen against the UI ticket and design guide; review hierarchy, states, responsive behavior and accessibility.  
**Output:** Prioritized observations and suggested changes tied to acceptance criteria.  
**Restrictions:** No edits; avoid generic redesign or adding features.

### Role C — Test Engineer (read-only initially)
**Task:** Propose edge cases and tests for the ticket; inspect existing test patterns. After implementation, review changed code and test coverage.  
**Output:** Test matrix, gaps, focused regression suggestions.  
**Restrictions:** Do not change production code. Test-file edits only when explicitly delegated, on a separate branch/worktree or coordinated without overlap.

### Role D — Implementation Specialist (limited write)
**Task:** Implement one clearly bounded ticket only after plan approval.  
**Output:** Changed files, implementation notes, tests, risks.  
**Restrictions:** Own only assigned files. Do not alter architecture, unrelated files, dependencies, or scope. No commits/push/merge unless explicitly delegated.

### Role E — Security/Privacy Reviewer (read-only)
**Task:** Inspect upload validation, file paths, deletion, camera permissions, logging, data retention and exposure.  
**Output:** Findings with severity and exact file/line, plus mitigation.  
**Restrictions:** No edits; never inspect or expose private footage unnecessarily.

### Role F — Integration/QA Agent (read-only)
**Task:** Review the final diff, run/inspect tests, identify integration risks, and check acceptance criteria.  
**Output:** Pass/fail matrix, unresolved blockers, recommendation.  
**Restrictions:** No changes or merge.

### Parallel delegation protocol
- Delegate read-only discovery/review tasks in parallel when useful.
- Assign implementation to at most one agent per overlapping file set.
- Have implementer report changed files before another agent edits.
- Main agent integrates and resolves conflicts; tests and reviews final diff.
- Subagents must not commit/push, change branch, or merge unless specifically instructed.
- Treat subagent reports as findings, not proof; verify claims yourself.

## 6. Ticket handoff template

```md
Ticket: UIx-xx — <name>
Branch:
Status:

Scope:
- In scope:
- Out of scope:

Files inspected:
Files expected to change:

Plan:
1.
2.
3.

Acceptance criteria:
- [ ] ...

Tests:
- Automated:
- Manual:

Risks / dependencies:

Result:
- Changed:
- Test result:
- Evidence:
- Remaining issues:
- Commit:
```

## 7. UI implementation guardrails

- Streamlit reruns must not accidentally start duplicate processing.
- Long-running work must not freeze the app; progress state needs a reliable owner.
- Use a single uploader/source selection for UI-1.
- Progress is determinate only with a trustworthy total; finalisation is a separate stage.
- Event clips are the source of truth for playback. Do not substitute the original video and imply it is annotated.
- Motion timeline is derived from actual event times.
- Camera is off until explicit user action; clearly show active state and close resources.
- Responsive styles should be isolated, documented and tested at supported Streamlit version.
- Do not implement deployment changes in this work. Phase 5 is paused.

## 8. Completion report format

At the end of each ticket, report briefly:
- **Ticket and branch**
- **What changed**
- **Tests run and exact results**
- **Manual verification/evidence**
- **Known limitation or blocker**
- **Commit / PR link**
- **Next ticket recommendation**