# byp

## What This Is
`byp` is a minimal command-line tool for headless, anti-detection web browsing designed for AI agents and shell pipelines. It orchestrates [Camoufox](https://github.com/daijro/camoufox) for browser fingerprinting/automation and [playwright-captcha](https://pypi.org/project/playwright-captcha/) for automatic challenge solving.

## Core Value
`byp` provides a stable, machine-readable interface for browser automation that bypasses bot detection and captchas without requiring custom logic in the automation script.

## Requirements

### Validated
(None yet — ship to validate)

### Active

<!-- Current scope. Building toward these. -->

- [ ] **Robustness & Stability**: Fix engine stealth and stability issues (redundant calculations, deadlocks).
- [ ] **Defensive Interaction**: Implement robust element validation and staleness checks to prevent navigation drift.
- [ ] **Resilient Networking**: Improve handling of slow connections and timeouts to prevent hanging processes.
- [ ] **Resource Management**: Basic checks for session stability during long-running operations.

### Out of Scope
- **MCP server** — Defer to v0.2 or later.
- **Network HAR recording** — Out of scope for v0.1.
- **Video recording** — Out of scope for v0.1.
- **Auth vault** — No specialized credential storage for v0.1.
- **Multi-tab support** — v0.1 focuses on single-page-per-session model.

## Context
- **Interface Inspiration:** Modeled on `vercel-labs/agent-browser` for AI agent compatibility.
- **Design Mandate:** Orchestration layer only; delegate all browser and anti-bot logic to upstream libraries.
- **Session Model:** Uses XDG Cache/Data for cross-platform standard persistence.

## Constraints
- **Tech Stack**: Python 3.14, Camoufox, playwright-captcha, Typer, AnyIO, uv.
- **Complexity**: Must remain a "thin wrapper" (< 1,000 lines of code).
- **Environment**: Must work reliably in headless Linux environments (CI, agent runners).

## Key Decisions
| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Camoufox + playwright-captcha | Delegate complex anti-bot and captcha logic to specialized upstream tools | — Pending |
| Accessibility Tree for Snapshots | Matches `agent-browser` pattern, which AI agents are increasingly trained on | — Pending |
| XDG Storage | Standard cross-platform path for cache and persistent data | — Pending |
| Auto Captcha Solving | Reduces friction for agents; "solve as they appear" is the most robust default | — Pending |

## Current Milestone: v1.1 Robustness & Stability

**Goal:** Harden the `byp` browser engine and interaction layer to ensure reliable, failure-resistant operation across dynamic sites and unstable network conditions.

**Target features:**
- Engine Stability: Fix redundant calculations and potential deadlocks in thread-bridged captcha solving.
- Defensive Interaction: Implement robust element validation and staleness checks to prevent navigation drift.
- Resilient Networking: Improve handling of slow connections and timeouts to prevent hanging processes.
- Resource Management: Basic checks for session stability during long-running operations.

## Evolution
This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-21 after initialization*
