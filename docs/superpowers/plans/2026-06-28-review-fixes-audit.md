# Async-CAPTCHA Review-Fixes Audit

**Date:** 2026-06-28
**Scope:** 8 review-fix commits + 1 thinness cleanup on `main`
**Commits:** `faa81b4..7340e4f` (plus `chore: document thin-layer rule in AGENTS.md`)

## Review fixes (8 commits)

| Commit | Type | Summary |
|---|---|---|
| `faa81b4` | fix(telemetry) | record outcomes on every code path, return list for tests |
| `a41b376` | ci | add GitHub Actions workflow + CAPTCHA E2E badge |
| `6e4564f` | chore(deps) | drop unused anyio production dep |
| `5a77c3f` | fix(benchmark) | use real Turnstile demo URL, drop un-solvable reCAPTCHA target |
| `a36e1a4` | test | add `_solve_pending_captchas` call-site coverage |
| `d1d2179` | test | add `wait_for_stable_dom` coverage |
| `b9ef40d` | test | drop library-internals assertions, trust the library |
| `c71fb43` | docs(plan) | append implementation drift section |

All 16 PR review findings verified addressed at exact-line markers. None open.

## Thinness cleanup (1 commit)

| Commit | Type | Summary |
|---|---|---|
| `7340e4f` | chore(engine) | remove `EnginePatcher` (impossible-scenario canary) |

Driven by `AGENTS.md` Rule 2 ("No error handling impossible scenarios"). Post-cleanup source tree: 6 files / 1,182 lines, 100% delegation or necessary glue, 0% reimplementable in-tree.

## Verification at close

- `just check` green: ruff, ruff format, mypy, pytest 43 passed / 1 deselected
- E2E green: `uv run pytest -m network tests/integration/test_turnstile_e2e.py -v` — 1 passed in ~14s on `demo.turnstile.workers.dev`

## Preserved historical artifacts

- `.planning/phases/01-foundation-stealth/*` — describes the original `EnginePatcher` design
- `.planning/v1.0-MILESTONE-AUDIT.md` — milestone record
- `docs/superpowers/plans/2026-06-28-async-captcha-integration.md` — implementation plan with `## Implementation drift (post-merge)` section

These retain `EnginePatcher` references intentionally as historical record.
