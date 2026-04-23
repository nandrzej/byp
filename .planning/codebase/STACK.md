# Technology Stack

**Analysis Date:** 2026-04-23

## Languages

**Primary:**
- Python 3.13+ - Core implementation language for the entire codebase.

**Secondary:**
- JavaScript - Injected via Playwright for browser-side DOM stabilization and iframe discovery in `src/byp/engine/driver.py`.

## Runtime

**Environment:**
- Python 3.13

**Package Manager:**
- uv - Used for dependency management and environment isolation.
- Lockfile: `uv.lock` present.

## Frameworks

**Core:**
- Camoufox 0.4.11+ - Stealth-hardened browser engine used for automation.
- Playwright (via Camoufox) - Underlying automation library.
- Typer 0.24.1+ - Framework for the Command Line Interface.
- Anyio 4.13.0+ - Used for sync/async bridging and thread-offloading.

**Testing:**
- Pytest 8.3.4+ - Test runner and framework.

**Build/Dev:**
- Ruff 0.9.6+ - Fast Python linter and formatter.
- Mypy 1.15.0+ - Static type checker.

## Key Dependencies

**Critical:**
- `camoufox`: Provides the stealth-hardened Firefox engine.
- `playwright-captcha`: Handles automated captcha solving.
- `orjson`: High-performance JSON serialization for telemetry and config.
- `pyyaml`: Used for parsing Playwright's `aria_snapshot` output.

**Infrastructure:**
- `platformdirs`: Implements XDG Base Directory Specification for cross-platform storage.
- `rich`: Enhanced terminal output for the CLI.

## Configuration

**Environment:**
- Environment variables (noted in code but not directly read in templates).
- Configuration persisted in `config.json` within session directories.

**Build:**
- `pyproject.toml`: Primary project configuration.
- `justfile`: Task runner for common development commands.

## Platform Requirements

**Development:**
- Python 3.13+
- uv package manager

**Production:**
- Linux or macOS (implied by XDG support and `platformdirs` usage).

---

*Stack analysis: 2026-04-23*
