# Research Summary: byp

**Project:** byp (Agent-Centric Browser CLI)  
**Date:** 2026-04-21  
**Status:** Synthesis Complete

## Executive Summary

`byp` is an AI-agent-centric browser CLI designed to bridge the gap between LLM reasoning and real-world web interaction. It prioritizes three pillars: **extreme stealth** (via Camoufox), **persistent state** (via XDG-compliant sessions), and **optimized agent vision** (via stable `@eN` shorthand references in accessibility trees). Unlike traditional automation tools easily flagged by modern WAFs (Cloudflare, DataDome), `byp` leverages a Firefox-based engine with deep fingerprint patching to ensure high reliability in anti-bot environments.

The architectural approach follows a "Thin Wrapper" philosophy, orchestrating specialized tools like Playwright and `playwright-captcha` rather than reinventing automation primitives. By providing a CLI that outputs clean, labeled accessibility trees (A-Trees), `byp` enables agents to interact with complex Single Page Applications (SPAs) using minimal tokens and without the fragility of coordinate-based clicking or volatile DOM indices.

Key risks—such as fingerprint "Frankensteining," element reference drift, and captcha death-spirals—are mitigated through native engine profiles, post-action snapshot regeneration, and adaptive backoff strategies. The result is a tool that allows an agent to remain "unstoppable" on 90% of the modern web while maintaining a compact, maintainable codebase.

---

## Key Findings

### 1. 2025 Recommended Stack
The stack focuses on performance, modern async features, and deep stealth.

*   **Core:** Python 3.14+ (Runtime) and Camoufox ^0.4.0 (Firefox-based anti-detect).
*   **Automation:** Playwright ^1.58.0 for standard API and Accessibility Tree extraction.
*   **CLI & Async:** Typer ^0.15.0 (Type-safe CLI) and AnyIO ^4.11.0 (Async/Sync bridge).
*   **Persistence:** `platformdirs` for XDG-standard session storage.
*   **Tooling:** `uv` ^0.6.0 for high-speed package and Python version management.

### 2. Feature Landscape
Features are categorized to ensure the MVP is "agent-first" without feature bloat.

*   **Table Stakes:** Core navigation (`goto`), input simulation (`click`, `type`), JSON-mode accessibility snapshots, and proxy support.
*   **Differentiators:** 
    *   **Persistent Sessions:** Auto-saving cookies/localstorage to named XDG profiles.
    *   **Stable Element Refs (@eN):** Mapping A-Tree nodes to stable, short identifiers to save agent tokens.
    *   **Auto Captcha Solving:** Integrated click-based solving for Turnstile and reCAPTCHA.
*   **Anti-Features:** Explicitly avoiding complex scraping logic, multi-tab orchestration, and built-in LLM calls to maintain the "Thin Wrapper" philosophy.

### 3. Core Architecture
The system centers on two critical patterns for agent reliability:

*   **Session Persistence (XDG):** Browser profiles are stored in standard paths (e.g., `~/.local/share/byp/sessions/`). Persistence is automatic; any action in a named session persists its state for the next run.
*   **Stable Mapping (@eN):** A `byp-labeler.js` script is injected into pages to tag interactive elements with `data-byp-ref="@eN"`. The CLI translates agent commands (e.g., `click @e1`) back into DOM selectors, ensuring stability even if the accessibility tree is partially filtered.

### 4. Top 3 Pitfalls & Prevention
| Pitfall | Prevention Strategy |
|---------|---------------------|
| **Fingerprint Inconsistency** | Use Camoufox's native engine patches; never manually override `User-Agent` without a matching TLS profile. |
| **Element Reference Drift** | Force snapshot regeneration and re-labeling after every state-changing action (`click`, `type`). |
| **Captcha Solve "Death Spiral"** | Implement exponential backoff for solve failures; rotate proxies and contexts after 3 consecutive failures. |

---

## Roadmap Implications

### Suggested Phase Structure

1.  **Phase 1: Core Runtime & Stealth (Foundations)**
    *   *Rationale:* Stealth and basic navigation are prerequisites for everything else.
    *   *Deliverables:* `uv` project setup, Camoufox wrapper, and XDG session management.
2.  **Phase 2: Agent Vision (Snapshots & @eN)**
    *   *Rationale:* This transforms a standard browser into a specialized "agent tool."
    *   *Deliverables:* Labeler script injection, Accessibility Tree extraction, and `@eN` mapping logic.
3.  **Phase 3: Interactive CLI & Actions**
    *   *Rationale:* Completes the functional loop for autonomous usage.
    *   *Deliverables:* Typer CLI implementation, `snapshot -i` command, and action resolver (`click @eN`, etc.).
4.  **Phase 4: Reliability & Automation**
    *   *Rationale:* Hardens the tool for production-grade agent workflows.
    *   *Deliverables:* Auto-captcha integration, proxy rotation logic, and multimodal (screenshot) support.

### Research Flags
*   **Standard Patterns:** Session persistence (XDG) and A-Tree extraction are well-documented.
*   **Needs Research:** Adaptive captcha backoff timing and fingerprint consistency across different OS profiles (macOS vs Linux) may require validation during implementation.

---

## Confidence Assessment

| Area | Confidence | Notes |
|---|---|---|
| Stack | **HIGH** | Based on 2025/2026 standards and proven stealth engines. |
| Features | **HIGH** | Well-aligned with modern AI agent requirements (Mastra, agent-browser). |
| Architecture | **HIGH** | Clear separation of concerns between labeling, orchestration, and persistence. |
| Pitfalls | **MEDIUM-HIGH** | Addresses major anti-bot challenges; timing-based side-channels remain a minor risk. |

**Gaps:** Real-world performance of `playwright-captcha` on high-latency residential proxies needs verification.

---

## Sources
*   Camoufox Stealth Documentation (2026)
*   Playwright Accessibility Tree API Reference
*   Vercel `agent-browser` implementation patterns
*   XDG Base Directory Specification
*   Mastra Browser Reference
