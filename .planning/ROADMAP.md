# Roadmap: byp

## Phases
- [x] **Phase 1: Foundation & Stealth** - Core runtime, XDG session persistence, and stealth navigation engine.
- [x] **Phase 2: Agent Interaction** - Accessibility Tree snapshots, stable `@eN` element mapping, and action orchestration.
- [x] **Phase 3: Hardening & Gap Closure** - Resolve security vulnerabilities, state drift, and proxy leakage.
- [x] **Phase 4: Automation & Hardening** - Integrated captcha solving and reliability improvements for agent pipelines.
- [x] **Phase 5: Agent Runtime Optimization** - Address tech debt and performance bottlenecks in the agent interaction pipeline.
- [x] **Phase 6: Real-world Reliability & Performance Audit** - Ensure production-grade reliability and speed on live challenge providers.
- [x] **Phase 7: Security & Validation (Nyquist)** - Ensure all completed phases meet Nyquist validation standards.
- [ ] **Phase 8: Engine Hardening** - Stabilize the browser engine by fixing redundant calculations and threading issues.
- [ ] **Phase 9: Interaction Validation** - Prevent navigation drift and targeting errors due to DOM staleness.
- [ ] **Phase 10: Resilience Optimization** - Improve handling of slow connections and long-running operations.

## Phase Details

### Phase 1: Foundation & Stealth
**Goal**: Establish the core runtime, session persistence, and stealthy navigation capabilities.
**Depends on**: Nothing
**Requirements**: SESS-01, SESS-02, SESS-03, NAV-01, NAV-02, NAV-03
**Success Criteria**:
1. User can create a named session that persists cookies/localStorage between CLI runs in standard XDG directories.
2. User can navigate to a URL in either headless or headful mode using the Camoufox engine.
3. Browser fingerprints pass basic "stealth" checks with consistent User-Agent and TLS profiles.
4. Session-level proxy support is functional and verified via external IP check.
**Plans**: 3 plans
- [x] 01-01-PLAN.md — Environment initialization and scaffolding (Wave 0)
- [x] 01-02-PLAN.md — Session management and proxy persistence (Wave 1)
- [x] 01-03-PLAN.md — Stealth navigation engine and CLI integration (Wave 2)

### Phase 2: Agent Interaction
**Goal**: Enable AI agents to "see" the page via Accessibility Trees and interact with it using stable shorthand references.
**Depends on**: Phase 1
**Requirements**: VIS-01, VIS-02, VIS-03, ACT-01, ACT-03
**Success Criteria**:
1. User can capture an Accessibility Tree snapshot in JSON format for any loaded page.
2. Interactive elements in snapshots are consistently labeled with stable `@eN` references.
3. User can perform `click`, `type`, and `fill` actions by referencing `@eN` IDs.
4. User can capture a PNG screenshot of the current page state.
5. All CLI commands support a `--json` flag for machine-readable output.
**Plans**: 3 plans
- [x] 02-01-PLAN.md — Tree transformation and stable @eN mapping (Wave 1, TDD)
- [x] 02-02-PLAN.md — Driver extensions for vision and action execution (Wave 1)
- [x] 02-03-PLAN.md — CLI command implementation for agent interaction (Wave 2)

### Phase 3: Hardening & Gap Closure
**Goal**: Resolve proxy leakage, security vulnerabilities, and state-drift gaps identified in the v1.0 audit.
**Depends on**: Phase 1, Phase 2
**Requirements**: SESS-03, NAV-02, VIS-01, ACT-01
**Gap Closure**: Closes INT-01, INT-02, INT-03 and fixes Multi-step navigation flow.
**Success Criteria**:
1. Proxy configuration is persisted and respected by all interaction commands.
2. YAML parsing of iframe content is secured against injection.
3. `execute_action` verifies page state hasn't changed since last snapshot.
4. CLI updates `last_url.txt` after actions to prevent navigation drift.
**Plans**: 2 plans
- [x] 03-01-PLAN.md — Session hardening and proxy normalization
- [x] 03-02-PLAN.md — CLI state synchronization and security fixes

### Phase 4: Automation & Hardening
**Goal**: Integrate automatic challenge solving and finalize the CLI for production-grade agent workflows.
**Depends on**: Phase 3
**Requirements**: ACT-02
**Success Criteria**:
1. Common challenges (Turnstile, reCAPTCHA) are detected and solved automatically during navigation or action execution.
2. CLI handles solve failures or timeouts with descriptive error codes in JSON output.
**Plans**: 2 plans
- [x] 04-01-PLAN.md — Integrated captcha solving
- [x] 04-02-PLAN.md — CLI captcha toggle

