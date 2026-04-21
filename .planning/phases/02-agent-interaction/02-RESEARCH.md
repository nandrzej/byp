# Phase 2: Agent Interaction - Research

**Researched:** 2026-04-21
**Domain:** Browser Accessibility Tree & AI-Agent Interaction
**Confidence:** HIGH

## Summary

Phase 2 focuses on "Agent Vision" — providing AI agents with a machine-readable view of the page and a stable way to interact with it. The core of this is the Accessibility Tree, which translates complex DOM structures into a simplified hierarchy of roles and names.

The primary technical challenge identified is that Playwright Python has removed the `page.accessibility.snapshot()` API in recent versions (v1.44+). However, it has introduced `locator.aria_snapshot()`, which produces a clean YAML-based representation of the tree. This YAML format is highly token-efficient and naturally hierarchical, making it an ideal choice for the "Vercel-style" snapshot requirement.

**Primary recommendation:** Use `page.locator("html").aria_snapshot()` to extract the tree, parse the YAML with `PyYAML`, and assign `@eN` references to nodes with interactive roles. Map these references back to elements using `page.get_by_role(role, name=name).nth(index)` for execution.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Adopt the **Vercel-style Nested Tree** standard for Accessibility Tree snapshots.
- **D-02:** Each node in the JSON output will include `role`, `name`, `ref` (e.g., `@e1`), and `children`.
- **D-03:** The format must be compatible with agents trained on `agent-browser` patterns.
- **D-04:** Use **Sequential Enumeration** based on a depth-first traversal of the Accessibility Tree.
- **D-05:** Only interactive/actionable nodes (focusable, clickable, etc.) are assigned `@eN` references.
- **D-06:** References are regenerated per snapshot; agents should re-snapshot after significant DOM updates.
- **D-07:** Implement **Subcommands** for each primary action (`click`, `type`, `fill`).
- **D-08:** Commands will use the reference tokens: `byp click @e5`, `byp type @e2 "text"`.
- **D-09:** This mirrors the Unix-like flat CLI structure of `agent-browser`.
- **D-10:** Use **Explicit Path or Base64 Stream** approach for screenshots.
- **D-11:** `byp screenshot --path ./view.png` saves to the specified file.
- **D-12:** `byp screenshot` (without path) prints the Base64-encoded PNG data to `stdout`.
- **D-13:** In `--json` mode, return `{"screenshot": "base64..."}`.

### Claude's Discretion
- Exact filtering logic for "interactive" elements in the Accessibility Tree (e.g., which ARIA roles to include).
- Internal implementation details for mapping `@eN` references to Playwright/Camoufox element handles.
- Formatting of error messages for failed actions (e.g., clicking a disabled element).

### Deferred Ideas (OUT OF SCOPE)
- **ACT-02: Automatic captcha solving** — Deferred to Phase 3 (Intelligence & Reliability).
- **MCP-01: MCP Server** — Deferred to Milestone v0.2.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| VIS-01 | Capture Accessibility Tree snapshots in JSON format. | Verified `aria_snapshot()` provides the raw data; parsing logic designed. |
| VIS-02 | Label interactive elements with stable `@eN` references. | Designed a depth-first traversal strategy using `PyYAML` and global indexing. |
| VIS-03 | Capture PNG screenshots of current page state. | Verified `page.screenshot()` supports path-based and buffer-based output. |
| ACT-01 | Perform click, type, fill actions by referencing `@eN` IDs. | Designed mapping strategy: `get_by_role().nth()` based on snapshot state. |
| ACT-03 | CLI commands support `--json` flag for machine-readable output. | Typer CLI pattern established in Phase 1; all new commands will follow it. |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Tree Extraction | API (Playwright) | — | Native engine support via `aria_snapshot`. |
| Ref Mapping | API (Python) | — | Logical mapping of IDs to locators based on tree order. |
| State Persistence | Storage (FS) | — | Map refs to locators in session directory for multi-command workflows. |
| Visual Capture | API (Playwright) | — | Direct engine support for PNG generation. |
| Action Execution | API (Playwright) | — | Executes commands using generated locators. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Playwright | 1.58.0 | Browser Automation | Industry standard, robust accessibility support. [VERIFIED: pip show] |
| PyYAML | 6.0.2 | YAML Parsing | Required to parse `aria_snapshot` output. [VERIFIED: import yaml] |
| orjson | 3.10.15 | JSON Handling | Fast, handles bytes well for CLI output. |

**Installation:**
```bash
pip install pyyaml orjson
```

## Architecture Patterns

### System Architecture Diagram
The following diagram shows the data flow for the snapshot-interact loop:

```
[User/Agent] --(byp snapshot)--> [CLI] --(request)--> [Driver]
                                   ^                    |
                                   |             [aria_snapshot]
                                   |                    |
                                   +---(JSON + @eN)--- [Ref Mapper] --(save)--> [session/last_snapshot.json]

[User/Agent] --(byp click @e2)--> [CLI] --(ref=@e2)--> [Ref Mapper] --(load)--> [session/last_snapshot.json]
                                                              |
                                                       [resolve locator]
                                                              |
                                 [Action Result] <--- [Driver.click]
```

