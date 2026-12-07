# Contributing

Open an issue first for substantial methodological or architectural changes. Fork the
repository and create a short-lived branch named `feature/...`, `fix/...`, or
`docs/...`. Use conventional commit prefixes (`feat:`, `fix:`, `docs:`, `test:`).
Run `uv sync --extra dev`, `uv run ruff check .`, `uv run mypy src/lagos_spatial`, and
`uv run pytest` before opening a pull request. Add deterministic tests; do not make
CI depend on Overpass or commit downloaded data. Explain data provenance and scientific
consequences for analysis changes. No contributor agreement is required.

