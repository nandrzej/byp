# Phase 02: Agent Vision - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions captured in CONTEXT.md — this log preserves the analysis.

**Date:** 2026-04-21
**Phase:** 02-agent-interaction
**Mode:** discuss

## Gray Areas Discussed

### Snapshot Format & Structure
- **Question:** How should we structure the snapshot JSON?
- **User Preference:** Adopt the Nested Tree standard (Vercel-style).
- **Research Note:** Verified that `agent-browser` uses a recursive tree structure starting with `rootWebArea`.

### Interaction Execution (Actions)
- **Question:** How should the CLI expose these actions?
- **User Preference:** Subcommands for each action (click, type, fill).
- **Research Note:** Verified that `agent-browser` uses top-level subcommands for individual actions.

### Stable Element Labeling (@eN)
- **Question:** How should we generate these references?
- **User Preference:** Sequential DOM Order (Standard).
- **Research Note:** Verified that `agent-browser` enumerates interactive nodes sequentially during a depth-first traversal.

### Screenshot Storage & Handling
- **Question:** How should we handle screenshot storage?
- **User Preference:** Explicit Path or Base64 Stream.
- **Research Note:** Verified that `agent-browser` streams Base64 to `stdout` when no path is provided.

## Decisions Logged
- D-01 through D-13 in CONTEXT.md reflect the results of this discussion.
