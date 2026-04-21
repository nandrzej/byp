# Technology Stack

**Project:** byp
**Researched:** 2026-04-21

## Recommended Stack

### Core Framework
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| [Python](https://www.python.org/downloads/release/python-3140/) | 3.14+ | Runtime | Current standard (released Oct 2025). Provides stable performance and modern async features. |
| [Camoufox](https://github.com/daijro/camoufox) | ^0.4.0 | Anti-detect Browser | Firefox-based stealth browser. Bypasses advanced fingerprinting (DataDome, Cloudflare) where standard Playwright/Selenium fail due to internal agent isolation. |
| [Playwright (Python)](https://playwright.dev/python/) | ^1.58.0 | Automation API | Industry standard for browser control. Provides the `accessibility.snapshot()` API required for AI agent workflows. |

### Anti-Bot & Captcha
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| [playwright-captcha](https://github.com/techinz/playwright-captcha) | ^0.2.0 | Captcha Solving | Native integration for Cloudflare Turnstile/Interstitial and reCAPTCHA. Supports click-based solving (stealthier than API-based injection). |

### CLI & Orchestration
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| [Typer](https://typer.tiangolo.com/) | ^0.15.0 | CLI Framework | Type-safe, fast CLI development. Excellent support for subcommands and shell completion. |
| [AnyIO](https://anyio.readthedocs.io/) | ^4.11.0 | Async Bridge | High-level async API. Bridges Typer (sync) with Playwright (async) using `BlockingPortal` for cleaner lifecycle management. |
| [platformdirs](https://github.com/tox-dev/platformdirs) | ^4.4.0 | XDG Path Handling | Cross-platform standard for persistent storage (`XDG_DATA_HOME`, `XDG_CACHE_HOME`). Essential for stable session persistence. |

### Infrastructure & Tooling
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| [uv](https://github.com/astral-sh/uv) | ^0.6.0 | Package Manager | Replaces pip/poetry/pyenv. 10-100x faster resolution and built-in Python version management (`uv python install`). |

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Browser | Camoufox | Standard Playwright | Standard Playwright is easily detected via `navigator.webdriver` and internal Page Agent leaks (even with `stealth` plugins). |
| Browser | Camoufox | Selenium | Selenium is legacy and trivial to detect via JS property inspection and timing side-channels. |
| Solver | playwright-captcha | 2Captcha (API) | API solvers require external credits and can be detected via suspicious network requests/injected scripts. Click-based solving is more "human-like". |
| Storage | platformdirs | manual `os.path` | Hardcoding paths breaks cross-platform compatibility and violates Linux/macOS standards (XDG). |

## Installation

```bash
# Initialize project with uv
uv init --app byp
uv python pin 3.14

# Install core dependencies
uv add camoufox playwright playwright-captcha typer anyio platformdirs

# Install browser binaries
uv run python -m camoufox fetch
```

## Sources

- [Camoufox Official Documentation](https://camoufox.com/stealth/) - HIGH confidence
- [Playwright Python API Reference](https://playwright.dev/python/docs/api/class-accessibility) - HIGH confidence
- [Astral (uv) Documentation](https://docs.astral.sh/uv/) - HIGH confidence
- [Vercel agent-browser (Interface Inspiration)](https://github.com/vercel-labs/agent-browser) - MEDIUM confidence (pattern alignment)
- [playwright-captcha PyPI](https://pypi.org/project/playwright-captcha/) - MEDIUM confidence (active but niche)
