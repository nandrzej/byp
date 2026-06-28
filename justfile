# Run all checks
check:
    PYTHONPATH=. uv run pytest -p no:anyio
    uv run mypy .