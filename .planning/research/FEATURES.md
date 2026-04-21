# Feature Landscape

**Domain:** AI-Agent-Centric Browser CLI
**Researched:** 2026-04-21

## Table Stakes

Features users expect in any browser automation tool. Missing = product feels incomplete for modern agentic use.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Core Navigation** | `goto`, `back`, `forward`, `reload`. Basics for web traversal. | Low | Standard Playwright wrap. |
| **Input Simulation** | `click`, `type`, `press`, `scroll`. Essential for interacting with elements. | Low | Use Playwright's trusted events. |
| **Snapshots** | Accessibility Tree (A-Tree) output. Modern LLMs (Claude/GPT) parse A-Trees better than raw HTML. | Medium | Requires mapping Playwright A-Tree to clean, labeled text. |
| **Screenshots** | Visual feedback for agents (Multimodal) and debugging for humans. | Low | Support full-page and element-specific. |
| **Headless Stealth** | Ability to run in CI/Headless environments without immediate `403` blocks. | Medium | Delegated to Camoufox in `byp`. |
| **Proxy Support** | Ability to route traffic through residential/datacenter proxies. | Low | Essential for scale and bypassing IP-based rate limits. |
| **JSON Mode** | CLI output should be valid JSON for easy piping into agent reasoning loops. | Low | Typer/Pydantic implementation. |

## Differentiators

Features that set `byp` apart from generic automation tools and make it "agent-first."

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Persistent Sessions** | Named profiles (e.g., `byp --session user1`) that auto-save cookies/localstorage. | Medium | Uses XDG standards via `platformdirs`. No manual state management. |
| **Stable Element Refs** | Mapping A-Tree nodes to stable short-hand refs (e.g., `@e1`, `@e2`). | Medium | Inspired by `agent-browser`. Reduces token count for LLMs. |
| **Auto Captcha Solving** | Solving Cloudflare Turnstile, reCAPTCHA, etc., without user/agent intervention. | High | Delegated to `playwright-captcha`. Critical for "uninterrupted" agent flow. |
| **Anti-Fingerprinting** | Browser-level spoofing (Canvas, WebGL, AudioContext) beyond simple Header changes. | High | Delegated to Camoufox (Firefox-based). Much harder to detect than Chromium-stealth. |
| **Wait Strategies** | `wait_until="networkidle"`, `wait_for_selector`. Smart waiting reduces flakiness. | Low | Playwright provides the primitives. |

## Anti-Features

Features to explicitly NOT build to maintain the "Thin Wrapper" philosophy (< 1,000 LOC).

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Complex Scraping** | Parsing logic (selectors, data extraction) becomes brittle and bloats code. | Return raw Snapshots; let the Agent or a dedicated tool parse them. |
| **Multi-Tab Orchestration** | Managing multiple tabs/contexts in one session is complex for a CLI. | Focus on single-page-per-session; launch multiple CLI instances if needed. |
| **Custom Script Injection** | Injecting complex JS logic into pages is a detection vector and hard to maintain. | Rely on Playwright primitives or very minimal, tested helper scripts. |
| **Built-in LLM Calls** | `byp` should not have its own OpenAI/Anthropic API keys or logic. | Remain a "tool" that is called *by* an LLM-powered agent. |
| **Credential Vault** | Handling passwords/secrets securely is a large responsibility. | Let the agent or environment variables pass credentials. |

## Feature Dependencies

```mermaid
graph TD
    A[Camoufox Runtime] --> B[Persistent Sessions]
    A --> C[Headless Stealth]
    B --> D[Stable Element Refs]
    C --> E[Auto Captcha Solving]
    D --> F[LLM-Ready Snapshots]
```

## MVP Recommendation

Prioritize the "Thin Orchestration" of existing power-tools:

1. **Table Stakes:** Core navigation, JSON snapshots (A-Tree), and headless stealth (via Camoufox).
2. **Differentiators:** Automatic state persistence (XDG) and Auto-Captcha solving. This combination makes an agent "unstoppable" on 90% of the web.
3. **Refinement:** Stable `@eN` refs for the snapshot workflow to minimize agent token usage.

**Defer:** Detailed human-like mouse paths (rely on Camoufox defaults) and advanced network interception.

## Sources

- [Camoufox Stealth Features](https://camoufox.com/stealth/) - HIGH confidence
- [playwright-captcha Implementation](https://pypi.org/project/playwright-captcha/) - MEDIUM confidence
- [Vercel agent-browser Pattern](https://github.com/vercel-labs/agent-browser) - HIGH confidence
- [Browser-use Benchmark (OnlineMind2Web)](https://browser-use.com/posts/speed-matters) - MEDIUM confidence
