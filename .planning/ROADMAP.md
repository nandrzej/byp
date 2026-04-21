# Roadmap: byp

## Phases
- [x] **Phase 1: Foundation & Stealth** - Core runtime, XDG session persistence, and stealth navigation engine.
- [ ] **Phase 2: Agent Interaction** - Accessibility Tree snapshots, stable `@eN` element mapping, and action orchestration.
- [ ] **Phase 3: Automation & Hardening** - Integrated captcha solving and reliability improvements for agent pipelines.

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
- [ ] 02-01-PLAN.md — Tree transformation and stable @eN mapping (Wave 1, TDD)
- [ ] 02-02-PLAN.md — Driver extensions for vision and action execution (Wave 1)
- [ ] 02-03-PLAN.md — CLI command implementation for agent interaction (Wave 2)

### Phase 3: Automation & Hardening
**Goal**: Integrate automatic challenge solving and finalize the CLI for production-grade agent workflows.
**Depends on**: Phase 2
**Requirements**: ACT-02
**Success Criteria**:
1. Common challenges (Turnstile, reCAPTCHA) are detected and solved automatically during navigation or action execution.
2. CLI handles solve failures or timeouts with descriptive error codes in JSON output.
**Plans**: TBD

## Progress Table

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Stealth | 3/3 | Completed | 2026-04-21 |
| 2. Agent Interaction | 0/3 | Planning complete | - |
| 3. Automation & Hardening | 0/1 | Not started | - |
