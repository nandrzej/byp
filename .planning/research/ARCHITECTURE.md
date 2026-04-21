# Architecture: Session Persistence & Element Mapping

This document details the architectural approach for `byp` regarding persistent browser sessions and stable element references (@eN) for AI agent compatibility.

## 1. Session Persistence (XDG Storage)

`byp` uses [Camoufox](https://camoufox.com/) in persistent mode to handle cookies, localStorage, IndexedDB, and browser profiles. Persistence is tied to named sessions.

### Storage Locations
Following the XDG Base Directory Specification via `platformdirs`:
- **Data Root:** `~/.local/share/byp/sessions/` (Linux) or `~/Library/Application Support/byp/sessions/` (macOS).
- **Session Path:** `{DATA_ROOT}/{session_name}/`.
- **Cache Path:** `~/.cache/byp/` for temporary downloads or browser binaries.

### Implementation Pattern
```python
from camoufox.sync_api import Camoufox
from platformdirs import user_data_dir

data_dir = user_data_dir("byp")
session_path = f"{data_dir}/sessions/{session_name}"

with Camoufox(
    persistent_context=True,
    user_data_dir=session_path,
    # Camoufox-specific anti-detect options here
) as browser:
    page = browser.new_page()
    # State is automatically saved to session_path on exit
```

---

## 2. Stable Element Mapping (@eN)

To support AI agents that cannot handle raw HTML or complex CSS selectors, `byp` implements a mapping layer that assigns short, stable identifiers (e.g., `@e1`, `@e2`) to interactive elements.

### The Labeler Injection
Instead of relying on fragile indices in a raw accessibility tree, `byp` injects a "labeler" script into the page context.

1.  **Discovery:** The script walks the DOM to find "interactive" elements:
    - Standard tags: `a`, `button`, `input`, `select`, `textarea`.
    - ARIA roles: `[role="button"]`, `[role="link"]`, `[role="checkbox"]`, etc.
    - Custom: Elements with `cursor: pointer` or `onclick` handlers (heuristic).
2.  **Labeling:** For each discovered element, the script adds a temporary attribute: `data-byp-ref="@eN"`.
3.  **Mapping:** A session-level dictionary (or the DOM itself) maintains the relationship between `@eN` and the element.

### Stability Guarantees
- **Page-Load Stability:** Refs are generated deterministically during a snapshot. They remain valid until the page reloads or the element is removed from the DOM.
- **Interaction via Ref:** Commands like `click @e1` are translated internally to the selector `[data-byp-ref="@e1"]`.

---

## 3. Snapshot Workflow (`snapshot -i`)

The `snapshot -i` (Interactive) command provides a filtered, compact view of the page's accessibility tree, enriched with `@eN` references.

### Data Flow
1.  **CLI:** User executes `byp snapshot -i`.
2.  **Orchestrator:**
    - Ensures the browser is running for the session.
    - Injects the `byp-labeler.js` script.
3.  **Browser Context:**
    - Labeler marks interactive elements with `data-byp-ref`.
    - Labeler extracts the accessibility tree (via Playwright's `accessibility.snapshot()`).
4.  **Enrichment:**
    - The orchestrator correlates the accessibility tree nodes with the marked DOM nodes.
    - Nodes in the tree that correspond to interactive elements are tagged with their `@eN` ref.
5.  **Filtering:** Non-interactive structural nodes (divs, spans without roles) are pruned unless they are necessary for hierarchy.
6.  **Output:** A compact YAML/JSON tree is returned to the CLI.

### Example Snapshot Output
```yaml
- role: heading
  name: "Login to your account"
- role: textbox
  name: "Email Address"
  ref: "@e1"
- role: textbox
  name: "Password"
  ref: "@e2"
- role: button
  name: "Sign In"
  ref: "@e3"
- role: link
  name: "Forgot Password?"
  ref: "@e4"
```

---

## 4. Component Boundaries

| Component | Responsibility |
|-----------|----------------|
| **Session Manager** | Resolves XDG paths; manages `user_data_dir` lifecycle. |
| **Browser Wrapper** | Configures Camoufox with persistence and anti-detect flags. |
| **Labeler Script** | In-page JS that identifies and tags interactive elements. |
| **Snapshot Engine** | Orchestrates script injection, tree extraction, and pruning. |
| **Action Resolver** | Translates `@eN` refs into Playwright Locators. |

## 5. Anti-Patterns to Avoid
- **Raw DOM Dumps:** Too large for LLM context; contains too much noise.
- **Coordinate-based clicking:** Breaks on zoom, scroll, or responsive layout changes.
- **Volatile Indices:** Using simple array indices (e.g., `click 5`) which break if a single element is added/removed. `@eN` attributes in the DOM are safer.

## Sources
- [Vercel agent-browser](https://github.com/vercel-labs/agent-browser) (Implementation of @eN pattern)
- [Camoufox Usage Docs](https://camoufox.com/python/usage/)
- [Playwright Accessibility API](https://playwright.dev/python/docs/api/class-accessibility)
