# Domain Pitfalls

**Domain:** Anti-Detection Browser CLI & Captcha Solving
**Researched:** 2026-04-21

## Critical Pitfalls

Mistakes that cause immediate detection, permanent IP bans, or complete automation failure.

### Pitfall 1: Fingerprint Inconsistency (The "Frankenstein" Browser)
**What goes wrong:** Mixing spoofed attributes that don't belong together (e.g., a Chrome User-Agent on a Firefox-based engine like Camoufox).
**Why it happens:** Attempting to force a specific browser identity without patching the underlying engine behaviors (TLS handshake, JS engine quirks).
**Consequences:** Modern WAFs (Cloudflare, DataDome) detect the mismatch between the "claimed" browser and "actual" behavior, leading to instant `403 Forbidden` or infinite Captcha loops.
**Prevention:** Use Camoufox's native fingerprinting which patches the Firefox engine itself. Avoid overriding `User-Agent` manually unless the engine supports the corresponding TLS/JS profile.
**Detection:** High "Bot Score" on CreepJS or Bot.sannysoft.

### Pitfall 2: Static Stealth vs. Adaptive Detectors
**What goes wrong:** Relying on simple property overrides (like `navigator.webdriver = false`) that worked in 2023.
**Why it happens:** Anti-bot vendors continuously update their checks. In 2026, detectors check for `undefined` vs `false`, property descriptors, and execution timing side-channels.
**Consequences:** Stealth logic becomes "stale" within weeks.
**Prevention:** Use a browser-level patcher like Camoufox that sandboxes the automation agent's JS and provides hardware-level spoofing (Canvas, WebGL, Audio).
**Detection:** Detection on modern interstitial pages despite "stealth" plugins being active.

### Pitfall 3: Captcha Solve-Loop "Death Spiral"
**What goes wrong:** Automatically retrying captcha solves without checking for rate limits or IP reputation.
**Why it happens:** Scripts often assume a solve failure is a fluke, rather than a sign of "burned" IP or detected automation.
**Consequences:** Rapidly exhausting proxy data, triggerring `RecaptchaRateLimitError`, and getting the IP permanently blacklisted.
**Prevention:** Implement exponential backoff for `RecaptchaSolveError`. If 3 consecutive solves fail, rotate the proxy and browser context completely.

## Moderate Pitfalls

### Pitfall 1: Accessibility Tree Sparsity
**What goes wrong:** Relying solely on the Accessibility Tree for agent "vision" on sites with poor ARIA markup.
**Why it happens:** Many modern SPAs use non-semantic `<div>` buttons without `role="button"` or `aria-label`.
**Prevention:** Implement a hybrid snapshot model. Provide the A-Tree primarily, but allow the agent to request a screenshot or "deep-inspect" a specific coordinate if the tree is sparse.

### Pitfall 2: Element Reference Drift
**What goes wrong:** Stable refs (e.g., `@e10`) becoming invalid when a page partially re-renders or an ad loads.
**Why it happens:** SPA frameworks (React/Vue) often replace DOM nodes entirely during updates, changing the A-Tree structure.
**Prevention:** Re-generate snapshots and refs after any "click" or "type" action. Do not allow the agent to assume `@e10` from 3 turns ago is still valid.

### Pitfall 3: Headless Timing Side-Channels
**What goes wrong:** Headless browsers often render frames faster or differently than headed browsers, which can be measured via `requestAnimationFrame` timing.
**Prevention:** Camoufox's "headless" mode attempts to simulate headed timing. When possible, run in "headful" mode via a virtual frame buffer (Xvfb) for maximum stealth.

## Minor Pitfalls

### Pitfall 1: WebRTC IP Leaks
**What goes wrong:** Using a proxy but leaking the real local IP via WebRTC.
**Prevention:** Ensure the browser configuration explicitly disables WebRTC or mocks the local IP to match the proxy.

### Pitfall 2: Viewport/Window Size Mismatches
**What goes wrong:** Setting a standard 1280x720 viewport but not updating `screen.width/height`, creating a "window larger than screen" impossibility.
**Prevention:** Use Camoufox's window-matching logic to ensure all dimensions are internally consistent.

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| **Session Persistence** | Cookie/Storage corruption during save/restore. | Use `platformdirs` for XDG standard paths; verify session validity on load before proceeding. |
| **Captcha Solving** | solver-induced latency causing timeouts. | Increase Playwright's default action timeout (30s -> 60s) when `auto_solve` is enabled. |
| **A-Tree Snapshots** | Large trees exceeding LLM token limits. | Filter decorative/hidden nodes; truncate long text; use stable shorthand refs (`@eN`). |

## Sources

- [Camoufox Stealth Documentation (2026)](https://camoufox.com/stealth/)
- [Cloudflare/DataDome Detection Research (ZenRows/ScrapingAnt)](https://www.zenrows.com/blog/web-scraping-with-camoufox)
- [Playwright reCAPTCHA Error Handling Guide](https://deepwiki.com/Xewdy444/Playwright-reCAPTCHA/6-error-handling)
- [NN/G: AI Agents as Users Research](https://www.nngroup.com/articles/ai-agents-as-users/)
- [Mastra Docs: AgentBrowser reference](https://mastra.ai/reference/browser/agent-browser)
