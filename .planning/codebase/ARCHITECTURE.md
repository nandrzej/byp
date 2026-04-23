# Architecture

**Analysis Date:** 2026-04-23

## Pattern Overview

**Overall:** Layered Orchestration with Persistence

**Key Characteristics:**
- **Persistent Browsing:** Decouples browser profile lifecycle from script execution via named sessions.
- **Stealth-First:** Kernel-level engine patching and human-like interaction heuristics.
- **AI-Ready Abstraction:** Maps the complex DOM/Accessibility Tree to stable, sequential shorthand references (`@eN`).

## Layers

**CLI Layer:**
- Purpose: Provides the interface for humans and AI agents.
- Location: `src/byp/cli/`
- Contains: Typer commands, JSON output formatting.
- Depends on: `src/byp/engine/driver.py`, `src/byp/session/manager.py`

**Engine (Orchestration) Layer:**
- Purpose: Manages browser lifecycle and high-level actions.
- Location: `src/byp/engine/`
- Contains: `BrowserDriver`, `EnginePatcher`.
- Depends on: `camoufox`, `playwright`, `src/byp/session/manager.py`, `src/byp/engine/tree.py`.

**Session/Infrastructure Layer:**
- Purpose: Handles filesystem persistence, XDG path resolution, and configuration locking.
- Location: `src/byp/session/`
- Contains: `SessionManager`, `proxy.py`.
- Depends on: `platformdirs`, `fcntl`.

**Data Processing Layer:**
- Purpose: Processes Accessibility Tree snapshots and maps interactive elements.
- Location: `src/byp/engine/tree.py`
- Contains: `AriaTreeProcessor`.
- Used by: `src/byp/engine/driver.py`.

## Data Flow

**Command Execution Flow:**

1. `byp action` invoked via CLI.
2. `SessionManager` resolves the persistent profile path.
3. `BrowserDriver` launches `Camoufox` with the resolved path.
4. `AriaTreeProcessor` captures `aria_snapshot`, assigns `@eN` refs, and persists mapping to `last_snapshot.json`.
5. Action (e.g., click `@e1`) is resolved against the mapping and executed via Playwright.

**State Management:**
- Persistent state is stored in `config.json` and standard browser profile files (cookies.sqlite, etc.) within the session directory.

## Key Abstractions

**SessionManager:**
- Purpose: Abstracts the XDG filesystem layout and provides atomic config updates via file locking.
- Examples: `src/byp/session/manager.py`

**BrowserDriver:**
- Purpose: Unified interface for stealth automation, hiding complexity of engine patching and captcha solving.
- Examples: `src/byp/engine/driver.py`

**AriaTreeProcessor:**
- Purpose: Simplifies the DOM for AI consumption by transforming YAML accessibility snapshots into stable JSON trees.
- Examples: `src/byp/engine/tree.py`

## Entry Points

**CLI Main:**
- Location: `src/byp/cli/main.py`
- Triggers: User or Agent terminal commands.
- Responsibilities: Argument parsing, session initialization, result formatting.

## Error Handling

**Strategy:** Fail-fast with informative logging.

**Patterns:**
- Permission enforcement: Checks and sets `0700` on session dirs in `SessionManager`.
- Runtime validation: Verifies engine consistency and element visibility before actions.

## Cross-Cutting Concerns

**Logging:** Standard `logging` module + `rich` for CLI.
**Validation:** Regex-based session naming and type-strict config handling.
**Authentication:** Delegated to browser-native cookie/token persistence.

---

*Architecture analysis: 2026-04-23*
