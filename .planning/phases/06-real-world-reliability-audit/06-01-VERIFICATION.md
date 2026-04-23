---
phase: 06-real-world-reliability-audit
verified: 2026-04-23T12:00:00Z
status: gaps_found
score: 4/5 must-haves verified
overrides_applied: 0
gaps:
  - truth: "Captcha solve times and outcomes (success/fail) are recorded in JSONL telemetry files."
    status: failed
    reason: "Telemetry recording fails when metadata contains non-JSON serializable objects (MagicMock in tests, potentially other objects in production)."
    artifacts:
      - path: "src/byp/core/telemetry.py"
        issue: "record_event uses orjson.dumps without handling non-serializable objects, causing TypeErrors."
    missing:
      - "Robust serialization in TelemetryManager or explicit conversion of metadata to serializable types before recording."
  - truth: "just check passes without regressions."
    status: failed
    reason: "16 tests failed and 4 errors occurred during 'just check'. Many failures are due to the same serialization issue in TelemetryManager (MagicMock errors) and 'Already running asyncio' errors in Camoufox sync context within tests."
    artifacts:
      - path: "src/byp/core/telemetry.py"
        issue: "Breaks tests due to serialization issues."
      - path: "src/byp/engine/driver.py"
        issue: "Sync-over-async bridge implementation seems to conflict with Playwright/Camoufox event loop management in test environments."
    missing:
      - "Fix for TelemetryManager serialization."
      - "Fix for event loop conflicts in tests."
---

# Phase 06: Real-world Reliability & Performance Audit Verification Report

**Phase Goal:** Implement telemetry for captcha solving, extend CLI controls for reliability, and perform a live-site performance audit to establish baseline reliability metrics.
**Verified:** 2026-04-23T12:00:00Z
**Status:** gaps_found
**Re-verification:** No

## Goal Achievement

### Observable Truths

| #   | Truth   | Status     | Evidence       |
| --- | ------- | ---------- | -------------- |
| 1   | Captcha solve times and outcomes (success/fail) are recorded in JSONL telemetry files. | ✗ FAILED | `TelemetryManager` fails to serialize metadata containing `MagicMock` in tests, which indicates a lack of robustness for non-standard types. |
| 2   | Telemetry files persist in the session directory. | ✓ VERIFIED | `TelemetryManager` correctly initializes path and appends to `telemetry.jsonl` with locking. |
| 3   | CLI supports --max-solve-time to bound captcha solving attempts. | ✓ VERIFIED | `src/byp/cli/main.py` has the option added to all relevant commands and passes it to the driver. |
| 4   | Benchmark script executes live tests against Cloudflare and Google demo pages. | ✓ VERIFIED | `scripts/benchmark.py` exists and implements the benchmarking logic. |
| 5   | Performance report contains P50/P90 latencies and success rates. | ✓ VERIFIED | `06-PERFORMANCE_REPORT.md` exists with the required sections and metrics (baseline). |

**Score:** 4/5 truths verified

### Required Artifacts

| Artifact | Expected    | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/byp/core/telemetry.py` | TelemetryManager for recording and persisting metrics | ✓ VERIFIED | Exists and substantive, but has serialization bug. |
| `scripts/benchmark.py` | Automated smoke test suite for live sites | ✓ VERIFIED | Exists and functional. |
| `06-PERFORMANCE_REPORT.md` | Audit results and baseline performance metrics | ✓ VERIFIED | Exists with results. |

### Key Link Verification

| From | To  | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/byp/engine/driver.py` | `src/byp/core/telemetry.py` | TelemetryManager instance | ✓ WIRED | Initialized in `__init__` and used in `_solve_pending_captchas`. |
| `scripts/benchmark.py` | `src/byp/cli/main.py` | Subprocess or API | ✓ WIRED | Uses `BrowserDriver` directly (API usage). |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `06-PERFORMANCE_REPORT.md` | Success Rate | `telemetry.jsonl` | Yes | ✓ FLOWING |
| `telemetry.jsonl` | duration | `time.time()` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Benchmark help | `python scripts/benchmark.py --help` | Shows help message | ✓ PASS |
| CLI help (navigate) | `byp navigate --help` | Shows --max-solve-time | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| ACT-02 | 06-01-PLAN.md | Automatic captcha/challenge solving | ✓ SATISFIED | Telemetry and solving bridge implemented. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `src/byp/core/telemetry.py` | 38 | `orjson.dumps(event)` | 🛑 Blocker | Crashes tests/runs when metadata contains non-serializable objects. |

### Human Verification Required

None at this stage, but once gaps are closed, a full benchmark run should be visually inspected.

### Gaps Summary

The phase achieved the goal of setting up the infrastructure for telemetry and benchmarking. However, a critical bug was introduced in `TelemetryManager` where it fails to serialize non-standard JSON types (like `MagicMock` in tests), which broke the entire test suite. Additionally, the sync-over-async bridge in `BrowserDriver` is causing event loop conflicts in the test environment (Playwright Sync API vs asyncio loop). These regressions must be fixed before the phase can be considered passed.

---

_Verified: 2026-04-23T12:00:00Z_
_Verifier: the agent (gsd-verifier)_
