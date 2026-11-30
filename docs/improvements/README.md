# Improvement tickets

Created 30 November 2026 from a review of the repo against the CSY3058 brief. The review ran the unit tests, drove the pipeline with synthetic footage and booted the Streamlit app. Findings are in the ticket files below. Every ticket has an ID, priority, effort, the rubric criterion it feeds, evidence, acceptance criteria and a suggested approach.

Deadline: 24 January 2027, 17:00 UK time, on NILE. That is 55 days from the date above.

## Files

| File | Category | Prefix | Tickets |
| --- | --- | --- | --- |
| [01_bugs_and_defects.md](01_bugs_and_defects.md) | Bugs and defects | BUG | 7 |
| [02_features.md](02_features.md) | Missing brief features and extras | FEAT | 10 |
| [03_testing_and_evaluation.md](03_testing_and_evaluation.md) | Tests, metrics, usability | TEST | 10 |
| [04_documentation_and_deliverables.md](04_documentation_and_deliverables.md) | Report, design pack, demo, submission | DOC | 10 |
| [05_ui_design_unslop.md](05_ui_design_unslop.md) | UI design spec and UI tickets | UI | 9 |
| [06_technical_debt.md](06_technical_debt.md) | Code health | TECH | 6 |

## Priority and effort

| Code | Meaning |
| --- | --- |
| P1 | Needed for the brief's scenario, a large rubric share, or a pass. Do first. |
| P2 | Raises the grade band. Do after P1. |
| P3 | Optional. Only if time remains. |

Effort is a rough estimate by whoever wrote the ticket: S is under half a day, M is one to two days, L is three days or more.

## Rubric map

The marking criteria in the brief give these maxima.

| Criterion | Max | Main tickets |
| --- | --- | --- |
| Problem analysis and literature review | 20 | DOC-01, DOC-03 |
| Design | 20 | DOC-02, UI-01 to UI-09 |
| Implementation | 40 | FEAT-01 to FEAT-10, BUG-01 to BUG-07 |
| Evaluation | 10 | TEST-03 to TEST-07 |
| Report quality | 10 | DOC-06 |

Implementation reaches the top band only with "excellent coding of additional features" that suit the scenario. The scenario text asks for selected areas, movement categories and IoT, so FEAT-01 to FEAT-03 are P1.

The brief also says a student who cannot show understanding of their own work will not pass, and a viva may be called. DOC-09 covers that.

## Suggested order

1. Week 1: BUG-01 to BUG-07, TEST-01, TEST-02, DOC-04, DOC-05.
2. Weeks 2 and 3: FEAT-01 (zones), FEAT-02 (categories), FEAT-03 (IoT), FEAT-04 (annotation).
3. Week 4: UI-01 to UI-04, UI-06, UI-07.
4. Week 5: TEST-03 to TEST-05, TEST-09.
5. Weeks 6 and 7: DOC-01, DOC-02, DOC-06, TEST-06, TEST-07.
6. Week 8: DOC-07, DOC-09, DOC-10. Keep the last days as buffer. Late work within 7 days is capped at 40%.

P2 and P3 tickets (FEAT-05 to FEAT-10, TECH-*) slot in where time allows.

## Dependencies

- FEAT-02 needs FEAT-05 for speed-based rules, or can use frame-to-frame centroid distance without a full tracker.
- FEAT-04 needs FEAT-02.
- FEAT-03 uses FEAT-02 for category rules and FEAT-01 for zone names.
- FEAT-06 needs TECH-06 (split `process()` so it accepts any frame source).
- FEAT-07 closes BUG-05.
- UI-05 needs FEAT-06. UI-06 needs FEAT-01 and FEAT-03.
- TEST-05 needs TEST-04.
- TECH-03 (schema changes) comes before FEAT-02, FEAT-03 and FEAT-04 write to the database.

## Ground rules from the brief

- All code must be the student's own, and borrowed code needs a reference (DOC-08).
- Generative AI use is Category 2 (assistive) and must be acknowledged (DOC-04). The tickets and the UI spec in this folder were written with AI assistance and need that acknowledgement too.
- Use only synthetic, licensed or consented footage. Never commit footage, clips or databases.
