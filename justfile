# Run all checks: ruff lint+format, mypy, pytest (network tests deselected)
check:
    uv run ruff check --fix .
    uv run ruff format --check .
    uv run mypy .
    PYTHONPATH=src uv run pytest -p no:anyio -m "not network"