### Phase 5: Agent Runtime Optimization
**Goal**: Address tech debt, performance bottlenecks, and reliability gaps in the agent interaction pipeline.
**Depends on**: Phase 2, Phase 4
**Requirements**: ACT-01, VIS-03
**Gap Closure**: Resolves Playwright deprecations, stale snapshot risks, and memory inefficiencies.
**Success Criteria**:
1. `locator.press_sequentially` used consistently instead of `type`.
2. Snapshot staleness check implemented in `execute_action` to prevent wrong-element targeting.
3. `get_screenshot` optimized with `quality` and `scale` parameters.
4. `_solve_pending_captchas` implemented with a sync/async bridge for `playwright-captcha`.
**Plans**: 2 plans
- [x] 05-01-PLAN.md — Performance and reliability optimizations
- [x] 05-02-PLAN.md — Async captcha bridge and final hardening

### Phase 6: Real-world Reliability & Performance Audit
**Goal**: Ensure production-grade reliability and speed on live challenge providers.
**Depends on**: Phase 5
**Requirements**: ACT-02
**Success Criteria**:
1. Solve time and success/fail telemetry implemented in `driver.py`.
2. Smoke tests pass against live Turnstile and reCAPTCHA v2 demo pages.
3. Latency benchmarks established (e.g., < 15s average solve time).
4. `06-PERFORMANCE_REPORT.md` generated with real-world success rates.
**Plans**: 2 plans
- [x] 06-01-PLAN.md — Performance audit and smoke suite implementation
- [x] 06-02-PLAN.md — Gap closure: Telemetry serialization and test stabilization (Wave 1)

### Phase 7: Security & Validation (Nyquist)
**Goal**: Ensure all completed phases meet Nyquist validation standards.
**Depends on**: Phase 6
**Requirements**: SESS-01, NAV-01, VIS-01, VIS-02
**Gap Closure**: Generates missing VALIDATION.md files and satisfies compliance checks for all phases.
**Success Criteria**:
1. `VALIDATION.md` exists for all phases.
2. `gsd-validate-phase` returns PASS for all requirements.
3. Documentation updated with optimization findings.
**Plans**: 2 plans
- [x] 07-01-PLAN.md — Final security audit and validation suite
- [x] 07-02-PLAN.md — Validation gap closure and test stabilization (Wave 2)

### Phase 8: Engine Hardening
**Goal**: Stabilize the browser engine by fixing redundant calculations and threading issues.
**Depends on**: Phase 7
**Requirements**: STAB-01, STAB-02
**Success Criteria**:
1. Redundant duration calculations removed from `driver.py`.
2. `_solve_pending_captchas` asyncio loops are managed safely without deadlocks.

### Phase 9: Interaction Validation
**Goal**: Prevent navigation drift and targeting errors due to DOM staleness.
**Depends on**: Phase 8
**Requirements**: STAB-03
**Success Criteria**:
1. `execute_action` implements a staleness check before acting on `@eN` references.
2. The agent correctly handles and reports index-out-of-bounds or stale elements.

### Phase 10: Resilience Optimization
**Goal**: Improve handling of slow connections and long-running operations.
**Depends on**: Phase 9
**Requirements**: STAB-04
**Success Criteria**:
1. Network timeouts are caught and reported cleanly via `--json`.
2. Session resource stability is verified for extended operations.

## Progress Table

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Stealth | 3/3 | Completed | 2026-04-21 |
| 2. Agent Interaction | 3/3 | Completed | 2026-04-22 |
| 3. Hardening & Gap Closure | 2/2 | Completed | 2026-04-23 |
| 4. Automation & Hardening | 2/2 | Completed | 2026-04-23 |
| 5. Agent Runtime Optimization | 2/2 | Completed | 2026-04-23 |
| 6. Real-world Reliability & Performance Audit | 2/2 | Completed | 2026-04-23 |
| 7. Security & Validation (Nyquist) | 2/2 | Completed | 2026-04-23 |
| 8. Engine Hardening | 0/0 | Pending | — |
| 9. Interaction Validation | 0/0 | Pending | — |
| 10. Resilience Optimization | 0/0 | Pending | — |
