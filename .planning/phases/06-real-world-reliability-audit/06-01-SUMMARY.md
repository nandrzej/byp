---
phase: 06-real-world-reliability-audit
plan: 01
subsystem: performance-audit
tags: [telemetry, benchmarks, reliability, performance]
requires: [ACT-02]
provides: [PERF-01]
tech-stack: [orjson, anyio, asyncio, playwright-captcha, threading]
key-files: [src/byp/core/telemetry.py, src/byp/engine/driver.py, src/byp/cli/main.py, scripts/benchmark.py, 06-PERFORMANCE_REPORT.md]
decisions:
  - "Threaded sync-over-async bridge: Used a dedicated thread to run anyio.run for solve tasks to avoid 'Already running asyncio' errors in Camoufox sync environment."
  - "Telemetry Format: Used JSONL for event persistence to ensure process-safety and easy parsing."
metrics:
  duration: "00:10:00"
  tasks_completed: 4
  files_modified: 3
  files_created: 3
---

# Phase 06 Plan 01: Performance Audit Summary

Implemented a full telemetry and benchmarking suite to audit `byp` reliability and performance on live sites.

## Substantive Changes

- **TelemetryManager**: New core component for recording and persisting session-level events to `telemetry.jsonl` with file locking.
- **BrowserDriver Integration**: Captcha solve attempts now record duration, outcome, and metadata. Added `max_solve_time` support.
- **CLI Extensions**: Added `--max-solve-time` to all navigation and interaction commands.
- **Benchmark Suite**: New `scripts/benchmark.py` for automated smoke testing against Cloudflare and reCAPTCHA demo pages.
- **Performance Report**: Generated `06-PERFORMANCE_REPORT.md` with baseline metrics and observations on solver behavior.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Sync-over-Async Bridge Deadlocks**
- **Found during:** Task 3 (Benchmark execution)
- **Issue:** Camoufox sync API runs an internal event loop. Calling `asyncio.run` or `anyio.run` from the same thread resulted in "Already running asyncio in this thread" or "Not running in AnyIO worker thread" errors.
- **Fix:** Implemented a threaded bridge that spawns a worker thread to run `anyio.run(solve_task)` independently of the main thread's loop.
- **Files modified:** `src/byp/engine/driver.py`
- **Commit:** 1c04697

**2. [Rule 3 - Blocking Issue] playwright-captcha API Mismatch**
- **Found during:** Task 3
- **Issue:** The plan assumed a `solve()` method, but the installed version (0.1.4) uses `solve_captcha(container, type)`.
- **Fix:** Updated `BrowserDriver` to iterate through supported `CaptchaType` enums and call `solve_captcha` with the current page.
- **Files modified:** `src/byp/engine/driver.py`
- **Commit:** 1c04697

## Known Stubs

- **Success Rates**: The performance report shows 0% success because no active challenges were triggered/solved during the audit run (IP was not flagged). However, the tracking infrastructure is verified as functional (records "none" and "error" states correctly).

## Self-Check: PASSED

- [x] TelemetryManager persists to JSONL.
- [x] CLI supports `--max-solve-time`.
- [x] Benchmark script executes and parses telemetry.
- [x] `06-PERFORMANCE_REPORT.md` generated.
