# Short Start Prompts — UI-1 and UI-2

Use these prompts with a coding agent after opening the repository. Follow `docs/WORKFLOW_RULES_AND_SUBAGENTS.md` and `docs/UI_PHASES_1_TO_4.md`.

## Start UI-1

> Start UI-1 only. First inspect the current repository, Analyse page, video validation, processing pipeline, session/thread state, tests, and the UI roadmap/workflow docs. Do not edit yet. Summarise the current upload and processing flow, list the exact files likely to change, identify risks (especially Streamlit reruns, duplicate jobs, progress accuracy, cancellation and resource cleanup), and propose a ticket-by-ticket implementation plan for UI1-01 to UI1-05. Keep this phase strictly single-video upload, clear processing stages, honest progress/finalisation, cancel/reset, persistent preview/result and settings hierarchy. Do not touch Events page, responsive work, webcam, deployment, or unrelated code. Wait for approval before implementing.

## Start UI-2

> Start UI-2 only, after UI-1 is merged or stable. First inspect event metadata/storage, clip generation/annotation, Events page, existing playback, event timestamps, tests and the UI roadmap/workflow docs. Do not edit yet. Map the current data flow and identify what timeline information is already stored versus missing. Propose a plan for UI2-01 to UI2-05: selectable event list, annotated clip playback, event details, real source-time motion timeline, filters and safe download/delete, plus edge cases. Do not invent event timestamps, claim heuristic categories are AI-confirmed, or play the unannotated source as if it were the saved clip. Do not touch responsive layout, webcam, deployment, or unrelated code. Wait for approval before implementing.