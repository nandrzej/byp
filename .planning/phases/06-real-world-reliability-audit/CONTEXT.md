# Phase 06 Context: Real-world Reliability & Performance Audit

## Goal
Ensure production-grade reliability and speed on live challenge providers.

## Key Decisions
1. **Telemetry**: Implement a `TelemetryManager` to log solve times, captcha types, and outcomes (success/fail/timeout).
2. **Persistence**: Telemetry will be appended to a local JSONL file in the session directory for long-term audit.
3. **Smoke Suite**: Use `scripts/benchmark.py` to run 10 iterations against:
   - Cloudflare Turnstile: `https://challenges.cloudflare.com/showcase`
   - reCAPTCHA v2: `https://www.google.com/recaptcha/api2/demo`
4. **Benchmarking**: Target < 15s average solve time.
5. **CLI Extensions**: Add `--max-solve-time` to CLI commands to allow user-defined timeouts for solving.

## Success Criteria
1. `TelemetryManager` integrated into `driver.py`.
2. Smoke tests passing against live demo pages.
3. Average solve time < 15s.
4. `06-PERFORMANCE_REPORT.md` generated with P50/P90 latencies and success rates.
