# Phase 04: automation-hardening - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions captured in CONTEXT.md — this log preserves the analysis.

**Date:** 2026-04-23
**Phase:** 04-automation-hardening
**Mode:** discuss

## Areas Discussed

### Async/Sync Bridge Strategy
- **Question:** How should we run the async solver within our sync driver?
- **Options:** 
  - asyncio.run (blocks too hard)
  - Background thread (complex)
  - AnyIO BlockingPortal (Recommended)
- **User Decision:** Use AnyIO.

### Solve Trigger Policy
- **Question:** Should we attempt to solve on every navigation, or only when a challenge is detected?
- **Decision:** Automatic "Look and Solve" after every interaction.

### Error Reporting (JSON)
- **Question:** How should failures be reported?
- **Decision:** Structured `captcha` block in global JSON output.

### Solve Timeouts
- **Question:** How should captcha solving time interact with command timeouts?
- **Research Findings:** `agent-browser` warns about IPC timeouts at 30s. Captchas take longer.
- **Decision:** Additive timeout model (60s solver window) with graceful fallback to page state on failure.

## Metadata
- **Tool used:** Brave Search / Webfetch (vercel-labs/agent-browser analysis)
- **Constraint applied:** AnyIO bridge required.
