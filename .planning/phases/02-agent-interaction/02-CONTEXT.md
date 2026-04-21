# Phase 2: Agent Vision - Context

**Gathered:** 2026-04-21
**Status:** Ready for planning

<domain>
## Phase Boundary

Capturing machine-readable snapshots and screenshots for AI agent consumption. This phase includes the `snapshot` command for Accessibility Tree extraction and the `screenshot` command for visual capture, plus the implementation of basic interaction commands (`click`, `type`, `fill`) using snapshot references.

</domain>

<decisions>
## Implementation Decisions

### Snapshot Format & Structure
- **D-01:** Adopt the **Vercel-style Nested Tree** standard for Accessibility Tree snapshots.
- **D-02:** Each node in the JSON output will include `role`, `name`, `ref` (e.g., `@e1`), and `children`.
- **D-03:** The format must be compatible with agents trained on `agent-browser` patterns.

### Stable Element Labeling (@eN)
- **D-04:** Use **Sequential Enumeration** based on a depth-first traversal of the Accessibility Tree.
- **D-05:** Only interactive/actionable nodes (focusable, clickable, etc.) are assigned `@eN` references.
- **D-06:** References are regenerated per snapshot; agents should re-snapshot after significant DOM updates.

### Interaction Execution (Actions)
- **D-07:** Implement **Subcommands** for each primary action (`click`, `type`, `fill`).
- **D-08:** Commands will use the reference tokens: `byp click @e5`, `byp type @e2 "text"`.
- **D-09:** This mirrors the Unix-like flat CLI structure of `agent-browser`.

### Screenshot Storage & Handling
- **D-10:** Use **Explicit Path or Base64 Stream** approach.
- **D-11:** `byp screenshot --path ./view.png` saves to the specified file.
- **D-12:** `byp screenshot` (without path) prints the Base64-encoded PNG data to `stdout`.
- **D-13:** In `--json` mode, return `{"screenshot": "base64..."}`.

### Claude's Discretion
- Exact filtering logic for "interactive" elements in the Accessibility Tree (e.g., which ARIA roles to include).
- Internal implementation details for mapping `@eN` references to Playwright/Camoufox element handles.
- Formatting of error messages for failed actions (e.g., clicking a disabled element).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Interaction Standard
- `https://github.com/vercel-labs/agent-browser` — Reference implementation for snapshot/action patterns.
- `https://www.mintlify.com/vercel-labs/agent-browser/api/snapshot` — Snapshot API structure.
- `https://github.com/vercel-labs/agent-browser/blob/main/skills/agent-browser/references/commands.md` — Command syntax reference.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/byp/engine/driver.py`: `BrowserDriver` class provides the Playwright/Camoufox page instance needed for snapshots and actions.
- `src/byp/cli/main.py`: Existing Typer app structure and `navigate` command pattern.

### Established Patterns
- **Sync API**: Phase 1 established a synchronous orchestration pattern using `camoufox.sync_api`.
- **Context Management**: `BrowserDriver` handles the `Camoufox` persistent context via `__enter__`/`__exit__`.

### Integration Points
- New commands (`snapshot`, `screenshot`, `click`, `type`, `fill`) will be added to `src/byp/cli/main.py`.
- Core logic for tree extraction and element mapping will live in `src/byp/engine/driver.py`.

</code_context>

<specifics>
## Specific Ideas

- "I want it to be compatible with `agent-browser` patterns to save 90% of tokens for agents."
- "The CLI should feel familiar to anyone who has used Vercel's agent tools."

</specifics>

<deferred>
## Deferred Ideas

- **ACT-02: Automatic captcha solving** — Deferred to Phase 3 (Intelligence & Reliability).
- **MCP-01: MCP Server** — Deferred to Milestone v0.2.

</deferred>

---
*Phase: 02-agent-interaction*
*Context gathered: 2026-04-21*
