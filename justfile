# Run all checks: ruff lint+format, mypy, pytest (network tests deselected)
check:
    uv run ruff check --fix .
    uv run ruff format --check .
    uv run mypy .
    # anyio's pytest plugin (anyio.pytest_plugin) ships transitively via
    # playwright-captcha -> 2captcha-python-async -> httpx. It conflicts
    # with pytest-asyncio's auto mode; -p no:anyio suppresses it.
    # anyio is not a direct dep of byp (see pyproject.toml).
    PYTHONPATH=src uv run pytest -p no:anyio -m "not network"
