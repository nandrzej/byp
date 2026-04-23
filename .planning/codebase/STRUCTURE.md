# Codebase Structure

**Analysis Date:** 2026-04-23

## Directory Layout

```
byp/
├── src/byp/        # Core package root
│   ├── cli/        # Typer CLI implementation
│   │   └── main.py # CLI entry point
│   ├── core/       # Shared utilities
│   │   └── telemetry.py # Performance and event tracking
│   ├── engine/     # Browser automation logic
│   │   ├── driver.py    # Main BrowserDriver orchestration
│   │   ├── patcher.py   # Stealth consistency checks
│   │   └── tree.py      # Accessibility tree mapping (@eN)
│   └── session/    # Persistence and configuration
│       ├── manager.py   # XDG path and config management
│       └── proxy.py     # Proxy URL parsing logic
├── tests/          # Test suites
│   ├── integration/ # Multi-component tests (captchas, proxy)
│   ├── smoke/       # Basic health checks
│   └── unit/        # Component-level tests
├── scripts/        # Development and benchmarking utilities
└── pyproject.toml  # Build and dependency configuration
```

## Directory Purposes

**src/byp/cli:**
- Purpose: Handles the user-facing interface.
- Contains: Command definitions and output formatting logic.
- Key files: `src/byp/cli/main.py`.

**src/byp/engine:**
- Purpose: The "brain" of the library.
- Contains: Logic for controlling the browser, applying stealth patches, and processing the DOM.
- Key files: `src/byp/engine/driver.py`, `src/byp/engine/tree.py`.

**src/byp/session:**
- Purpose: Manages long-lived data.
- Contains: Logic for session directories, permissions, and configuration persistence.
- Key files: `src/byp/session/manager.py`.

**src/byp/core:**
- Purpose: Cross-cutting utilities.
- Contains: Telemetry logging.
- Key files: `src/byp/core/telemetry.py`.

## Key File Locations

**Entry Points:**
- `src/byp/cli/main.py`: Main CLI entry point.
- `src/byp/engine/driver.py`: Primary API entry point for programmatic use.

**Configuration:**
- `pyproject.toml`: Tooling and dependency config.
- `src/byp/session/manager.py`: Logic for `config.json` inside session dirs.

**Core Logic:**
- `src/byp/engine/driver.py`: Browser lifecycle and action execution.
- `src/byp/engine/tree.py`: Accessibility tree to shorthand mapping.

**Testing:**
- `tests/`: Contains all test categories.

## Naming Conventions

**Files:**
- Snake case: `session_manager.py`, `driver.py`.

**Directories:**
- Snake case: `src/byp/engine/`.

## Where to Add New Code

**New Feature:**
- Add command to `src/byp/cli/main.py`.
- Implement logic in `src/byp/engine/driver.py` or a new module in `src/byp/engine/`.

**New Component/Module:**
- Place in `src/byp/engine/` if related to browser interaction.
- Place in `src/byp/core/` if a shared utility.

**Utilities:**
- Shared helpers: `src/byp/core/`.

## Special Directories

**~/.local/share/byp/sessions/ (or platform equivalent):**
- Purpose: Stores persistent browser profiles and `config.json`.
- Generated: Yes (by `SessionManager`).
- Committed: No.

**.planning/codebase/:**
- Purpose: GSD-generated codebase maps.
- Generated: Yes.
- Committed: Yes.

---

*Structure analysis: 2026-04-23*