### Recommended Project Structure
```
src/byp//
├── cli/
│   └── main.py          # New subcommands (click, type, fill, snapshot, screenshot)
├── engine/
│   ├── driver.py        # Snapshot and Action methods
│   └── tree.py          # NEW: Tree parsing and @eN reference mapping logic
└── session/
    └── manager.py       # Already used for session paths
```

### Pattern 1: Ref-to-Locator Mapping
**What:** Mapping `@eN` string references back to Playwright locators without injecting persistent IDs into the DOM.
**When to use:** Whenever an agent needs to perform actions based on a previous snapshot.
**Example:**
```python
# Mapping logic in src/byp/engine/tree.py
def resolve_ref(ref_id: str, snapshot_data: dict) -> Locator:
    node = snapshot_data['mappings'][ref_id]
    return page.get_by_role(node['role'], name=node['name']).nth(node['index'])
```

### Anti-Patterns to Avoid
- **Injecting IDs into DOM:** While simpler, it can break site scripts or be detected by anti-bot engines. `byp` should remain stealthy by using native `get_by_role` selectors wherever possible.
- **Relying on CDP:** Camoufox is Firefox-based; Chromium-specific CDP calls (like `Accessibility.getFullAXTree`) will fail.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Accessibility Tree | Custom DOM walker | `aria_snapshot()` | Native engine implementation is more accurate and handles ARIA better. |
| YAML Parsing | Regex/Split | `PyYAML` | The YAML format is complex (nested, quoted names); regex is fragile. |
| Base64 Encoding | Custom buffer logic | `base64` stdlib | Standard and reliable. |

## Common Pitfalls

### Pitfall 1: Non-Unique Role/Name Combos
**What goes wrong:** Two buttons named "Search". `get_by_role("button", name="Search")` returns two elements.
**Why it happens:** Common in complex UI headers/footers.
**How to avoid:** Use `.nth(index)` where `index` is derived from the depth-first traversal order in the snapshot.

### Pitfall 2: Stale References after DOM change
**What goes wrong:** Agent clicks a button that opens a modal, then tries to click a button inside using a ref from the *previous* snapshot.
**Why it happens:** DOM changes invalidate the mapping.
**How to avoid:** The CLI should return clear errors. The `last_snapshot.json` should probably include the URL and a timestamp/hash to detect mismatch (though agents should ideally just re-snapshot).

## Code Examples

### Parsing aria_snapshot to @eN
```python
# Source: Internal Research verified by test_final_mapping.py
INTERACTIVE_ROLES = ['button', 'link', 'textbox', 'checkbox', 'radio', 'select']

def parse_tree(yml_str):
    tree = yaml.safe_load(yml_str)
    interactive_elements = []
    counts = {}

    def walk(node):
        # ... depth-first traversal ...
        # If node is interactive:
        role, name = extract(node)
        idx = counts.get((role, name), 0)
        counts[(role, name)] = idx + 1
        interactive_elements.append({
            "ref": f"@e{len(interactive_elements) + 1}",
            "role": role,
            "name": name,
            "index": idx
        })
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `page.accessibility.snapshot()` | `locator.aria_snapshot()` | Playwright 1.44+ | Output changed from JSON to YAML; needs parsing. |
| `page.screenshot()` | `page.screenshot(mask=[...])` | Recent | Allows hiding sensitive data like API keys/PII. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `aria_snapshot` order is stable and matches `get_by_role().nth()` order. | Pitfall 1 | Elements might be mis-targeted. [VERIFIED: test_aria_order.py] |
| A2 | PyYAML is acceptable for parsing the output. | Standard Stack | Increases dependencies (but minimal). |

## Open Questions

1. **How to handle Iframes?** (RESOLVED)
   - `aria_snapshot()` does NOT pierce Iframes automatically. 
   - *Resolution:* Manual recursion over `page.frames` is required. The `AriaTreeProcessor` should handle a list of snapshots (one per frame) or we must explicitly call `frame.locator("html").aria_snapshot()` and stitch the results together. Given the "Vercel-style" tree requirement, we will implement frame-by-frame snapshotting and nest them as children of the `iframe` role node.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Playwright | Core | ✓ | 1.58.0 | — |
| Camoufox | Core | ✓ | 0.4.11 | — |
| PyYAML | Tree Parsing | ✓ | 6.0.2 | — |

## Sources

### Primary (HIGH confidence)
- `playwright.dev/python/docs/aria-snapshots` - Official docs on the new YAML format.
- `github.com/vercel-labs/agent-browser` - Reference for `@eN` and CLI patterns.

### Secondary (MEDIUM confidence)
- Local experimentation with `aria_snapshot` and mapping logic.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Verified locally.
- Architecture: HIGH - Follows established patterns from `agent-browser`.
- Pitfalls: MEDIUM - Order stability verified for simple cases, needs care for complex apps.

**Research date:** 2026-04-21
**Valid until:** 2026-05-21
